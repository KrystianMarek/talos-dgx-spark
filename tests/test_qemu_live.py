"""Live qemu-system-aarch64 boot verification test (opt-in via -m qemu)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from talos_dgx_spark.artifacts import verify_bundle
from talos_dgx_spark.profiles import get_profile
from talos_dgx_spark.qemu_harness import QemuBootConfig, run_qemu_boot_test


@pytest.mark.qemu
def test_live_qemu_aarch64_boots_spark_bundle() -> None:
    kernel_env = os.environ.get("SPARK_KERNEL", "")
    initrd_env = os.environ.get("SPARK_INITRD", "")
    if not kernel_env or not initrd_env:
        pytest.skip("Set SPARK_KERNEL and SPARK_INITRD to execute live QEMU boot tests")

    profile = get_profile(os.environ.get("SPARK_PROFILE", "open-64k"))
    kernel = Path(kernel_env)
    initrd = Path(initrd_env)

    bundle = verify_bundle(kernel, initrd, profile)
    assert bundle.ok is True, f"bundle verification failed: {bundle.errors}"

    report = run_qemu_boot_test(
        QemuBootConfig(
            kernel_path=kernel,
            initrd_path=initrd,
            profile=profile,
            memory_mib=int(os.environ.get("SPARK_QEMU_MEM_MIB", "4096")),
            smp=int(os.environ.get("SPARK_QEMU_SMP", "4")),
            timeout_seconds=float(os.environ.get("SPARK_QEMU_TIMEOUT", "60")),
            topology="spark-sim",
        )
    )
    assert report.ok is True, f"QEMU boot failed: {report.errors}"
    assert report.smmuv3_verified is True
    assert report.nvme_verified is True
    assert report.nic_count_observed >= 3
    assert report.page_size_verified is True
    assert report.hugetlb_verified is True
    assert report.reached_maintenance is True
    assert report.fatal_markers_found == ()
