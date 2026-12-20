"""Upstream release and firmware tracking for the NVIDIA DGX Spark Talos stack."""

from __future__ import annotations

import html
import http.client
import json
import os
import re
import shutil
import subprocess
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Strategy = Literal["github_release", "git_tag", "web_regex", "web_spark_table"]
CheckStatus = Literal["up_to_date", "update_available", "offline_valid", "error"]

REQUIRED_CATEGORIES: frozenset[str] = frozenset(
    {"kernel", "nvidia_driver", "cuda", "spark_firmware", "networking"}
)
VALID_STRATEGIES: frozenset[str] = frozenset(
    {"github_release", "git_tag", "web_regex", "web_spark_table"}
)
DEFAULT_WATCHLIST_REL = Path("kernel/upstream-watchlist.json")
DEFAULT_LOCKFILE_REL = Path("kernel/talos-dgx-kernel.lock.json")
DEFAULT_TIMEOUT_SECONDS = 20.0
USER_AGENT = "talos-dgx-spark-upstream-checker/1.0"
MIN_TABLE_CELLS = 2
MIN_SPARK_TABLE_ROWS = 5
MAX_HTTP_REDIRECTS = 5
HTTP_OK_MIN = 200
HTTP_OK_MAX = 299
HTTP_REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})

SPARK_TABLE_FIELDS: tuple[tuple[str, str], ...] = (
    ("DGX OS", "NVIDIA DGX OS"),
    ("Driver", "NVIDIA GPU Driver"),
    ("CUDA", "NVIDIA CUDA Toolkit"),
    ("Kernel", "Canonical Kernel"),
    ("UEFI", "UEFI"),
    ("EC", "Embedded Controller (EC)"),
    ("USB PD", "USB Power Delivery (USB PD)"),
    ("TPM", "Trusted Platform Module (TPM)"),
    ("SoC", "System on Chip (SoC)"),
)

HTML_TAG_RE = re.compile(r"<[^>]+>")
HTML_ROW_RE = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
HTML_CELL_RE = re.compile(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", re.IGNORECASE | re.DOTALL)
VERSION_NUM_RE = re.compile(r"\d+")
PURE_SEMVER_TAG_RE = re.compile(r"^v?\d+(?:\.\d+)*(?:-[0-9A-Za-z.]+)?$")
PRERELEASE_RE = re.compile(r"^(.+?)-(alpha|pre|beta|rc)(.*)$", re.IGNORECASE)
PRERELEASE_RANK: dict[str, int] = {"alpha": 1, "pre": 1, "beta": 2, "rc": 3}
FINAL_RELEASE_RANK = 4


@dataclass(frozen=True, slots=True)
class UpstreamSource:
    """One tracked upstream repository or vendor release-notes source."""

    source_id: str
    category: str
    name: str
    strategy: Strategy
    target: str
    pinned: str
    tag_prefix: str = ""
    include_prerelease: bool = False
    pattern: str = ""
    lockfile_key: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, object]:
        """Serialize source metadata to JSON-compatible primitives."""
        return {
            "id": self.source_id,
            "category": self.category,
            "name": self.name,
            "strategy": self.strategy,
            "target": self.target,
            "pinned": self.pinned,
            "tag_prefix": self.tag_prefix,
            "include_prerelease": self.include_prerelease,
            "lockfile_key": self.lockfile_key,
            "notes": self.notes,
        }


