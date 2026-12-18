"""Initramfs cpio inspection, kernel header verification, and BootTarget validation."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from typing import TYPE_CHECKING

from talos_dgx_spark.profiles import SparkProfile, validate_cmdline

if TYPE_CHECKING:
    from pathlib import Path

CPIO_NEWC_MAGIC = b"070701"
CPIO_HEADER_LEN = 110
CPIO_TRAILER = "TRAILER!!!"
PE_MAGIC = b"MZ"
ARM64_IMAGE_MAGIC = b"ARM\x64"
ARM64_IMAGE_MAGIC_OFFSET = 56
ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"
XZ_MAGIC = b"\xfd7zXZ\x00"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
EXT_NAME_RE = re.compile(r"^\s*name:\s*['\"]?([^'\"\s]+)['\"]?\s*$", re.MULTILINE)
EXT_LAYER_RE = re.compile(
    r"-\s*image:\s*['\"]?([^'\"\s]+)['\"]?[\s\S]*?name:\s*['\"]?([^'\"\s]+)['\"]?",
)
FABRIC_SERVICE_YAML_RE = re.compile(
    rb"name:\s*sparkos-fabric[\s\S]{0,1024}?restart:\s*\S+",
)
FABRIC_CONFIG_TRUE_RE = re.compile(r"^\s*-?\s*configuration:\s*true\s*$")
RTL8127_FIRMWARE_MARKER = "rtl8127a-1.fw"
NVIDIA_GSP_MARKER = "gsp_ga10x.bin"


@dataclass(frozen=True, slots=True)
class InitrdInspection:
    """Structured inventory extracted from a Talos initramfs cpio archive."""

    extensions: tuple[str, ...]
    has_rtl8127_firmware: bool
    has_nvidia_gsp_firmware: bool
    entry_count: int
    fabric_boot_safe: bool = True

    def to_dict(self) -> dict[str, object]:
        """Serialize inspection metadata to JSON-compatible primitives."""
        return {
            "extensions": list(self.extensions),
            "has_rtl8127_firmware": self.has_rtl8127_firmware,
            "has_nvidia_gsp_firmware": self.has_nvidia_gsp_firmware,
            "fabric_boot_safe": self.fabric_boot_safe,
            "entry_count": self.entry_count,
        }


@dataclass(frozen=True, slots=True)
class BundleReport:
    """Verification report for a (vmlinuz, initrd) pair against a SparkProfile."""

    profile_name: str
    ok: bool
    kernel_is_arm64_image: bool
    missing_extensions: tuple[str, ...]
    present_forbidden_extensions: tuple[str, ...]
    has_rtl8127_firmware: bool
    has_nvidia_gsp_firmware: bool
    found_extensions: tuple[str, ...]
    errors: tuple[str, ...]
    fabric_boot_safe: bool = True

    def to_dict(self) -> dict[str, object]:
        """Serialize bundle report to JSON-compatible primitives."""
        return {
            "profile": self.profile_name,
            "ok": self.ok,
            "kernel_is_arm64_image": self.kernel_is_arm64_image,
            "missing_extensions": list(self.missing_extensions),
            "present_forbidden_extensions": list(self.present_forbidden_extensions),
            "has_rtl8127_firmware": self.has_rtl8127_firmware,
            "has_nvidia_gsp_firmware": self.has_nvidia_gsp_firmware,
            "fabric_boot_safe": self.fabric_boot_safe,
            "found_extensions": list(self.found_extensions),
            "errors": list(self.errors),
        }


@dataclass(frozen=True, slots=True)
class ManifestReport:
    """Validation report for a Liferaft BootTarget manifest JSON file."""

    profile_name: str
    ok: bool
    api_version: str
    kind: str
    kernel_sha256_valid: bool
    initrd_sha256_valid: bool
    cmdline_ok: bool
    errors: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize manifest report to JSON-compatible primitives."""
        return {
            "profile": self.profile_name,
            "ok": self.ok,
            "api_version": self.api_version,
            "kind": self.kind,
            "kernel_sha256_valid": self.kernel_sha256_valid,
            "initrd_sha256_valid": self.initrd_sha256_valid,
            "cmdline_ok": self.cmdline_ok,
            "errors": list(self.errors),
        }


