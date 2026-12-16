"""Unit, regression, property, and fuzz tests for DGX Spark Talos profiles."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest
from hypothesis import given
from hypothesis import strategies as st

from talos_dgx_spark.profiles import (
    OFFICIAL_4K_PROFILE,
    OPEN_64K_PROFILE,
    PAGE_SIZE_4K,
    PAGE_SIZE_64K,
    VERIFIED_BENCHMARKS,
    get_profile,
    validate_cmdline,
)


@pytest.mark.unit
def test_profiles_expose_expected_page_sizes_and_drivers() -> None:
    assert OPEN_64K_PROFILE.page_size_bytes == PAGE_SIZE_64K
    assert OPEN_64K_PROFILE.nvidia_driver_flavor == "open"
    assert OPEN_64K_PROFILE.nvidia_driver_version == "580.178.04"
    assert OFFICIAL_4K_PROFILE.page_size_bytes == PAGE_SIZE_4K
    assert OFFICIAL_4K_PROFILE.nvidia_driver_flavor == "nonfree"
    assert get_profile("OPEN-64K") == OPEN_64K_PROFILE
    assert get_profile("official-4k") == OFFICIAL_4K_PROFILE


@pytest.mark.unit
def test_unknown_profile_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Unknown profile"):
        get_profile("nonexistent-profile")


@pytest.mark.unit
def test_profile_is_immutable() -> None:
    field_name = "page_size_bytes"
    with pytest.raises(FrozenInstanceError):
        setattr(OPEN_64K_PROFILE, field_name, PAGE_SIZE_4K)


@pytest.mark.unit
def test_validate_cmdline_accepts_default_open_64k_cmdline() -> None:
    report = validate_cmdline(OPEN_64K_PROFILE.default_qemu_cmdline(), OPEN_64K_PROFILE)
    assert report.ok is True
    assert report.missing_required == ()
    assert report.present_forbidden == ()


@pytest.mark.unit
def test_validate_cmdline_rejects_missing_thp_never_on_64k() -> None:
    cmdline = "console=ttyAMA0 arm64.nobti pci=pcie_bus_safe initcall_blacklist=tegra234_cbb_init"
    report = validate_cmdline(cmdline, OPEN_64K_PROFILE)
    assert report.ok is False
    assert "transparent_hugepage=never" in report.missing_required


@pytest.mark.regression
def test_validate_cmdline_forbids_iommu_passthrough_on_gb10() -> None:
    bad_cmdline = f"{OPEN_64K_PROFILE.default_qemu_cmdline()} iommu.passthrough=1"
    report = validate_cmdline(bad_cmdline, OPEN_64K_PROFILE)
    assert report.ok is False
    assert "iommu.passthrough=1" in report.present_forbidden


@pytest.mark.regression
def test_open_64k_profile_excludes_iscsi_tools_and_requires_realtek() -> None:
    assert "iscsi-tools" in OPEN_64K_PROFILE.forbidden_extensions
    assert "realtek-firmware" in OPEN_64K_PROFILE.required_extensions


@pytest.mark.regression
def test_verified_benchmarks_show_64k_beats_4k_on_throughput_and_memory() -> None:
    by_label = {item.label: item for item in VERIFIED_BENCHMARKS}
    baseline = by_label["talos-v1.14.7-4k-baseline"]
    stage1 = by_label["talos-v1.14.8-4k-cppc-fix"]
    stage2 = by_label["talos-v1.14.8-open-64k"]

    assert stage1.x925_amu_ghz > baseline.x925_amu_ghz * 2.5
    assert stage2.decode_tok_s > stage1.decode_tok_s > baseline.decode_tok_s
    assert stage2.mem_total_gib > stage1.mem_total_gib + 2.0
    assert stage2.mem_available_rank0_gib > stage1.mem_available_rank0_gib + 1.5


@pytest.mark.property
@given(
    extra_tokens=st.lists(
        st.from_regex(r"[a-z0-9_.-]+=[a-z0-9_.-]+", fullmatch=True),
        max_size=8,
    )
)
def test_property_extra_benign_tokens_preserve_valid_cmdline(extra_tokens: list[str]) -> None:
    filtered = [
        tok for tok in extra_tokens if tok not in set(OPEN_64K_PROFILE.forbidden_cmdline_args)
    ]
    cmdline = " ".join([OPEN_64K_PROFILE.default_qemu_cmdline(), *filtered])
    report = validate_cmdline(cmdline, OPEN_64K_PROFILE)
    assert report.ok is True


@pytest.mark.fuzz
@given(raw_input=st.text(max_size=256))
def test_fuzz_validate_cmdline_never_crashes(raw_input: str) -> None:
    report = validate_cmdline(raw_input, OPEN_64K_PROFILE)
    assert isinstance(report.ok, bool)
    if report.ok:
        assert not report.missing_required
        assert not report.present_forbidden
