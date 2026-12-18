"""Tests for QEMU accelerator selection, boot log assertions, and CLI contracts."""

from __future__ import annotations

import json
import time
from typing import TYPE_CHECKING

import pytest

from talos_dgx_spark.cli import main
from talos_dgx_spark.profiles import (
    OFFICIAL_4K_PROFILE,
    OPEN_64K_PROFILE,
    PAGE_SIZE_4K,
    PAGE_SIZE_64K,
)
from talos_dgx_spark.qemu_harness import (
    QemuBootConfig,
    build_qemu_command,
    evaluate_serial_log,
    select_accelerator,
)

if TYPE_CHECKING:
    from pathlib import Path

SAMPLE_64K_SERIAL_LOG = (
    "[    0.000000] Booting Linux on physical CPU 0x0000000000 [0x000f0510]\n"
    "[    0.000000] Linux version 6.18.67-talos-dgx1022.13-64k (talos@dgx-builder) #1 SMP\n"
    f"[    0.000000] Kernel command line: {OPEN_64K_PROFILE.default_qemu_cmdline()}\n"
    "[    0.000000] Built 1 zonelists, mobility grouping on.  Total pages: 32768\n"
    "[    0.331917] HugeTLB: registered 512 MiB page size, pre-allocated 0 pages\n"
    "[    1.718109] [talos] [initramfs] booting Talos v1.14.8\n"
    "[    5.101919] [talos] service[machined](Running): Health check successful\n"
    "[    5.173752] [talos] service[containerd](Running): Health check successful\n"
    "[   10.918045] [talos] entering maintenance service\n"
)


@pytest.mark.unit
def test_select_accelerator_forces_tcg_for_64k_on_apple_silicon() -> None:
    assert select_accelerator(PAGE_SIZE_64K, host_system="Darwin", host_machine="arm64") == (
        "tcg",
        "max",
    )
    assert select_accelerator(PAGE_SIZE_4K, host_system="Darwin", host_machine="arm64") == (
        "hvf",
        "host",
    )
    assert select_accelerator(
        PAGE_SIZE_64K,
        host_system="Linux",
        host_machine="aarch64",
        kvm_available=True,
    ) == ("kvm", "host")
    assert select_accelerator(
        PAGE_SIZE_64K,
        host_system="Linux",
        host_machine="x86_64",
        kvm_available=True,
    ) == ("tcg", "max")


@pytest.mark.component
def test_build_qemu_command_uses_expected_virt_flags(tmp_path: Path) -> None:
    cfg = QemuBootConfig(
        kernel_path=tmp_path / "vmlinuz",
        initrd_path=tmp_path / "initrd-0.img",
        profile=OPEN_64K_PROFILE,
        accelerator="tcg",
    )
    argv = build_qemu_command(cfg)
    assert argv[0] == "qemu-system-aarch64"
    assert "-M" in argv
    assert "virt,gic-version=3" in argv
    assert "-accel" in argv
    assert "tcg" in argv
    assert "transparent_hugepage=never" in argv[-1]

    sim_cfg = QemuBootConfig(
        kernel_path=tmp_path / "vmlinuz",
        initrd_path=tmp_path / "initrd-0.img",
        profile=OPEN_64K_PROFILE,
        accelerator="tcg",
        topology="spark-sim",
        nvme_image_path=tmp_path / "nvme0.raw",
        talos_api_port=50099,
    )
    sim_argv = build_qemu_command(sim_cfg)
    assert "iommu=smmuv3" in sim_argv[2]
    assert any("nvme,bus=rp0" in arg for arg in sim_argv)
    assert any("hostfwd=tcp:127.0.0.1:50099-:50000" in arg for arg in sim_argv)


@pytest.mark.functional
def test_evaluate_serial_log_spark_sim_verifies_smmuv3_nvme_and_three_nics() -> None:
    sim_log = (
        SAMPLE_64K_SERIAL_LOG
        + "[    0.349970] iommu: Default domain type: Translated\n"
        + "[    0.735122] arm-smmu-v3 9050000.smmuv3: ias 44-bit, oas 44-bit\n"
        + "[    6.517794] nvme nvme0: pci function 0000:01:00.0\n"
        + "[    7.434494] virtio_net virtio3 ens4: renamed from eth2\n"
        + "[    7.482205] virtio_net virtio2 ens3: renamed from eth1\n"
        + "[    7.497743] virtio_net virtio1 ens2: renamed from eth0\n"
    )
    ok_report = evaluate_serial_log(
        sim_log, OPEN_64K_PROFILE, memory_mib=2048, topology="spark-sim"
    )
    assert ok_report.ok is True
    assert ok_report.smmuv3_verified is True
    assert ok_report.nvme_verified is True
    assert ok_report.nic_count_observed == 3

    bad_iommu = sim_log.replace(
        "iommu: Default domain type: Translated",
        "iommu: Default domain type: Passthrough",
    )
    bad_report = evaluate_serial_log(
        bad_iommu, OPEN_64K_PROFILE, memory_mib=2048, topology="spark-sim"
    )
    assert bad_report.ok is False
    assert bad_report.smmuv3_verified is False


