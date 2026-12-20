"""JSON-contract CLI for talos-dgx-spark profile, bundle, manifest, and QEMU verification."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from talos_dgx_spark.artifacts import verify_boot_target_manifest, verify_bundle
from talos_dgx_spark.profiles import VERIFIED_BENCHMARKS, get_profile, validate_cmdline
from talos_dgx_spark.qemu_harness import (
    DEFAULT_MEMORY_MIB,
    DEFAULT_SMP,
    DEFAULT_TIMEOUT_SECONDS,
    QemuBootConfig,
    run_qemu_boot_test,
)
from talos_dgx_spark.upstream import (
    DEFAULT_LOCKFILE_REL,
    DEFAULT_WATCHLIST_REL,
    run_upstream_audit,
)
from talos_dgx_spark.upstream import (
    DEFAULT_TIMEOUT_SECONDS as DEFAULT_UPSTREAM_TIMEOUT,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

PROJECT_NAME = "talos-dgx-spark"
SPARK_SIM_MIN_NICS = 3


def _emit(payload: dict[str, object]) -> None:
    print(json.dumps(payload, sort_keys=True))


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROJECT_NAME,
        description="Optimized Talos Linux verification & QEMU boot harness for NVIDIA DGX Spark.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_profile = sub.add_parser("profile", help="Inspect a canonical DGX Spark Talos profile")
    p_profile.add_argument("--name", default="open-64k", help="Profile name (open-64k|official-4k)")

    p_cmd = sub.add_parser("verify-cmdline", help="Validate kernel cmdline flags for GB10")
    p_cmd.add_argument("--profile", default="open-64k", help="Profile name")
    p_cmd.add_argument("--cmdline", required=True, help="Kernel command line string")

    p_bundle = sub.add_parser("verify-bundle", help="Verify kernel header and initrd extensions")
    p_bundle.add_argument("--profile", default="open-64k", help="Profile name")
    p_bundle.add_argument("--kernel", required=True, type=Path, help="Path to vmlinuz")
    p_bundle.add_argument("--initrd", required=True, type=Path, help="Path to initrd-0.img")

    p_man = sub.add_parser("verify-manifest", help="Validate a Liferaft BootTarget manifest JSON")
    p_man.add_argument("--profile", default="open-64k", help="Profile name")
    p_man.add_argument("--manifest", required=True, type=Path, help="Path to manifest JSON")

    p_qemu = sub.add_parser("qemu-test", help="Boot kernel+initrd under qemu-system-aarch64")
    p_qemu.add_argument("--profile", default="open-64k", help="Profile name")
    p_qemu.add_argument("--kernel", required=True, type=Path, help="Path to vmlinuz")
    p_qemu.add_argument("--initrd", required=True, type=Path, help="Path to initrd-0.img")
    p_qemu.add_argument("--memory-mib", type=int, default=DEFAULT_MEMORY_MIB)
    p_qemu.add_argument("--smp", type=int, default=DEFAULT_SMP)
    p_qemu.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS)
    p_qemu.add_argument("--accel", default=None, help="Override QEMU accelerator (tcg|hvf|kvm)")
    p_qemu.add_argument(
        "--topology",
        choices=("minimal", "spark-sim"),
        default="spark-sim",
        help="QEMU hardware topology (minimal or spark-sim with SMMUv3 + NVMe + 3x NICs)",
    )
    p_qemu.add_argument(
        "--talos-api-port",
        type=int,
        default=None,
        help="Optional localhost TCP port forwarded to guest Talos apid :50000 in spark-sim",
    )
    p_qemu.add_argument("--save-log", type=Path, default=None, help="Persist serial console log")

    sub.add_parser("benchmarks", help="Emit verified DGX Spark Talos 4K vs 64K benchmark table")

    p_up = sub.add_parser(
        "check-upstream",
        help="Check upstream kernel, NVIDIA driver, CUDA, Spark firmware, and CNI updates",
    )
    p_up.add_argument(
        "--watchlist",
        type=Path,
        default=DEFAULT_WATCHLIST_REL,
        help="Path to upstream-watchlist.json",
    )
    p_up.add_argument(
        "--lockfile",
        type=Path,
        default=DEFAULT_LOCKFILE_REL,
        help="Path to talos-dgx-kernel.lock.json for pin alignment verification",
    )
    p_up.add_argument(
        "--offline",
        action="store_true",
        help="Validate watchlist domains and lockfile alignment without network calls",
    )
    p_up.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_UPSTREAM_TIMEOUT,
        help="Per-source network timeout in seconds",
    )
    p_up.add_argument(
        "--fail-on-updates",
        action="store_true",
        help="Exit non-zero when any tracked upstream source has a newer release",
    )
    return parser


def _handle_check_upstream(args: argparse.Namespace) -> tuple[dict[str, object], int]:
    audit = run_upstream_audit(
        watchlist_path=args.watchlist,
        lockfile_path=args.lockfile,
        offline=bool(args.offline),
        timeout_seconds=float(args.timeout),
    )
    ok_results = sum(1 for item in audit.results if item.status != "error")
    should_fail = (not audit.ok) or (bool(args.fail_on_updates) and audit.updates_available > 0)
    return (
        {
            "project": PROJECT_NAME,
            "command": "check-upstream",
            "status": "error" if should_fail else "ok",
            "profile": "open-64k",
            "checks_passed": ok_results if audit.ok else 0,
            "checks_total": max(audit.sources_checked, 1),
            "details": audit.to_dict(),
        },
        1 if should_fail else 0,
    )


def _handle_qemu_test(args: argparse.Namespace) -> tuple[dict[str, object], int]:
    profile = get_profile(str(args.profile))
    cfg = QemuBootConfig(
        kernel_path=args.kernel,
        initrd_path=args.initrd,
        profile=profile,
        memory_mib=int(args.memory_mib),
        smp=int(args.smp),
        timeout_seconds=float(args.timeout),
        accelerator=args.accel,
        topology=args.topology,
        talos_api_port=args.talos_api_port,
    )
    qemu_report = run_qemu_boot_test(cfg, save_log_path=args.save_log)
    checks = [
        qemu_report.kernel_release_matches,
        qemu_report.cmdline_ok,
        qemu_report.page_size_verified,
        qemu_report.hugetlb_verified,
        qemu_report.talos_version_verified,
        qemu_report.machined_healthy,
        qemu_report.containerd_healthy,
        qemu_report.reached_maintenance,
        not qemu_report.fatal_markers_found,
    ]
    if args.topology == "spark-sim":
        checks.extend(
            [
                qemu_report.smmuv3_verified,
                qemu_report.nvme_verified,
                qemu_report.nic_count_observed >= SPARK_SIM_MIN_NICS,
            ]
        )
    return (
        {
            "project": PROJECT_NAME,
            "command": "qemu-test",
            "status": "ok" if qemu_report.ok else "error",
            "profile": profile.name,
            "checks_passed": sum(int(flag) for flag in checks),
            "checks_total": len(checks),
            "details": qemu_report.to_dict(),
        },
        0 if qemu_report.ok else 1,
    )


def _handle_command(args: argparse.Namespace) -> tuple[dict[str, object], int]:
    cmd = str(args.command)
    result: tuple[dict[str, object], int] | None = None

    if cmd == "profile":
        profile = get_profile(str(args.name))
        result = (
            {
                "project": PROJECT_NAME,
                "command": cmd,
                "status": "ok",
                "profile": profile.name,
                "checks_passed": 1,
                "checks_total": 1,
                "details": profile.to_dict(),
            },
            0,
        )
    elif cmd == "verify-cmdline":
        profile = get_profile(str(args.profile))
        cmdline_report = validate_cmdline(str(args.cmdline), profile)
        passed = int(not cmdline_report.missing_required) + int(
            not cmdline_report.present_forbidden
        )
        result = (
            {
                "project": PROJECT_NAME,
                "command": cmd,
                "status": "ok" if cmdline_report.ok else "error",
                "profile": profile.name,
                "checks_passed": passed,
                "checks_total": 2,
                "details": cmdline_report.to_dict(),
            },
            0 if cmdline_report.ok else 1,
        )
    elif cmd == "verify-bundle":
        profile = get_profile(str(args.profile))
        bundle_report = verify_bundle(args.kernel, args.initrd, profile)
        checks = [
            bundle_report.kernel_is_arm64_image,
            not bundle_report.missing_extensions,
            not bundle_report.present_forbidden_extensions,
            bundle_report.has_rtl8127_firmware,
            bundle_report.has_nvidia_gsp_firmware,
            bundle_report.fabric_boot_safe,
        ]
        result = (
            {
                "project": PROJECT_NAME,
                "command": cmd,
                "status": "ok" if bundle_report.ok else "error",
                "profile": profile.name,
                "checks_passed": sum(int(flag) for flag in checks),
                "checks_total": len(checks),
                "details": bundle_report.to_dict(),
            },
            0 if bundle_report.ok else 1,
        )
    elif cmd == "verify-manifest":
        profile = get_profile(str(args.profile))
        manifest_report = verify_boot_target_manifest(args.manifest, profile)
        checks = [
            manifest_report.api_version == "liferaft.io/v1alpha1",
            manifest_report.kind == "BootTarget",
            manifest_report.kernel_sha256_valid,
            manifest_report.initrd_sha256_valid,
            manifest_report.cmdline_ok,
        ]
        result = (
            {
                "project": PROJECT_NAME,
                "command": cmd,
                "status": "ok" if manifest_report.ok else "error",
                "profile": profile.name,
                "checks_passed": sum(int(flag) for flag in checks),
                "checks_total": len(checks),
                "details": manifest_report.to_dict(),
            },
            0 if manifest_report.ok else 1,
        )
    elif cmd == "qemu-test":
        result = _handle_qemu_test(args)
    elif cmd == "benchmarks":
        result = (
            {
                "project": PROJECT_NAME,
                "command": cmd,
                "status": "ok",
                "profile": "open-64k",
                "checks_passed": len(VERIFIED_BENCHMARKS),
                "checks_total": len(VERIFIED_BENCHMARKS),
                "details": {
                    "records": [record.to_dict() for record in VERIFIED_BENCHMARKS],
                },
            },
            0,
        )
    elif cmd == "check-upstream":
        result = _handle_check_upstream(args)

    if result is None:
        raise ValueError(f"Unsupported command: {cmd}")
    return result


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint emitting strict JSON contract envelopes."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        payload, code = _handle_command(args)
    except (FileNotFoundError, TypeError, ValueError, json.JSONDecodeError) as exc:
        _emit(
            {
                "project": PROJECT_NAME,
                "command": str(getattr(args, "command", "unknown")),
                "status": "error",
                "profile": "unknown",
                "checks_passed": 0,
                "checks_total": 1,
                "details": {"error": str(exc)},
            }
        )
        return 1
    _emit(payload)
    return code


if __name__ == "__main__":
    sys.exit(main())