def _align4(offset: int) -> int:
    return (offset + 3) & ~3


def _parse_extension_names(extensions_yaml: str) -> tuple[str, ...]:
    names: list[str] = []
    for match in EXT_NAME_RE.finditer(extensions_yaml):
        candidate = match.group(1)
        if candidate not in names:
            names.append(candidate)
    return tuple(names)


def _parse_extension_image_map(extensions_yaml: str) -> dict[str, str]:
    image_map: dict[str, str] = {}
    for match in EXT_LAYER_RE.finditer(extensions_yaml):
        image_name, ext_name = match.group(1), match.group(2)
        image_map[ext_name] = image_name
    return image_map


def _yaml_blocks_unconfigured_boot(service_yaml: str) -> bool:
    for raw_line in service_yaml.splitlines():
        uncommented = raw_line.split("#", 1)[0].strip()
        if FABRIC_CONFIG_TRUE_RE.match(uncommented):
            return True
    return False


def _inspect_fabric_sqsh_boot_safe(sqsh_payload: bytes) -> bool:
    # SquashFS layers in Talos v1.14 use zstd compression (comp_id=6); scan zstd frames
    # directly so verification requires only zstd and never depends on unsquashfs.
    zstd_bin = shutil.which("zstd")
    if zstd_bin is None:
        return True
    pos = 0
    while (idx := sqsh_payload.find(ZSTD_MAGIC, pos)) != -1:
        proc = subprocess.run(
            [zstd_bin, "-dc"],
            input=sqsh_payload[idx:],
            capture_output=True,
            check=False,
        )
        match = FABRIC_SERVICE_YAML_RE.search(proc.stdout)
        if match is not None:
            service_text = match.group(0).decode("utf-8", errors="replace")
            return not _yaml_blocks_unconfigured_boot(service_text)
        pos = idx + len(ZSTD_MAGIC)
    return True


def _read_cpio_entry(raw_cpio: bytes, start: int) -> tuple[str, bytes, int] | None:
    total_len = len(raw_cpio)
    offset = start
    while offset < total_len and raw_cpio[offset] == 0:
        offset += 1
    if offset + CPIO_HEADER_LEN > total_len:
        return None
    if raw_cpio[offset : offset + 6] != CPIO_NEWC_MAGIC:
        return None
    try:
        file_size = int(raw_cpio[offset + 54 : offset + 62], 16)
        name_size = int(raw_cpio[offset + 94 : offset + 102], 16)
    except ValueError:
        return None
    name_start = offset + CPIO_HEADER_LEN
    name_end = name_start + name_size
    if name_end > total_len or name_size == 0:
        return None
    data_start = _align4(name_end)
    data_end = data_start + file_size
    if data_end > total_len:
        return None
    name = raw_cpio[name_start : name_end - 1].decode("utf-8", errors="replace")
    return (name, raw_cpio[data_start:data_end], _align4(data_end))