@pytest.mark.functional
def test_evaluate_serial_log_passes_complete_open_64k_boot() -> None:
    report = evaluate_serial_log(
        SAMPLE_64K_SERIAL_LOG,
        OPEN_64K_PROFILE,
        memory_mib=2048,
        elapsed_seconds=15.1,
    )
    assert report.ok is True
    assert report.kernel_release_matches is True
    assert report.page_size_verified is True
    assert report.hugetlb_verified is True
    assert report.machined_healthy is True
    assert report.containerd_healthy is True
    assert report.reached_maintenance is True
    assert report.fatal_markers_found == ()
    assert report.total_pages_observed == 32768


@pytest.mark.regression
def test_evaluate_serial_log_catches_4k_page_count_and_libcrypto_crash() -> None:
    bad_log = SAMPLE_64K_SERIAL_LOG.replace("Total pages: 32768", "Total pages: 524288")
    bad_log += "\n[   11.2] iscsid: error while loading shared libraries: libcrypto.so.4\n"
    bad_log += (
        "[    6.8] [talos] service[ext-sparkos-fabric](Waiting): "
        "Waiting for extension service config\n"
    )
    report = evaluate_serial_log(bad_log, OPEN_64K_PROFILE, memory_mib=2048)
    assert report.ok is False
    assert report.page_size_verified is False
    assert "libcrypto.so.4" in report.fatal_markers_found
    assert "Waiting for extension service config" in report.fatal_markers_found


@pytest.mark.acceptance
def test_cli_verify_cmdline_and_benchmarks_acceptance(
    capsys: pytest.CaptureFixture[str],
) -> None:
    rc_ok = main(
        [
            "verify-cmdline",
            "--profile",
            "open-64k",
            "--cmdline",
            OPEN_64K_PROFILE.default_qemu_cmdline(),
        ]
    )
    out_ok = json.loads(capsys.readouterr().out)
    assert rc_ok == 0
    assert out_ok["status"] == "ok"
    assert out_ok["checks_passed"] == 2

    rc_bench = main(["benchmarks"])
    out_bench = json.loads(capsys.readouterr().out)
    assert rc_bench == 0
    assert out_bench["status"] == "ok"
    assert out_bench["checks_total"] == 3


@pytest.mark.contract
def test_cli_profile_contract_envelope(capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["profile", "--name", "open-64k"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert payload["project"] == "talos-dgx-spark"
    assert payload["command"] == "profile"
    assert payload["status"] == "ok"
    assert payload["profile"] == "open-64k"
    assert payload["checks_passed"] == 1
    assert payload["checks_total"] == 1


@pytest.mark.integration
def test_cli_verify_manifest_integration(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    manifest = tmp_path / "boot-target.json"
    manifest.write_text(
        json.dumps(
            {
                "apiVersion": "liferaft.io/v1alpha1",
                "kind": "BootTarget",
                "kernel": {"url": "http://artifacts/vmlinuz", "sha256": "0" * 64},
                "initrds": [{"url": "http://artifacts/initrd-0.img", "sha256": "1" * 64}],
                "cmdline": OFFICIAL_4K_PROFILE.default_qemu_cmdline(),
            }
        ),
        encoding="utf-8",
    )
    rc = main(["verify-manifest", "--profile", "official-4k", "--manifest", str(manifest)])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert payload["status"] == "ok"
    assert payload["checks_passed"] == 5


@pytest.mark.benchmark
def test_benchmark_serial_log_evaluation_throughput() -> None:
    start = time.perf_counter()
    for _ in range(250):
        report = evaluate_serial_log(SAMPLE_64K_SERIAL_LOG, OPEN_64K_PROFILE, memory_mib=2048)
        assert report.ok is True
    elapsed = time.perf_counter() - start
    assert elapsed < 1.0


@pytest.mark.performance
def test_performance_cli_profile_latency_budget(capsys: pytest.CaptureFixture[str]) -> None:
    start = time.perf_counter()
    rc = main(["profile", "--name", "open-64k"])
    elapsed = time.perf_counter() - start
    capsys.readouterr()
    assert rc == 0
    assert elapsed < 0.25
