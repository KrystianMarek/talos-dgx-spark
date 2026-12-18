"""Unit, component, regression, property, and fuzz tests for bundle and manifest verification."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from talos_dgx_spark.artifacts import (
    ARM64_IMAGE_MAGIC,
    ARM64_IMAGE_MAGIC_OFFSET,
    CPIO_NEWC_MAGIC,
    CPIO_TRAILER,
    inspect_initrd_cpio,
    verify_boot_target_manifest,
    verify_bundle,
)
from talos_dgx_spark.profiles import OPEN_64K_PROFILE


def _pad4(data: bytes) -> bytes:
    rem = len(data) % 4
    return data if rem == 0 else data + b"\x00" * (4 - rem)


def _build_cpio(entries: list[tuple[str, bytes]]) -> bytes:
    chunks: list[bytes] = []
    for index, (name, payload) in enumerate([*entries, (CPIO_TRAILER, b"")], start=1):
        name_bytes = name.encode("utf-8") + b"\x00"
        header = (
            CPIO_NEWC_MAGIC.decode("ascii")
            + f"{index:08x}"
            + f"{0o100644:08x}"
            + f"{0:08x}" * 4
            + f"{len(payload):08x}"
            + f"{0:08x}" * 4
            + f"{len(name_bytes):08x}"
            + f"{0:08x}"
        ).encode("ascii")
        chunks.append(_pad4(header + name_bytes))
        chunks.append(_pad4(payload))
    return b"".join(chunks)


def _make_valid_64k_cpio(*, include_iscsi: bool = False) -> bytes:
    ext_lines = [
        "version: v1alpha1",
        "layers:",
        "  - image: local/nvidia-open-gpu-kernel-modules-lts",
        "    metadata:",
        "      name: nvidia-open-gpu-kernel-modules-lts",
        "  - image: local/nvidia-container-toolkit-lts",
        "    metadata:",
        "      name: nvidia-container-toolkit-lts",
        "  - image: ghcr.io/siderolabs/realtek-firmware:20261124",
        "    metadata:",
        "      name: realtek-firmware",
        "  - image: ghcr.io/siderolabs/util-linux-tools:2.42.2",
        "    metadata:",
        "      name: util-linux-tools",
    ]
    if include_iscsi:
        ext_lines.extend(
            [
                "  - image: ghcr.io/siderolabs/iscsi-tools:v0.2.0",
                "    metadata:",
                "      name: iscsi-tools",
            ]
        )
    return _build_cpio(
        [
            ("usr/local/etc/extensions.yaml", ("\n".join(ext_lines) + "\n").encode("utf-8")),
            ("usr/lib/firmware/rtl_nic/rtl8127a-1.fw", b"RTL8127"),
            ("usr/lib/firmware/nvidia/580.178.04/gsp_ga10x.bin", b"GSP"),
        ]
    )


def _make_arm64_kernel_bytes() -> bytes:
    buf = bytearray(64)
    buf[0:2] = b"MZ"
    buf[ARM64_IMAGE_MAGIC_OFFSET : ARM64_IMAGE_MAGIC_OFFSET + 4] = ARM64_IMAGE_MAGIC
    return bytes(buf)


@pytest.mark.unit
def test_inspect_initrd_cpio_finds_extensions_and_firmware() -> None:
    inspection = inspect_initrd_cpio(_make_valid_64k_cpio())
    assert inspection.has_rtl8127_firmware is True
    assert inspection.has_nvidia_gsp_firmware is True
    assert inspection.entry_count == 3
    assert "realtek-firmware" in inspection.extensions
    assert "nvidia-open-gpu-kernel-modules-lts" in inspection.extensions


@pytest.mark.component
def test_verify_bundle_accepts_valid_open_64k_bundle(tmp_path: Path) -> None:
    kernel = tmp_path / "vmlinuz"
    initrd = tmp_path / "initrd-0.img"
    kernel.write_bytes(_make_arm64_kernel_bytes())
    initrd.write_bytes(_make_valid_64k_cpio())

    report = verify_bundle(kernel, initrd, OPEN_64K_PROFILE)
    assert report.ok is True
    assert report.kernel_is_arm64_image is True
    assert report.missing_extensions == ()
    assert report.present_forbidden_extensions == ()


@pytest.mark.regression
def test_verify_bundle_rejects_iscsi_tools_on_open_64k(tmp_path: Path) -> None:
    kernel = tmp_path / "vmlinuz"
    initrd = tmp_path / "initrd-0.img"
    kernel.write_bytes(_make_arm64_kernel_bytes())
    initrd.write_bytes(_make_valid_64k_cpio(include_iscsi=True))

    report = verify_bundle(kernel, initrd, OPEN_64K_PROFILE)
    assert report.ok is False
    assert "iscsi-tools" in report.present_forbidden_extensions


@pytest.mark.regression
def test_verify_bundle_rejects_blocking_sparkos_fabric_config_dep(tmp_path: Path) -> None:
    kernel = tmp_path / "vmlinuz"
    initrd = tmp_path / "initrd-0.img"
    kernel.write_bytes(_make_arm64_kernel_bytes())
    ext_yaml = (
        b"layers:\n"
        b"  - image: 0.sqsh\n    metadata:\n"
        b"      name: nvidia-open-gpu-kernel-modules-lts\n"
        b"  - image: 2.sqsh\n    metadata:\n"
        b"      name: nvidia-container-toolkit-lts\n"
        b"  - image: 3.sqsh\n    metadata:\n"
        b"      name: sparkos-fabric\n"
        b"  - image: 4.sqsh\n    metadata:\n"
        b"      name: realtek-firmware\n"
        b"  - image: 5.sqsh\n    metadata:\n"
        b"      name: util-linux-tools\n"
    )
    bad_fabric_yaml = (
        b"name: sparkos-fabric\n"
        b"container:\n"
        b"  entrypoint: /sparkos-fabric\n"
        b"depends:\n"
        b"  - configuration: true\n"
        b"restart: always\n"
    )
    bad_cpio = _build_cpio(
        [
            ("usr/local/etc/extensions.yaml", ext_yaml),
            ("usr/local/etc/containers/sparkos-fabric.yaml", bad_fabric_yaml),
            ("usr/lib/firmware/rtl_nic/rtl8127a-1.fw", b"RTL8127"),
            ("usr/lib/firmware/nvidia/580.178.04/gsp_ga10x.bin", b"GSP"),
        ]
    )
    initrd.write_bytes(bad_cpio)

    bad_report = verify_bundle(kernel, initrd, OPEN_64K_PROFILE)
    assert bad_report.ok is False
    assert bad_report.fabric_boot_safe is False

    good_fabric_yaml = (
        b"name: sparkos-fabric\n"
        b"container:\n"
        b"  entrypoint: /sparkos-fabric\n"
        b"depends:\n"
        b"  # Wait for apid rather than configuration: true.\n"
        b"  - service: apid\n"
        b"restart: untilSuccess\n"
    )
    good_cpio = _build_cpio(
        [
            ("usr/local/etc/extensions.yaml", ext_yaml),
            ("usr/local/etc/containers/sparkos-fabric.yaml", good_fabric_yaml),
            ("usr/lib/firmware/rtl_nic/rtl8127a-1.fw", b"RTL8127"),
            ("usr/lib/firmware/nvidia/580.178.04/gsp_ga10x.bin", b"GSP"),
        ]
    )
    initrd.write_bytes(good_cpio)

    good_report = verify_bundle(kernel, initrd, OPEN_64K_PROFILE)
    assert good_report.ok is True
    assert good_report.fabric_boot_safe is True


@pytest.mark.component
def test_verify_boot_target_manifest_valid_and_invalid(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    good = {
        "apiVersion": "liferaft.io/v1alpha1",
        "kind": "BootTarget",
        "kernel": {"url": "http://example/vmlinuz", "sha256": "a" * 64},
        "initrds": [{"url": "http://example/initrd-0.img", "sha256": "b" * 64}],
        "cmdline": OPEN_64K_PROFILE.default_qemu_cmdline(),
    }
    manifest.write_text(json.dumps(good), encoding="utf-8")
    ok_report = verify_boot_target_manifest(manifest, OPEN_64K_PROFILE)
    assert ok_report.ok is True

    bad = dict(good)
    bad["cmdline"] = "console=ttyAMA0 iommu.passthrough=1"
    manifest.write_text(json.dumps(bad), encoding="utf-8")
    bad_report = verify_boot_target_manifest(manifest, OPEN_64K_PROFILE)
    assert bad_report.ok is False
    assert bad_report.cmdline_ok is False


@pytest.mark.property
@given(extra_name=st.from_regex(r"[a-z][a-z0-9-]{2,20}", fullmatch=True))
def test_property_manifest_roundtrip_with_extra_extension(extra_name: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        kernel = root / "vmlinuz"
        initrd = root / "initrd.cpio"
        kernel.write_bytes(_make_arm64_kernel_bytes())
        cpio = _build_cpio(
            [
                (
                    "usr/local/etc/extensions.yaml",
                    (
                        "layers:\n"
                        "  - metadata:\n      name: nvidia-open-gpu-kernel-modules-lts\n"
                        "  - metadata:\n      name: nvidia-container-toolkit-lts\n"
                        "  - metadata:\n      name: realtek-firmware\n"
                        "  - metadata:\n      name: util-linux-tools\n"
                        f"  - metadata:\n      name: {extra_name}\n"
                    ).encode(),
                ),
                ("usr/lib/firmware/rtl_nic/rtl8127a-1.fw", b"fw"),
                ("usr/lib/firmware/nvidia/580.178.04/gsp_ga10x.bin", b"gsp"),
            ]
        )
        initrd.write_bytes(cpio)
        report = verify_bundle(kernel, initrd, OPEN_64K_PROFILE)
        if extra_name == "iscsi-tools":
            assert report.ok is False
        else:
            assert report.ok is True


@pytest.mark.fuzz
@given(corrupt_bytes=st.binary(max_size=512))
def test_fuzz_inspect_initrd_cpio_handles_arbitrary_bytes(corrupt_bytes: bytes) -> None:
    inspection = inspect_initrd_cpio(corrupt_bytes)
    assert inspection.entry_count >= 0
