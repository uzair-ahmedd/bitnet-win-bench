"""Unit tests for bitnet_winbench.hardware_check."""

import sys
from unittest.mock import patch

import pytest

from bitnet_winbench.hardware_check import (
    PF_AVX2_INSTRUCTIONS_AVAILABLE,
    PF_AVX512F_INSTRUCTIONS_AVAILABLE,
    HardwareInfo,
    detect_hardware,
)


def test_detect_hardware_with_avx2_only() -> None:
    """Verify detect_hardware aggregates mocked CPU, physical/logical cores, RAM, and AVX2."""
    def fake_feature(feature_id: int) -> bool:
        return feature_id == PF_AVX2_INSTRUCTIONS_AVAILABLE

    with (
        patch("bitnet_winbench.hardware_check._get_cpu_name", return_value="AMD Ryzen 7 7840U"),
        patch("bitnet_winbench.hardware_check.os.cpu_count", return_value=16),
        patch("bitnet_winbench.hardware_check.psutil.cpu_count", return_value=8),
        patch("bitnet_winbench.hardware_check._get_total_ram_gb", return_value=31.25),
        patch("bitnet_winbench.hardware_check._has_processor_feature", side_effect=fake_feature),
    ):
        info = detect_hardware()

    assert info == HardwareInfo(
        cpu_name="AMD Ryzen 7 7840U",
        logical_cores=16,
        total_ram_gb=31.25,
        avx2_supported=True,
        avx512_supported=False,
        physical_cores=8,
    )


def test_detect_hardware_with_avx512_and_fallback_cores() -> None:
    """Verify AVX-512 detection and core count fallback when cpu_count returns None."""
    def fake_feature(feature_id: int) -> bool:
        return feature_id in (
            PF_AVX2_INSTRUCTIONS_AVAILABLE,
            PF_AVX512F_INSTRUCTIONS_AVAILABLE,
        )

    with (
        patch("bitnet_winbench.hardware_check._get_cpu_name", return_value="Intel Core i9-11900K"),
        patch("bitnet_winbench.hardware_check.os.cpu_count", return_value=None),
        patch("bitnet_winbench.hardware_check.psutil.cpu_count", return_value=None),
        patch("bitnet_winbench.hardware_check._get_total_ram_gb", return_value=64.0),
        patch("bitnet_winbench.hardware_check._has_processor_feature", side_effect=fake_feature),
    ):
        info = detect_hardware()

    assert info.logical_cores == 1
    assert info.physical_cores == 1
    assert info.avx2_supported is True
    assert info.avx512_supported is True


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only live hardware smoke test")
def test_detect_hardware_live_smoke() -> None:
    """Smoke test real Windows hardware detection on the local host."""
    info = detect_hardware()
    assert isinstance(info.cpu_name, str) and len(info.cpu_name) > 0
    assert info.logical_cores >= info.physical_cores >= 1
    assert info.total_ram_gb > 0
    assert isinstance(info.avx2_supported, bool)
    assert isinstance(info.avx512_supported, bool)
