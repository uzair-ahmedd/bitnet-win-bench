"""Headless unit tests for bitnet_winbench.gui_controller."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from bitnet_winbench.bench_schema import BenchmarkResult
from bitnet_winbench.gui_controller import BenchController, format_hardware_summary
from bitnet_winbench.hardware_check import HardwareInfo


def _sample_hw() -> HardwareInfo:
    return HardwareInfo(
        cpu_name="Intel Core i5-12450HX",
        logical_cores=12,
        total_ram_gb=16.0,
        avx2_supported=True,
        avx512_supported=False,
        physical_cores=8,
    )


def test_format_hardware_summary_and_default_threads() -> None:
    """Verify hardware summary string and physical-core thread default."""
    hw = _sample_hw()
    ctrl = BenchController(hardware=hw)
    summary = format_hardware_summary(hw)

    assert "Intel Core i5-12450HX" in summary
    assert "8P / 12L cores" in summary
    assert "AVX2: Yes" in summary
    assert ctrl.default_threads == 8


def test_controller_setup_and_execute_benchmark(tmp_path: Path) -> None:
    """Verify setup_assets, execute_benchmark, and export_result work headlessly."""
    bin_dir = tmp_path / "bin"
    cache_dir = tmp_path / "models"
    model_file = cache_dir / "ggml-model-i2_s.gguf"
    cache_dir.mkdir()
    model_file.write_bytes(b"GGUF")

    sample_result = BenchmarkResult(
        model_name="ggml-model-i2_s.gguf",
        cpu_model="Intel Core i5-12450HX",
        tokens_per_sec=31.22,
        time_to_first_token_ms=608.05,
        peak_ram_mb=1225.49,
        prompt_tokens_per_sec=105.26,
        threads=8,
    )

    ctrl = BenchController(bin_dir=bin_dir, cache_dir=cache_dir, hardware=_sample_hw())

    with (
        patch("bitnet_winbench.gui_controller.ensure_binaries", return_value=bin_dir) as mock_bin,
        patch("bitnet_winbench.gui_controller.fetch_model", return_value=model_file) as mock_dl,
        patch("bitnet_winbench.gui_controller.run_benchmark", return_value=sample_result) as mock_run,
    ):
        ctrl.setup_assets()
        res = ctrl.execute_benchmark(repetitions=5)

    mock_bin.assert_called()
    mock_dl.assert_called_once()
    mock_run.assert_called_once()
    assert mock_run.call_args.kwargs["threads"] == 8
    assert mock_run.call_args.kwargs["repetitions"] == 5
    assert res.tokens_per_sec == 31.22

    json_out = ctrl.export_result(tmp_path / "out.json", "json")
    csv_out = ctrl.export_result(tmp_path / "out.csv", "csv")
    assert json.loads(json_out.read_text(encoding="utf-8"))[0]["tokens_per_sec"] == 31.22
    assert csv_out.is_file()


def test_controller_export_without_result_raises(tmp_path: Path) -> None:
    """Verify exporting before running a benchmark raises ValueError."""
    ctrl = BenchController(hardware=_sample_hw())
    with pytest.raises(ValueError, match="No benchmark result"):
        ctrl.export_result(tmp_path / "out.json", "json")
