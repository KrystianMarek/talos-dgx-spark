"""QEMU aarch64 boot verification harness for Talos DGX Spark kernels and initrds."""

from __future__ import annotations

import os
import platform
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from talos_dgx_spark.profiles import PAGE_SIZE_64K, SparkProfile, validate_cmdline

QemuTopology = Literal["minimal", "spark-sim"]

# 4096 MiB ensures Linux's 50% tmpfs rootfs limit cleanly unpacks the ~493 MiB
# uncompressed open-64k initramfs and mounts all system extensions in QEMU.
DEFAULT_MEMORY_MIB = 4096
DEFAULT_SMP = 4
DEFAULT_TIMEOUT_SECONDS = 45.0
DEFAULT_NVME_SIZE_GIB = 2
PAGE_COUNT_TOLERANCE_RATIO = 0.10
POLL_INTERVAL_SECONDS = 0.5
POST_READY_SETTLE_SECONDS = 1.5
TERMINATE_WAIT_SECONDS = 3.0
SPARK_SIM_MIN_NICS = 3

KERNEL_VERSION_RE = re.compile(r"Linux version (\S+)")
KERNEL_CMDLINE_RE = re.compile(r"Kernel command line:\s*(.+)$", re.MULTILINE)
TOTAL_PAGES_RE = re.compile(r"Total pages:\s*(\d+)")
VIRTIO_NET_RENAME_RE = re.compile(r"virtio_net\s+\S+\s+(\S+):\s+renamed from")

READY_MARKERS: tuple[str, ...] = (
    "entering maintenance service",
    "this machine is reachable at:",
    "boot sequence: done",
)

FATAL_MARKERS: tuple[str, ...] = (
    "Kernel panic",
    "BUG:",
    "Oops:",
    "libcrypto.so.4",
    "cannot open shared object file",
    "rootfs image is not initramfs",
    "Waiting for extension service config",
)


@dataclass(frozen=True, slots=True)
class QemuBootConfig:
    """Parameters controlling a single qemu-system-aarch64 smoke or Spark-sim boot."""

    kernel_path: Path
    initrd_path: Path
    profile: SparkProfile
    memory_mib: int = DEFAULT_MEMORY_MIB
    smp: int = DEFAULT_SMP
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    accelerator: str | None = None
    qemu_binary: str = "qemu-system-aarch64"
    cmdline_override: str | None = None
    topology: QemuTopology = "minimal"
    nvme_image_path: Path | None = None
    talos_api_port: int | None = None


