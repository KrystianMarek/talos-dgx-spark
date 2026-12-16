"""Optimized Talos Linux toolkit and QEMU verification harness for NVIDIA DGX Spark."""

from talos_dgx_spark.artifacts import (
    BundleReport,
    InitrdInspection,
    ManifestReport,
    inspect_initrd_cpio,
    verify_boot_target_manifest,
    verify_bundle,
)
from talos_dgx_spark.profiles import (
    PROFILES,
    VERIFIED_BENCHMARKS,
    BenchmarkRecord,
    CmdlineReport,
    SparkProfile,
    get_profile,
    validate_cmdline,
)
from talos_dgx_spark.qemu_harness import (
    QemuBootConfig,
    QemuBootReport,
    build_qemu_command,
    evaluate_serial_log,
    run_qemu_boot_test,
    select_accelerator,
)

__all__ = [
    "PROFILES",
    "VERIFIED_BENCHMARKS",
    "BenchmarkRecord",
    "BundleReport",
    "CmdlineReport",
    "InitrdInspection",
    "ManifestReport",
    "QemuBootConfig",
    "QemuBootReport",
    "SparkProfile",
    "build_qemu_command",
    "evaluate_serial_log",
    "get_profile",
    "inspect_initrd_cpio",
    "run_qemu_boot_test",
    "select_accelerator",
    "validate_cmdline",
    "verify_boot_target_manifest",
    "verify_bundle",
]