@dataclass(frozen=True, slots=True)
class UpstreamCheckResult:
    """Evaluation result for a single upstream source."""

    source_id: str
    category: str
    name: str
    strategy: Strategy
    target: str
    pinned: str
    latest: str
    status: CheckStatus
    detail: str = ""

    def to_dict(self) -> dict[str, object]:
        """Serialize check result to JSON-compatible primitives."""
        return {
            "id": self.source_id,
            "category": self.category,
            "name": self.name,
            "strategy": self.strategy,
            "target": self.target,
            "pinned": self.pinned,
            "latest": self.latest,
            "status": self.status,
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class UpstreamAuditReport:
    """Aggregated report across all tracked upstream sources."""

    offline: bool
    ok: bool
    sources_checked: int
    updates_available: int
    errors: tuple[str, ...]
    results: tuple[UpstreamCheckResult, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize audit report to JSON-compatible primitives."""
        return {
            "offline": self.offline,
            "ok": self.ok,
            "sources_checked": self.sources_checked,
            "updates_available": self.updates_available,
            "errors": list(self.errors),
            "results": [r.to_dict() for r in self.results],
        }


def version_sort_key(version: str) -> tuple[tuple[int, ...], int, tuple[int, ...], str]:
    """Deterministic SemVer-aware numeric sort key for tags and version strings."""
    pre_match = PRERELEASE_RE.match(version)
    if pre_match is not None:
        base_part, channel, suffix = pre_match.groups()
        core_nums = tuple(int(part) for part in VERSION_NUM_RE.findall(base_part))
        pre_nums = tuple(int(part) for part in VERSION_NUM_RE.findall(suffix))
        rank = PRERELEASE_RANK[channel.lower()]
        return (core_nums, rank, pre_nums, version)

    core_nums = tuple(int(part) for part in VERSION_NUM_RE.findall(version))
    return (core_nums, FINAL_RELEASE_RANK, (), version)


def _as_str(mapping: dict[str, object], key: str, default: str = "") -> str:
    val = mapping.get(key, default)
    if val is None:
        return default
    if not isinstance(val, str):
        raise TypeError(f"watchlist field {key!r} must be a string")
    return val


def _as_bool(mapping: dict[str, object], key: str, default: bool = False) -> bool:
    val = mapping.get(key, default)
    if not isinstance(val, bool):
        raise TypeError(f"watchlist field {key!r} must be a boolean")
    return val


def _parse_strategy(strategy_str: str, idx: int) -> Strategy:
    if strategy_str == "github_release":
        return "github_release"
    if strategy_str == "git_tag":
        return "git_tag"
    if strategy_str == "web_regex":
        return "web_regex"
    if strategy_str == "web_spark_table":
        return "web_spark_table"
    raise ValueError(f"watchlist sources[{idx}] has unsupported strategy {strategy_str!r}")


def load_watchlist(path: Path) -> tuple[UpstreamSource, ...]:
    """Parse and structurally validate kernel/upstream-watchlist.json."""
    raw_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw_obj, dict):
        raise TypeError("watchlist root must be a JSON object")
    raw_sources = raw_obj.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        raise ValueError("watchlist 'sources' must be a non-empty JSON list")

    sources: list[UpstreamSource] = []
    for idx, item in enumerate(raw_sources):
        if not isinstance(item, dict):
            raise TypeError(f"watchlist sources[{idx}] must be a JSON object")
        strategy = _parse_strategy(_as_str(item, "strategy"), idx)
        src = UpstreamSource(
            source_id=_as_str(item, "id"),
            category=_as_str(item, "category"),
            name=_as_str(item, "name"),
            strategy=strategy,
            target=_as_str(item, "target"),
            pinned=_as_str(item, "pinned"),
            tag_prefix=_as_str(item, "tag_prefix"),
            include_prerelease=_as_bool(item, "include_prerelease", False),
            pattern=_as_str(item, "pattern"),
            lockfile_key=_as_str(item, "lockfile_key"),
            notes=_as_str(item, "notes"),
        )
        if not src.source_id or not src.category or not src.target or not src.pinned:
            raise ValueError(f"watchlist sources[{idx}] is missing required fields")
        if src.strategy == "web_regex" and not src.pattern:
            raise ValueError(f"watchlist source {src.source_id!r} requires a regex pattern")
        sources.append(src)
    return tuple(sources)


def _extract_lockfile_value(lock_data: dict[str, object], key: str) -> str | None:
    if key == "kernel_release_base":
        rel = lock_data.get("kernel_release")
        if isinstance(rel, str) and "-" in rel:
            return f"v{rel.split('-', 1)[0]}"
        return None
    if key == "realtek_firmware_tag":
        extras = lock_data.get("extra_extensions")
        if isinstance(extras, list):
            for entry in extras:
                if isinstance(entry, str) and "realtek-firmware:" in entry:
                    return entry.rsplit(":", 1)[-1]
        return None
    current: object = lock_data
    for part in key.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current if isinstance(current, str) else None


def validate_watchlist(
    sources: tuple[UpstreamSource, ...],
    lockfile_path: Path | None = None,
) -> tuple[str, ...]:
    """Validate mandatory domain coverage, unique IDs, and lockfile alignment."""
    errors: list[str] = []
    seen_ids: set[str] = set()
    categories_present: set[str] = set()

    for src in sources:
        if src.source_id in seen_ids:
            errors.append(f"duplicate upstream source id: {src.source_id}")
        seen_ids.add(src.source_id)
        categories_present.add(src.category)

    missing_categories = sorted(REQUIRED_CATEGORIES - categories_present)
    if missing_categories:
        errors.append(
            "watchlist missing required upstream categories: " + ", ".join(missing_categories)
        )

    if lockfile_path is not None:
        if not lockfile_path.is_file():
            errors.append(f"lockfile not found: {lockfile_path}")
        else:
            raw_lock: object = json.loads(lockfile_path.read_text(encoding="utf-8"))
            if not isinstance(raw_lock, dict):
                errors.append("lockfile root must be a JSON object")
            else:
                for src in sources:
                    if not src.lockfile_key:
                        continue
                    lock_val = _extract_lockfile_value(raw_lock, src.lockfile_key)
                    if lock_val is None:
                        errors.append(
                            f"source {src.source_id}: lockfile key {src.lockfile_key!r} not found"
                        )
                    elif lock_val != src.pinned:
                        errors.append(
                            f"source {src.source_id}: pinned {src.pinned!r} != "
                            f"lockfile {src.lockfile_key}={lock_val!r}"
                        )
    return tuple(errors)


def parse_spark_release_table(html_text: str) -> dict[str, str]:
    """Extract DGX Spark Founders Edition version rows from NVIDIA release notes HTML."""
    parsed: dict[str, str] = {}
    label_to_short = {full_label: short for short, full_label in SPARK_TABLE_FIELDS}

    for row_match in HTML_ROW_RE.finditer(html_text):
        cells = [
            " ".join(html.unescape(HTML_TAG_RE.sub("", c.group(1))).split())
            for c in HTML_CELL_RE.finditer(row_match.group(1))
        ]
        if len(cells) < MIN_TABLE_CELLS:
            continue
        short_key = label_to_short.get(cells[0])
        if short_key is not None and short_key not in parsed:
            parsed[short_key] = cells[1]
    return parsed


def format_spark_versions(versions: dict[str, str]) -> str:
    """Format DGX Spark version dictionary into a canonical pinned comparison string."""
    parts = [f"{short}={versions[short]}" for short, _ in SPARK_TABLE_FIELDS if short in versions]
    return ";".join(parts)


def parse_cuda_release_version(html_text: str, pattern: str) -> str | None:
    """Extract the headline CUDA Toolkit release version from NVIDIA release notes HTML."""
    match = re.search(pattern, html_text, re.IGNORECASE)
    if match is None:
        return None
    return " ".join(match.group(1).split())


def select_latest_git_tag(ls_remote_output: str, tag_prefix: str) -> str | None:
    """Parse git ls-remote --tags output and return the highest version tag."""
    candidates: list[str] = []
    for line in ls_remote_output.splitlines():
        if "^{}" in line or "refs/tags/" not in line:
            continue
        tag = line.split("refs/tags/", 1)[-1].strip()
        if tag_prefix and not tag.startswith(tag_prefix):
            continue
        if not PURE_SEMVER_TAG_RE.match(tag):
            continue
        candidates.append(tag)
    if not candidates:
        return None
    candidates.sort(key=version_sort_key)
    return candidates[-1]


def select_latest_github_release(
    releases: list[dict[str, object]],
    *,
    tag_prefix: str = "",
    include_prerelease: bool = False,
) -> tuple[str, str] | None:
    """Select the newest matching release (tag_name, published_date) from GitHub API records."""
    candidates: list[tuple[str, str]] = []
    for rel in releases:
        if rel.get("draft") is True:
            continue
        if not include_prerelease and rel.get("prerelease") is True:
            continue
        tag = rel.get("tag_name")
        if not isinstance(tag, str) or not tag:
            continue
        if tag_prefix and not tag.startswith(tag_prefix):
            continue
        published = rel.get("published_at")
        pub_date = published[:10] if isinstance(published, str) else ""
        candidates.append((tag, pub_date))
    if not candidates:
        return None
    candidates.sort(key=lambda item: version_sort_key(item[0]))
    return candidates[-1]


def _resolve_github_token() -> str | None:
    env_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if env_token:
        return env_token.strip()
    gh_bin = shutil.which("gh")
    if gh_bin is None:
        return None
    proc = subprocess.run([gh_bin, "auth", "token"], capture_output=True, text=True, check=False)
    token = proc.stdout.strip()
    return token if proc.returncode == 0 and token else None


def _https_get_text(
    url: str,
    timeout_seconds: float,
    headers: dict[str, str] | None = None,
) -> str:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    current_url = url
    for _ in range(MAX_HTTP_REDIRECTS):
        parsed = urllib.parse.urlsplit(current_url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError(f"only https URLs are permitted: {current_url!r}")
        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"
        conn = http.client.HTTPSConnection(
            parsed.hostname,
            port=parsed.port or 443,
            timeout=timeout_seconds,
        )
        try:
            conn.request("GET", path, headers=req_headers)
            resp = conn.getresponse()
            body = resp.read()
            if resp.status in HTTP_REDIRECT_CODES:
                location = resp.getheader("Location")
                if not location:
                    raise RuntimeError(f"HTTP {resp.status} without Location header")
                current_url = urllib.parse.urljoin(current_url, location)
                continue
            if not (HTTP_OK_MIN <= resp.status <= HTTP_OK_MAX):
                raise RuntimeError(f"HTTP {resp.status} {resp.reason} for {current_url}")
            return body.decode("utf-8", errors="replace")
        finally:
            conn.close()
    raise RuntimeError(f"too many redirects fetching {url}")


def _fetch_github_release(
    src: UpstreamSource,
    *,
    github_token: str | None,
    github_cache: dict[str, list[dict[str, object]]],
    timeout_seconds: float,
) -> tuple[str, str]:
    if src.target not in github_cache:
        headers = {"Accept": "application/vnd.github+json"}
        if github_token:
            headers["Authorization"] = f"Bearer {github_token}"
        url = f"https://api.github.com/repos/{src.target}/releases?per_page=100"
        raw_json: object = json.loads(_https_get_text(url, timeout_seconds, headers))
        if not isinstance(raw_json, list):
            raise TypeError(f"unexpected GitHub releases response for {src.target}")
        github_cache[src.target] = [r for r in raw_json if isinstance(r, dict)]
    selected = select_latest_github_release(
        github_cache[src.target],
        tag_prefix=src.tag_prefix,
        include_prerelease=src.include_prerelease,
    )
    if selected is None:
        raise RuntimeError("no matching GitHub releases found")
    latest_tag, pub_date = selected
    return latest_tag, (f"published {pub_date}" if pub_date else "")


def _fetch_git_tag(src: UpstreamSource, *, timeout_seconds: float) -> tuple[str, str]:
    git_bin = shutil.which("git")
    if git_bin is None:
        raise RuntimeError("git binary not found on PATH")
    ref_glob = f"refs/tags/{src.tag_prefix}*"
    proc = subprocess.run(
        [git_bin, "ls-remote", "--tags", src.target, ref_glob],
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.strip() or f"git ls-remote failed ({proc.returncode})"
        raise RuntimeError(err)
    latest_git = select_latest_git_tag(proc.stdout, src.tag_prefix)
    if latest_git is None:
        raise RuntimeError(f"no matching git tags for prefix {src.tag_prefix!r}")
    return latest_git, ""


def _fetch_web_regex(src: UpstreamSource, *, timeout_seconds: float) -> tuple[str, str]:
    body = _https_get_text(src.target, timeout_seconds)
    found = parse_cuda_release_version(body, src.pattern)
    if found is None:
        raise RuntimeError("version regex did not match upstream page")
    return found, ""


def _fetch_spark_table(src: UpstreamSource, *, timeout_seconds: float) -> tuple[str, str]:
    body = _https_get_text(src.target, timeout_seconds)
    versions = parse_spark_release_table(body)
    if len(versions) < MIN_SPARK_TABLE_ROWS:
        raise RuntimeError(
            f"expected >={MIN_SPARK_TABLE_ROWS} DGX Spark version rows, found {len(versions)}"
        )
    return format_spark_versions(versions), f"parsed {len(versions)} Spark firmware/OS components"


def _resolve_latest_for_source(
    src: UpstreamSource,
    *,
    github_token: str | None,
    github_cache: dict[str, list[dict[str, object]]],
    timeout_seconds: float,
) -> tuple[str, str]:
    if src.strategy == "github_release":
        return _fetch_github_release(
            src,
            github_token=github_token,
            github_cache=github_cache,
            timeout_seconds=timeout_seconds,
        )
    if src.strategy == "git_tag":
        return _fetch_git_tag(src, timeout_seconds=timeout_seconds)
    if src.strategy == "web_regex":
        return _fetch_web_regex(src, timeout_seconds=timeout_seconds)
    return _fetch_spark_table(src, timeout_seconds=timeout_seconds)


def _check_source_live(
    src: UpstreamSource,
    *,
    github_token: str | None,
    github_cache: dict[str, list[dict[str, object]]],
    timeout_seconds: float,
) -> UpstreamCheckResult:
    try:
        latest, detail = _resolve_latest_for_source(
            src,
            github_token=github_token,
            github_cache=github_cache,
            timeout_seconds=timeout_seconds,
        )
    except (
        OSError,
        RuntimeError,
        TypeError,
        ValueError,
        http.client.HTTPException,
        subprocess.SubprocessError,
        json.JSONDecodeError,
    ) as exc:
        return UpstreamCheckResult(
            source_id=src.source_id,
            category=src.category,
            name=src.name,
            strategy=src.strategy,
            target=src.target,
            pinned=src.pinned,
            latest="",
            status="error",
            detail=str(exc),
        )

    status: CheckStatus = "up_to_date" if latest == src.pinned else "update_available"
    return UpstreamCheckResult(
        source_id=src.source_id,
        category=src.category,
        name=src.name,
        strategy=src.strategy,
        target=src.target,
        pinned=src.pinned,
        latest=latest,
        status=status,
        detail=detail,
    )


def run_upstream_audit(
    watchlist_path: Path,
    lockfile_path: Path | None = None,
    *,
    offline: bool = False,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> UpstreamAuditReport:
    """Validate the upstream watchlist and optionally query live upstream endpoints."""
    sources = load_watchlist(watchlist_path)
    validation_errors = list(validate_watchlist(sources, lockfile_path=lockfile_path))

    if offline:
        results = tuple(
            UpstreamCheckResult(
                source_id=src.source_id,
                category=src.category,
                name=src.name,
                strategy=src.strategy,
                target=src.target,
                pinned=src.pinned,
                latest=src.pinned,
                status="offline_valid",
                detail="watchlist schema and lockfile alignment checked offline",
            )
            for src in sources
        )
        return UpstreamAuditReport(
            offline=True,
            ok=not validation_errors,
            sources_checked=len(results),
            updates_available=0,
            errors=tuple(validation_errors),
            results=results,
        )

    github_token = _resolve_github_token()
    github_cache: dict[str, list[dict[str, object]]] = {}
    live_results = tuple(
        _check_source_live(
            src,
            github_token=github_token,
            github_cache=github_cache,
            timeout_seconds=timeout_seconds,
        )
        for src in sources
    )

    errors = list(validation_errors)
    updates_available = 0
    for item in live_results:
        if item.status == "error":
            errors.append(f"{item.source_id}: {item.detail}")
        elif item.status == "update_available":
            updates_available += 1

    return UpstreamAuditReport(
        offline=False,
        ok=not errors,
        sources_checked=len(live_results),
        updates_available=updates_available,
        errors=tuple(errors),
        results=live_results,
    )