def inspect_initrd_cpio(raw_cpio: bytes) -> InitrdInspection:
    """Parse an uncompressed newc (070701) cpio stream for Spark extensions and firmware."""
    offset = 0
    extensions: list[str] = []
    has_rtl = False
    has_gsp = False
    fabric_boot_safe = True
    entries = 0
    sqsh_payloads: dict[str, bytes] = {}
    ext_image_map: dict[str, str] = {}

    while (entry := _read_cpio_entry(raw_cpio, offset)) is not None:
        name, payload, offset = entry
        if name == CPIO_TRAILER:
            continue
        entries += 1
        has_rtl = has_rtl or (RTL8127_FIRMWARE_MARKER in name)
        has_gsp = has_gsp or (NVIDIA_GSP_MARKER in name)
        if name.endswith(".sqsh"):
            sqsh_payloads[name] = payload
        elif name.endswith("sparkos-fabric.yaml"):
            yaml_text = payload.decode("utf-8", errors="replace")
            if _yaml_blocks_unconfigured_boot(yaml_text):
                fabric_boot_safe = False
        elif name.endswith("extensions.yaml"):
            ext_text = payload.decode("utf-8", errors="replace")
            ext_image_map.update(_parse_extension_image_map(ext_text))
            for ext_name in _parse_extension_names(ext_text):
                if ext_name not in extensions:
                    extensions.append(ext_name)

    fabric_image = ext_image_map.get("sparkos-fabric")
    if fabric_boot_safe and fabric_image is not None and fabric_image in sqsh_payloads:
        fabric_boot_safe = _inspect_fabric_sqsh_boot_safe(sqsh_payloads[fabric_image])

    return InitrdInspection(
        extensions=tuple(extensions),
        has_rtl8127_firmware=has_rtl,
        has_nvidia_gsp_firmware=has_gsp,
        entry_count=entries,
        fabric_boot_safe=fabric_boot_safe,
    )


def _check_arm64_kernel_header(kernel_path: Path) -> bool:
    with kernel_path.open("rb") as handle:
        header = handle.read(64)
    if len(header) < ARM64_IMAGE_MAGIC_OFFSET + 4:
        return False
    is_pe_efi = header[:2] == PE_MAGIC
    is_arm64_image = (
        header[ARM64_IMAGE_MAGIC_OFFSET : ARM64_IMAGE_MAGIC_OFFSET + 4] == ARM64_IMAGE_MAGIC
    )
    return is_pe_efi or is_arm64_image


def _run_decompressor(tool_name: str, initrd_path: Path) -> bytes:
    binary = shutil.which(tool_name)
    if binary is None:
        raise FileNotFoundError(f"Required decompressor {tool_name!r} not found on PATH")
    return subprocess.check_output([binary, "-dc", str(initrd_path)])


def _decompress_initrd(initrd_path: Path) -> bytes:
    with initrd_path.open("rb") as handle:
        magic = handle.read(8)
    if magic.startswith(ZSTD_MAGIC):
        return _run_decompressor("zstd", initrd_path)
    if magic.startswith(XZ_MAGIC):
        return _run_decompressor("xz", initrd_path)
    if magic.startswith(CPIO_NEWC_MAGIC):
        return initrd_path.read_bytes()
    raise ValueError(f"Unsupported initrd format in {initrd_path} (magic={magic.hex()})")


def _extension_matches(found_extensions: tuple[str, ...], target: str) -> bool:
    return any(ext == target or ext.endswith(f"/{target}") for ext in found_extensions)


