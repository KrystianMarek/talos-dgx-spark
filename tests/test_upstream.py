"""Unit and regression tests for upstream tracking watchlist and parsers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from talos_dgx_spark.cli import main
from talos_dgx_spark.upstream import (
    DEFAULT_LOCKFILE_REL,
    DEFAULT_WATCHLIST_REL,
    REQUIRED_CATEGORIES,
    format_spark_versions,
    load_watchlist,
    parse_cuda_release_version,
    parse_spark_release_table,
    run_upstream_audit,
    select_latest_git_tag,
    select_latest_github_release,
    validate_watchlist,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_repo_watchlist_passes_offline_audit_and_covers_all_required_domains() -> None:
    watchlist = REPO_ROOT / DEFAULT_WATCHLIST_REL
    lockfile = REPO_ROOT / DEFAULT_LOCKFILE_REL
    sources = load_watchlist(watchlist)
    categories = {s.category for s in sources}
    assert REQUIRED_CATEGORIES.issubset(categories)

    report = run_upstream_audit(watchlist, lockfile_path=lockfile, offline=True)
    assert report.ok is True
    assert report.errors == ()
    assert report.sources_checked == len(sources)


@pytest.mark.regression
def test_watchlist_validation_rejects_missing_required_category(tmp_path: Path) -> None:
    raw = json.loads((REPO_ROOT / DEFAULT_WATCHLIST_REL).read_text(encoding="utf-8"))
    raw["sources"] = [s for s in raw["sources"] if s["category"] != "spark_firmware"]
    broken = tmp_path / "watchlist.json"
    broken.write_text(json.dumps(raw), encoding="utf-8")

    sources = load_watchlist(broken)
    errors = validate_watchlist(sources, lockfile_path=REPO_ROOT / DEFAULT_LOCKFILE_REL)
    assert any("spark_firmware" in err for err in errors)


@pytest.mark.regression
def test_watchlist_validation_detects_lockfile_drift(tmp_path: Path) -> None:
    lock = json.loads((REPO_ROOT / DEFAULT_LOCKFILE_REL).read_text(encoding="utf-8"))
    lock["nvidia_driver"]["version"] = "580.196.11"
    drifted_lock = tmp_path / "lock.json"
    drifted_lock.write_text(json.dumps(lock), encoding="utf-8")

    sources = load_watchlist(REPO_ROOT / DEFAULT_WATCHLIST_REL)
    errors = validate_watchlist(sources, lockfile_path=drifted_lock)
    assert any("nvidia-open-gpu-r580-lts" in err for err in errors)


def test_select_latest_github_release_filters_prefix_and_prereleases() -> None:
    releases: list[dict[str, object]] = [
        {"tag_name": "621.73.07", "prerelease": True, "published_at": "2026-12-18T00:00:00Z"},
        {"tag_name": "620.85.02", "prerelease": False, "published_at": "2026-12-02T00:00:00Z"},
        {"tag_name": "580.196.11", "prerelease": False, "published_at": "2026-11-23T00:00:00Z"},
        {"tag_name": "580.178.04", "prerelease": False, "published_at": "2026-10-15T00:00:00Z"},
    ]
    assert select_latest_github_release(releases) == ("620.85.02", "2026-12-02")
    assert select_latest_github_release(releases, include_prerelease=True) == (
        "621.73.07",
        "2026-12-18",
    )
    assert select_latest_github_release(releases, tag_prefix="580.") == (
        "580.196.11",
        "2026-11-23",
    )

    talos_releases: list[dict[str, object]] = [
        {"tag_name": "v1.15.0-alpha.2", "prerelease": True, "published_at": "2026-10-27T00:00:00Z"},
        {"tag_name": "v1.15.0-beta.1", "prerelease": True, "published_at": "2026-11-26T00:00:00Z"},
        {"tag_name": "v1.15.0-rc.0", "prerelease": True, "published_at": "2026-12-09T00:00:00Z"},
        {"tag_name": "v1.14.8", "prerelease": False, "published_at": "2026-12-09T00:00:00Z"},
    ]
    assert select_latest_github_release(talos_releases, include_prerelease=True) == (
        "v1.15.0-rc.0",
        "2026-12-09",
    )


def test_select_latest_git_tag_sorts_numerically() -> None:
    sample = (
        "aaa\trefs/tags/v6.18.9\n"
        "bbb\trefs/tags/v6.18.67\n"
        "ccc\trefs/tags/v6.18.70\n"
        "ddd\trefs/tags/v6.18.70^{}\n"
        "eee\trefs/tags/v6.18.8\n"
    )
    assert select_latest_git_tag(sample, "v6.18.") == "v6.18.70"


def test_parse_spark_release_table_and_cuda_version() -> None:
    spark_html = """
    <table>
      <tr><th>Component</th><th>Version</th></tr>
      <tr><td>NVIDIA DGX OS</td><td>7.6.0</td></tr>
      <tr><td>NVIDIA GPU Driver</td><td>580.178.04</td></tr>
      <tr><td>NVIDIA CUDA Toolkit</td><td>13.0.3</td></tr>
      <tr><td>Canonical Kernel</td><td>7.0.0-1019</td></tr>
      <tr><td>UEFI</td><td>1.111.17</td></tr>
      <tr><td>Embedded Controller (EC)</td><td>3.13.7</td></tr>
      <tr><td>USB Power Delivery (USB PD)</td><td>0.5.25</td></tr>
      <tr><td>Trusted Platform Module (TPM)</td><td>7.516.1</td></tr>
      <tr><td>System on Chip (SoC)</td><td>2.158.15</td></tr>
    </table>
    """
    parsed = parse_spark_release_table(spark_html)
    assert format_spark_versions(parsed) == (
        "DGX OS=7.6.0;Driver=580.178.04;CUDA=13.0.3;Kernel=7.0.0-1019;"
        "UEFI=1.111.17;EC=3.13.7;USB PD=0.5.25;TPM=7.516.1;SoC=2.158.15"
    )

    cuda_html = "<h1>NVIDIA&reg; CUDA&reg; Toolkit 13.5 Update 1</h1>"
    assert (
        parse_cuda_release_version(
            cuda_html,
            r"CUDA(?:&reg;|®)?\s+Toolkit\s+([0-9]+\.[0-9]+(?:\s+Update\s+[0-9]+)?)",
        )
        == "13.5 Update 1"
    )


def test_cli_check_upstream_offline_emits_valid_json_contract(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(
        [
            "check-upstream",
            "--offline",
            "--watchlist",
            str(REPO_ROOT / DEFAULT_WATCHLIST_REL),
            "--lockfile",
            str(REPO_ROOT / DEFAULT_LOCKFILE_REL),
        ]
    )
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["project"] == "talos-dgx-spark"
    assert payload["command"] == "check-upstream"
    assert payload["status"] == "ok"
    assert payload["checks_passed"] == payload["checks_total"]
    assert payload["checks_total"] >= 10