@dataclass(frozen=True, slots=True)
class QemuBootReport:
    """Structured assertions extracted from a QEMU aarch64 Talos serial boot log."""

    profile_name: str
    topology: QemuTopology
    ok: bool
    kernel_release_found: str | None
    kernel_release_matches: bool
    cmdline_ok: bool
    page_size_verified: bool
    hugetlb_verified: bool
    talos_version_verified: bool
    machined_healthy: bool
    containerd_healthy: bool
    reached_maintenance: bool
    smmuv3_verified: bool
    nvme_verified: bool
    nic_count_observed: int
    fatal_markers_found: tuple[str, ...]
    total_pages_observed: int | None
    elapsed_seconds: float
    errors: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize QEMU boot verification report to JSON-compatible primitives."""
        return {
            "profile": self.profile_name,
            "topology": self.topology,
            "ok": self.ok,
            "kernel_release_found": self.kernel_release_found,
            "kernel_release_matches": self.kernel_release_matches,
            "cmdline_ok": self.cmdline_ok,
            "page_size_verified": self.page_size_verified,
            "hugetlb_verified": self.hugetlb_verified,
            "talos_version_verified": self.talos_version_verified,
            "machined_healthy": self.machined_healthy,
            "containerd_healthy": self.containerd_healthy,
            "reached_maintenance": self.reached_maintenance,
            "smmuv3_verified": self.smmuv3_verified,
            "nvme_verified": self.nvme_verified,
            "nic_count_observed": self.nic_count_observed,
            "fatal_markers_found": list(self.fatal_markers_found),
            "total_pages_observed": self.total_pages_observed,
            "elapsed_seconds": round(self.elapsed_seconds, 2),
            "errors": list(self.errors),
        }


def select_accelerator(
    page_size_bytes: int,
    *,
    host_system: str | None = None,
    host_machine: str | None = None,
    kvm_available: bool | None = None,
) -> tuple[str, str]:
    """Select the QEMU accelerator and CPU model compatible with the guest page granule.

    Apple Silicon HVF hardware does not implement ARMv8 TGran64 (64 KiB translation
    granule), so 64K guest kernels on macOS must run under TCG (`-accel tcg -cpu max`).
    """
    system = (host_system or platform.system()).lower()
    machine = (host_machine or platform.machine()).lower()
    has_kvm = os.path.exists("/dev/kvm") if kvm_available is None else kvm_available

    if page_size_bytes == PAGE_SIZE_64K:
        if system == "linux" and machine in {"aarch64", "arm64"} and has_kvm:
            return ("kvm", "host")
        return ("tcg", "max")

    if system == "darwin" and machine in {"arm64", "aarch64"}:
        return ("hvf", "host")
    if system == "linux" and machine in {"aarch64", "arm64"} and has_kvm:
        return ("kvm", "host")
    return ("tcg", "max")


def _spark_sim_device_args(nvme_image: Path, talos_api_port: int | None) -> list[str]:
    mgmt_netdev = "user,id=mgmt0"
    if talos_api_port is not None:
        mgmt_netdev = f"user,id=mgmt0,hostfwd=tcp:127.0.0.1:{talos_api_port}-:50000"
    return [
        "-device",
        "pcie-root-port,id=rp0,slot=1,chassis=1",
        "-device",
        "pcie-root-port,id=rp1,slot=2,chassis=2",
        "-device",
        "pcie-root-port,id=rp2,slot=3,chassis=3",
        "-device",
        "pcie-root-port,id=rp3,slot=4,chassis=4",
        "-drive",
        f"file={nvme_image},if=none,id=nvme0,format=raw",
        "-device",
        "nvme,bus=rp0,drive=nvme0,serial=SPARKNVME0",
        "-netdev",
        mgmt_netdev,
        "-device",
        "virtio-net-pci,bus=rp1,netdev=mgmt0,mac=52:54:00:10:00:01",
        "-netdev",
        "hubport,id=roce0,hubid=1",
        "-device",
        "virtio-net-pci,bus=rp2,netdev=roce0,mac=52:54:00:10:00:02",
        "-netdev",
        "hubport,id=roce1,hubid=2",
        "-device",
        "virtio-net-pci,bus=rp3,netdev=roce1,mac=52:54:00:10:00:03",
        "-device",
        "virtio-rng-pci",
    ]


def build_qemu_command(config: QemuBootConfig) -> list[str]:
    """Construct a deterministic, non-interactive qemu-system-aarch64 command line."""
    if config.accelerator is not None:
        accel = config.accelerator
        cpu = "max" if accel == "tcg" else "host"
    else:
        accel, cpu = select_accelerator(config.profile.page_size_bytes)

    machine_arg = (
        "virt,gic-version=3,its=on,iommu=smmuv3,highmem=on,highmem-ecam=on,highmem-mmio=on"
        if config.topology == "spark-sim"
        else "virt,gic-version=3"
    )
    cmdline = config.cmdline_override or config.profile.default_qemu_cmdline()

    argv = [
        config.qemu_binary,
        "-M",
        machine_arg,
        "-accel",
        accel,
        "-cpu",
        cpu,
        "-smp",
        str(config.smp),
        "-m",
        str(config.memory_mib),
        "-nographic",
        "-no-reboot",
    ]
    if config.topology == "spark-sim":
        if config.nvme_image_path is None:
            raise ValueError("spark-sim topology requires nvme_image_path")
        argv.extend(_spark_sim_device_args(config.nvme_image_path, config.talos_api_port))

    argv.extend(
        [
            "-kernel",
            str(config.kernel_path),
            "-initrd",
            str(config.initrd_path),
            "-append",
            cmdline,
        ]
    )
    return argv


def _evaluate_spark_sim_hardware(serial_log: str) -> tuple[bool, bool, int, list[str]]:
    errors: list[str] = []
    smmuv3_ok = (
        "arm-smmu-v3" in serial_log and "iommu: Default domain type: Translated" in serial_log
    )
    if not smmuv3_ok:
        errors.append("ARM SMMUv3 with Translated default IOMMU domain not confirmed")

    nvme_ok = "nvme nvme0:" in serial_log
    if not nvme_ok:
        errors.append("virtual NVMe controller nvme0 did not enumerate")

    nic_names = set(VIRTIO_NET_RENAME_RE.findall(serial_log))
    nic_count = len(nic_names)
    if nic_count < SPARK_SIM_MIN_NICS:
        errors.append(
            f"expected >= {SPARK_SIM_MIN_NICS} virtio_net NICs in spark-sim, observed {nic_count}"
        )

    return (smmuv3_ok, nvme_ok, nic_count, errors)


def evaluate_serial_log(
    serial_log: str,
    profile: SparkProfile,
    memory_mib: int = DEFAULT_MEMORY_MIB,
    elapsed_seconds: float = 0.0,
    *,
    topology: QemuTopology = "minimal",
) -> QemuBootReport:
    """Evaluate kernel, hardware topology, and Talos invariants from captured serial output."""
    errors: list[str] = []

    version_match = KERNEL_VERSION_RE.search(serial_log)
    kernel_release_found = version_match.group(1) if version_match else None
    kernel_release_matches = kernel_release_found == profile.kernel_release
    if not kernel_release_matches:
        errors.append(
            f"expected kernel release {profile.kernel_release!r}, got {kernel_release_found!r}"
        )

    cmdline_match = KERNEL_CMDLINE_RE.search(serial_log)
    cmdline_str = cmdline_match.group(1).strip() if cmdline_match else ""
    cmdline_report = validate_cmdline(cmdline_str, profile)
    if not cmdline_report.ok:
        errors.append(
            f"kernel cmdline failed validation (missing={cmdline_report.missing_required}, "
            f"forbidden={cmdline_report.present_forbidden})"
        )

    pages_match = TOTAL_PAGES_RE.search(serial_log)
    total_pages_observed = int(pages_match.group(1)) if pages_match else None
    expected_pages = (memory_mib * 1024 * 1024) // profile.page_size_bytes
    page_size_verified = False
    if total_pages_observed is not None and expected_pages > 0:
        diff_ratio = abs(total_pages_observed - expected_pages) / expected_pages
        page_size_verified = diff_ratio <= PAGE_COUNT_TOLERANCE_RATIO
    if not page_size_verified:
        errors.append(
            f"page count mismatch for {profile.page_size_bytes}B pages "
            f"(observed={total_pages_observed}, expected~={expected_pages})"
        )

    hugetlb_verified = profile.expected_hugetlb_marker in serial_log
    if not hugetlb_verified:
        errors.append(f"missing HugeTLB marker: {profile.expected_hugetlb_marker!r}")

    talos_banner = f"booting Talos {profile.talos_version}"
    talos_version_verified = talos_banner in serial_log
    if not talos_version_verified:
        errors.append(f"missing Talos initramfs banner: {talos_banner!r}")

    machined_healthy = "service[machined](Running): Health check successful" in serial_log
    if not machined_healthy:
        errors.append("Talos machined service did not report healthy")

    containerd_healthy = "service[containerd](Running): Health check successful" in serial_log
    if not containerd_healthy:
        errors.append("Talos containerd service did not report healthy")

    reached_maintenance = any(marker in serial_log for marker in READY_MARKERS)
    if not reached_maintenance:
        errors.append("Talos did not reach maintenance service within timeout")

    fatal_found = tuple(marker for marker in FATAL_MARKERS if marker in serial_log)
    if fatal_found:
        errors.append(f"fatal boot errors observed: {', '.join(fatal_found)}")

    if topology == "spark-sim":
        smmuv3_ok, nvme_ok, nic_count, hw_errors = _evaluate_spark_sim_hardware(serial_log)
        errors.extend(hw_errors)
    else:
        smmuv3_ok = True
        nvme_ok = True
        nic_count = len(set(VIRTIO_NET_RENAME_RE.findall(serial_log)))

    return QemuBootReport(
        profile_name=profile.name,
        topology=topology,
        ok=not errors,
        kernel_release_found=kernel_release_found,
        kernel_release_matches=kernel_release_matches,
        cmdline_ok=cmdline_report.ok,
        page_size_verified=page_size_verified,
        hugetlb_verified=hugetlb_verified,
        talos_version_verified=talos_version_verified,
        machined_healthy=machined_healthy,
        containerd_healthy=containerd_healthy,
        reached_maintenance=reached_maintenance,
        smmuv3_verified=smmuv3_ok,
        nvme_verified=nvme_ok,
        nic_count_observed=nic_count,
        fatal_markers_found=fatal_found,
        total_pages_observed=total_pages_observed,
        elapsed_seconds=elapsed_seconds,
        errors=tuple(errors),
    )


def _ensure_sparse_nvme(path: Path, size_gib: int = DEFAULT_NVME_SIZE_GIB) -> None:
    if not path.exists():
        with path.open("wb") as handle:
            handle.truncate(size_gib * 1024 * 1024 * 1024)


def run_qemu_boot_test(
    config: QemuBootConfig,
    *,
    save_log_path: Path | None = None,
) -> QemuBootReport:
    """Boot a real Talos kernel + initrd in qemu-system-aarch64 and assert invariants."""
    if not config.kernel_path.is_file():
        raise FileNotFoundError(f"Kernel not found: {config.kernel_path}")
    if not config.initrd_path.is_file():
        raise FileNotFoundError(f"Initrd not found: {config.initrd_path}")

    start = time.monotonic()

    with tempfile.TemporaryDirectory(prefix="talos-spark-qemu-") as tmp_dir:
        tmp_root = Path(tmp_dir)
        effective_config = config
        if config.topology == "spark-sim" and config.nvme_image_path is None:
            nvme_path = tmp_root / "spark-nvme0.raw"
            _ensure_sparse_nvme(nvme_path)
            effective_config = QemuBootConfig(
                kernel_path=config.kernel_path,
                initrd_path=config.initrd_path,
                profile=config.profile,
                memory_mib=config.memory_mib,
                smp=config.smp,
                timeout_seconds=config.timeout_seconds,
                accelerator=config.accelerator,
                qemu_binary=config.qemu_binary,
                cmdline_override=config.cmdline_override,
                topology=config.topology,
                nvme_image_path=nvme_path,
                talos_api_port=config.talos_api_port,
            )

        cmd = build_qemu_command(effective_config)
        log_file = save_log_path if save_log_path is not None else tmp_root / "serial.log"
        log_file.parent.mkdir(parents=True, exist_ok=True)

        with log_file.open("wb") as sink:
            proc = subprocess.Popen(
                cmd,
                stdout=sink,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
            )
            try:
                while time.monotonic() - start < effective_config.timeout_seconds:
                    if proc.poll() is not None:
                        break
                    text = log_file.read_text(encoding="utf-8", errors="replace")
                    if any(marker in text for marker in READY_MARKERS):
                        time.sleep(POST_READY_SETTLE_SECONDS)
                        break
                    time.sleep(POLL_INTERVAL_SECONDS)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=TERMINATE_WAIT_SECONDS)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=TERMINATE_WAIT_SECONDS)

        serial_log = log_file.read_text(encoding="utf-8", errors="replace")

    elapsed = time.monotonic() - start
    return evaluate_serial_log(
        serial_log,
        effective_config.profile,
        memory_mib=effective_config.memory_mib,
        elapsed_seconds=elapsed,
        topology=effective_config.topology,
    )