def verify_bundle(kernel_path: Path, initrd_path: Path, profile: SparkProfile) -> BundleReport:
    """Verify kernel binary header and initrd extensions/firmware against a SparkProfile."""
    errors: list[str] = []
    if not kernel_path.is_file():
        errors.append(f"kernel not found: {kernel_path}")
    if not initrd_path.is_file():
        errors.append(f"initrd not found: {initrd_path}")
    if errors:
        return BundleReport(
            profile_name=profile.name,
            ok=False,
            kernel_is_arm64_image=False,
            missing_extensions=profile.required_extensions,
            present_forbidden_extensions=(),
            has_rtl8127_firmware=False,
            has_nvidia_gsp_firmware=False,
            found_extensions=(),
            errors=tuple(errors),
        )

    kernel_ok = _check_arm64_kernel_header(kernel_path)
    if not kernel_ok:
        errors.append("kernel header is neither ARM64 Image nor PE32+ EFI stub")

    raw_cpio = _decompress_initrd(initrd_path)
    inspection = inspect_initrd_cpio(raw_cpio)
    missing = tuple(
        ext
        for ext in profile.required_extensions
        if not _extension_matches(inspection.extensions, ext)
    )
    forbidden = tuple(
        ext
        for ext in profile.forbidden_extensions
        if _extension_matches(inspection.extensions, ext)
    )
    if missing:
        errors.append(f"missing required extensions: {', '.join(missing)}")
    if forbidden:
        errors.append(f"forbidden extensions present: {', '.join(forbidden)}")
    if not inspection.has_rtl8127_firmware:
        errors.append(f"missing Realtek 10GbE firmware ({RTL8127_FIRMWARE_MARKER})")
    if not inspection.has_nvidia_gsp_firmware:
        errors.append(f"missing NVIDIA GSP firmware ({NVIDIA_GSP_MARKER})")
    if not inspection.fabric_boot_safe:
        errors.append(
            "sparkos-fabric depends on configuration: true, which hangs Talos StartAllServices "
            "and triggers a 70m BootTimeout reboot on unconfigured nodes (upgrade to >= 6f61d046cf)"
        )

    return BundleReport(
        profile_name=profile.name,
        ok=not errors,
        kernel_is_arm64_image=kernel_ok,
        missing_extensions=missing,
        present_forbidden_extensions=forbidden,
        has_rtl8127_firmware=inspection.has_rtl8127_firmware,
        has_nvidia_gsp_firmware=inspection.has_nvidia_gsp_firmware,
        found_extensions=inspection.extensions,
        errors=tuple(errors),
        fabric_boot_safe=inspection.fabric_boot_safe,
    )


def verify_boot_target_manifest(manifest_path: Path, profile: SparkProfile) -> ManifestReport:
    """Validate a liferaft.io/v1alpha1 BootTarget manifest against a SparkProfile."""
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TypeError("BootTarget manifest must be a JSON object")

    api_version = str(raw.get("apiVersion", ""))
    kind = str(raw.get("kind", ""))
    errors: list[str] = []

    if api_version != "liferaft.io/v1alpha1":
        errors.append(f"unexpected apiVersion: {api_version!r}")
    if kind != "BootTarget":
        errors.append(f"unexpected kind: {kind!r}")

    kernel_obj = raw.get("kernel")
    kernel_sha = str(kernel_obj.get("sha256", "")) if isinstance(kernel_obj, dict) else ""
    kernel_sha_ok = bool(SHA256_RE.match(kernel_sha))
    if not kernel_sha_ok:
        errors.append("kernel.sha256 must be a 64-character lowercase hex digest")

    initrds_obj = raw.get("initrds")
    initrd_sha_ok = False
    if isinstance(initrds_obj, list) and initrds_obj and isinstance(initrds_obj[0], dict):
        initrd_sha = str(initrds_obj[0].get("sha256", ""))
        initrd_sha_ok = bool(SHA256_RE.match(initrd_sha))
    if not initrd_sha_ok:
        errors.append("initrds[0].sha256 must be a 64-character lowercase hex digest")

    cmdline = str(raw.get("cmdline", ""))
    cmdline_report = validate_cmdline(cmdline, profile)
    if not cmdline_report.ok:
        if cmdline_report.missing_required:
            errors.append(
                f"cmdline missing required args: {', '.join(cmdline_report.missing_required)}"
            )
        if cmdline_report.present_forbidden:
            errors.append(
                f"cmdline has forbidden args: {', '.join(cmdline_report.present_forbidden)}"
            )

    return ManifestReport(
        profile_name=profile.name,
        ok=not errors,
        api_version=api_version,
        kind=kind,
        kernel_sha256_valid=kernel_sha_ok,
        initrd_sha256_valid=initrd_sha_ok,
        cmdline_ok=cmdline_report.ok,
        errors=tuple(errors),
    )
