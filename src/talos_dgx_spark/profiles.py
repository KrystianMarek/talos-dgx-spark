"""Canonical Talos Linux profiles, kernel cmdline rules, and GB10 benchmark baselines."""

from __future__ import annotations

from dataclasses import dataclass

PAGE_SIZE_4K = 4096
PAGE_SIZE_64K = 65536


@dataclass(frozen=True, slots=True)
class SparkProfile:
    """Immutable specification of a validated Talos Linux profile for NVIDIA DGX Spark."""

    name: str
    talos_version: str
    kernel_release: str
    page_size_bytes: int
    nvidia_driver_flavor: str
    nvidia_driver_version: str
    required_cmdline_args: tuple[str, ...]
    forbidden_cmdline_args: tuple[str, ...]
    required_extensions: tuple[str, ...]
    forbidden_extensions: tuple[str, ...]
    required_modules: tuple[str, ...]
    sysctls: tuple[tuple[str, str], ...]
    expected_hugetlb_marker: str

    def default_qemu_cmdline(self) -> str:
        """Return a deterministic serial-console metal cmdline for QEMU boot testing."""
        base_args = [
            "earlycon=pl011,0x09000000",
            "console=ttyAMA0,115200",
            "talos.platform=metal",
            "talos.config=none",
            "slab_nomerge",
            "pti=on",
            *self.required_cmdline_args,
        ]
        return " ".join(base_args)

    def to_dict(self) -> dict[str, object]:
        """Serialize profile metadata to JSON-compatible primitives."""
        return {
            "name": self.name,
            "talos_version": self.talos_version,
            "kernel_release": self.kernel_release,
            "page_size_bytes": self.page_size_bytes,
            "nvidia_driver_flavor": self.nvidia_driver_flavor,
            "nvidia_driver_version": self.nvidia_driver_version,
            "required_cmdline_args": list(self.required_cmdline_args),
            "forbidden_cmdline_args": list(self.forbidden_cmdline_args),
            "required_extensions": list(self.required_extensions),
            "forbidden_extensions": list(self.forbidden_extensions),
            "required_modules": list(self.required_modules),
            "sysctls": dict(self.sysctls),
            "expected_hugetlb_marker": self.expected_hugetlb_marker,
        }


@dataclass(frozen=True, slots=True)
class CmdlineReport:
    """Result of validating a kernel command line against a SparkProfile."""

    profile_name: str
    ok: bool
    missing_required: tuple[str, ...]
    present_forbidden: tuple[str, ...]
    tokens: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize report to JSON-compatible primitives."""
        return {
            "profile": self.profile_name,
            "ok": self.ok,
            "missing_required": list(self.missing_required),
            "present_forbidden": list(self.present_forbidden),
            "token_count": len(self.tokens),
        }


@dataclass(frozen=True, slots=True)
class BenchmarkRecord:
    """Measured apples-to-apples DGX Spark TP=2 benchmark snapshot."""

    label: str
    os_and_kernel: str
    page_size_kib: int
    nvidia_driver: str
    x925_amu_ghz: float
    python_20m_loop_s: float
    mem_total_gib: float
    mem_available_rank0_gib: float
    mem_available_rank1_gib: float
    decode_tok_s: float
    wall_time_256_tok_s: float

    def to_dict(self) -> dict[str, object]:
        """Serialize benchmark record to JSON-compatible primitives."""
        return {
            "label": self.label,
            "os_and_kernel": self.os_and_kernel,
            "page_size_kib": self.page_size_kib,
            "nvidia_driver": self.nvidia_driver,
            "x925_amu_ghz": self.x925_amu_ghz,
            "python_20m_loop_s": self.python_20m_loop_s,
            "mem_total_gib": self.mem_total_gib,
            "mem_available_rank0_gib": self.mem_available_rank0_gib,
            "mem_available_rank1_gib": self.mem_available_rank1_gib,
            "decode_tok_s": self.decode_tok_s,
            "wall_time_256_tok_s": self.wall_time_256_tok_s,
        }


_COMMON_REQUIRED_MODULES: tuple[str, ...] = (
    "nvidia",
    "nvidia_uvm",
    "nvidia_drm",
    "nvidia_modeset",
    "mlx5_core",
    "mlx5_ib",
    "ib_uverbs",
    "rdma_ucm",
)

_COMMON_SYSCTLS: tuple[tuple[str, str], ...] = (
    ("fs.inotify.max_user_instances", "1024"),
    ("fs.inotify.max_user_watches", "524288"),
    ("kernel.kexec_load_disabled", "1"),
    ("vm.compaction_proactiveness", "0"),
    ("net.ipv4.conf.all.arp_ignore", "1"),
    ("net.ipv4.conf.all.arp_announce", "2"),
    ("net.core.bpf_jit_harden", "1"),
)

_COMMON_GB10_ARGS: tuple[str, ...] = (
    "arm64.nobti",
    "pci=pcie_bus_safe",
    "initcall_blacklist=tegra234_cbb_init",
)

# iommu.passthrough=1 breaks GB10 RmInitAdapter during NVIDIA driver bring-up.
_COMMON_FORBIDDEN_ARGS: tuple[str, ...] = ("iommu.passthrough=1",)

OPEN_64K_PROFILE = SparkProfile(
    name="open-64k",
    talos_version="v1.14.8",
    kernel_release="6.18.67-talos-dgx1022.13-64k",
    page_size_bytes=PAGE_SIZE_64K,
    nvidia_driver_flavor="open",
    nvidia_driver_version="580.178.04",
    required_cmdline_args=(*_COMMON_GB10_ARGS, "transparent_hugepage=never"),
    forbidden_cmdline_args=(
        *_COMMON_FORBIDDEN_ARGS,
        "transparent_hugepage=always",
        "transparent_hugepage=madvise",
    ),
    required_extensions=(
        "nvidia-open-gpu-kernel-modules-lts",
        "nvidia-container-toolkit-lts",
        "realtek-firmware",
        "util-linux-tools",
    ),
    # siderolabs/iscsi-tools:v0.2.0 links against libcrypto.so.4 (OpenSSL 4) and
    # crash-loops against Talos v1.14.8's OpenSSL 3 rootfs.
    forbidden_extensions=("iscsi-tools",),
    required_modules=_COMMON_REQUIRED_MODULES,
    sysctls=_COMMON_SYSCTLS,
    expected_hugetlb_marker="HugeTLB: registered 512 MiB page size",
)

OFFICIAL_4K_PROFILE = SparkProfile(
    name="official-4k",
    talos_version="v1.14.8",
    kernel_release="6.18.67-talos",
    page_size_bytes=PAGE_SIZE_4K,
    nvidia_driver_flavor="nonfree",
    nvidia_driver_version="580.196.07",
    required_cmdline_args=_COMMON_GB10_ARGS,
    forbidden_cmdline_args=_COMMON_FORBIDDEN_ARGS,
    required_extensions=(
        "nonfree-kmod-nvidia-lts",
        "nvidia-container-toolkit-lts",
        "realtek-firmware",
        "util-linux-tools",
    ),
    forbidden_extensions=(),
    required_modules=_COMMON_REQUIRED_MODULES,
    sysctls=_COMMON_SYSCTLS,
    expected_hugetlb_marker="HugeTLB: registered 2.00 MiB page size",
)

PROFILES: dict[str, SparkProfile] = {
    OPEN_64K_PROFILE.name: OPEN_64K_PROFILE,
    OFFICIAL_4K_PROFILE.name: OFFICIAL_4K_PROFILE,
}

VERIFIED_BENCHMARKS: tuple[BenchmarkRecord, ...] = (
    BenchmarkRecord(
        label="talos-v1.14.7-4k-baseline",
        os_and_kernel="Talos v1.14.7 (6.18.65-talos, 4K)",
        page_size_kib=4,
        nvidia_driver="580.196.07-nonfree",
        x925_amu_ghz=1.38,
        python_20m_loop_s=2.743,
        mem_total_gib=123.17,
        mem_available_rank0_gib=10.18,
        mem_available_rank1_gib=11.81,
        decode_tok_s=43.8,
        wall_time_256_tok_s=6.07,
    ),
    BenchmarkRecord(
        label="talos-v1.14.8-4k-cppc-fix",
        os_and_kernel="Talos v1.14.8 (6.18.67-talos, 4K)",
        page_size_kib=4,
        nvidia_driver="580.196.07-nonfree",
        x925_amu_ghz=3.89,
        python_20m_loop_s=0.979,
        mem_total_gib=123.17,
        mem_available_rank0_gib=9.95,
        mem_available_rank1_gib=10.66,
        decode_tok_s=45.5,
        wall_time_256_tok_s=5.84,
    ),
    BenchmarkRecord(
        label="talos-v1.14.8-open-64k",
        os_and_kernel="Talos v1.14.8 (6.18.67-talos-dgx1022.13-64k)",
        page_size_kib=64,
        nvidia_driver="580.178.04-open-uvm-pack",
        x925_amu_ghz=3.90,
        python_20m_loop_s=0.963,
        mem_total_gib=125.24,
        mem_available_rank0_gib=11.54,
        mem_available_rank1_gib=12.60,
        decode_tok_s=50.9,
        wall_time_256_tok_s=5.24,
    ),
)


def get_profile(name: str) -> SparkProfile:
    """Look up a SparkProfile by canonical name or raise ValueError."""
    normalized = name.strip().lower()
    if normalized not in PROFILES:
        valid = ", ".join(sorted(PROFILES))
        raise ValueError(f"Unknown profile {name!r}; expected one of: {valid}")
    return PROFILES[normalized]


def validate_cmdline(cmdline: str, profile: SparkProfile) -> CmdlineReport:
    """Validate a kernel command line against required and forbidden GB10 flags."""
    tokens = tuple(token for token in cmdline.strip().split() if token)
    token_set = set(tokens)
    missing = tuple(arg for arg in profile.required_cmdline_args if arg not in token_set)
    forbidden = tuple(arg for arg in profile.forbidden_cmdline_args if arg in token_set)
    ok = not missing and not forbidden
    return CmdlineReport(
        profile_name=profile.name,
        ok=ok,
        missing_required=missing,
        present_forbidden=forbidden,
        tokens=tokens,
    )
