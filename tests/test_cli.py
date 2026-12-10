"""Unit tests for bitnet_winbench.cli."""

import json
from pathlib import Path
from unittest.mock import patch

from bitnet_winbench.bench_schema import BenchmarkResult
from bitnet_winbench.cli import main
from bitnet_winbench.hardware_check import HardwareInfo


def test_cli_check_hw(capsys) -> None:
    """Verify check-hw prints detected hardware as JSON."""
    hw = HardwareInfo("Test CPU", 8, 16.0, True, False)
    with patch("bitnet_winbench.cli.detect_hardware", return_value=hw):
        code = main(["check-hw"])

    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["cpu_name"] == "Test CPU"
    assert payload["avx2_supported"] is True


def test_cli_fetch_model(capsys, tmp_path: Path) -> None:
    """Verify fetch-model invokes fetch_model and prints the path."""
    fake_path = tmp_path / "ggml-model-i2_s.gguf"
    with patch("bitnet_winbench.cli.fetch_model", return_value=fake_path) as mock_fetch:
        code = main(["fetch-model", "--cache-dir", str(tmp_path)])

    assert code == 0
    mock_fetch.assert_called_once()
    assert str(fake_path) in capsys.readouterr().out


def test_cli_bench_writes_json_and_csv(capsys, tmp_path: Path) -> None:
    """Verify bench subcommand writes JSON/CSV outputs."""
    sample = BenchmarkResult(
        model_name="ggml-model-i2_s.gguf",
        cpu_model="Test CPU",
        tokens_per_sec=35.0,
        time_to_first_token_ms=95.0,
        peak_ram_mb=400.0,
        threads=4,
    )
    out_json = tmp_path / "res.json"
    out_csv = tmp_path / "res.csv"

    hw = HardwareInfo("Test CPU", 8, 16.0, True, False, physical_cores=4)
    with (
        patch("bitnet_winbench.cli.detect_hardware", return_value=hw),
        patch("bitnet_winbench.cli.run_benchmark", return_value=sample),
    ):
        code = main([
            "bench",
            "--model", "dummy.gguf",
            "--out-json", str(out_json),
            "--out-csv", str(out_csv),
        ])

    assert code == 0
    assert out_json.is_file()
    assert out_csv.is_file()
    assert "35.0" in capsys.readouterr().out

def test_cli_bench_default_model_path(capsys) -> None:
    """Verify bench subcommand defaults --model to models/ggml-model-i2_s.gguf."""
    sample = BenchmarkResult(
        model_name="ggml-model-i2_s.gguf",
        cpu_model="Test CPU",
        tokens_per_sec=30.0,
        time_to_first_token_ms=100.0,
        peak_ram_mb=400.0,
        threads=4,
    )
    hw = HardwareInfo("Test CPU", 8, 16.0, True, False, physical_cores=4)
    with (
        patch("bitnet_winbench.cli.detect_hardware", return_value=hw),
        patch("bitnet_winbench.cli.run_benchmark", return_value=sample) as mock_run,
    ):
        code = main(["bench"])

    assert code == 0
    assert mock_run.call_args.kwargs["model_path"] == "models/ggml-model-i2_s.gguf"
    assert "30.0" in capsys.readouterr().out

def test_cli_bench_uses_physical_cores_by_default(capsys) -> None:
    """Verify bench defaults --threads to hardware physical_cores."""
    hw = HardwareInfo("Test CPU", 12, 16.0, True, False, physical_cores=8)
    sample = BenchmarkResult(
        model_name="ggml-model-i2_s.gguf",
        cpu_model="Test CPU",
        tokens_per_sec=31.22,
        time_to_first_token_ms=608.0,
        peak_ram_mb=1225.0,
        threads=8,
    )
    with (
        patch("bitnet_winbench.cli.detect_hardware", return_value=hw),
        patch("bitnet_winbench.cli.run_benchmark", return_value=sample) as mock_run,
    ):
        code = main(["bench"])

    assert code == 0
    assert mock_run.call_args.kwargs["threads"] == 8
    assert mock_run.call_args.kwargs["repetitions"] == 3
    assert "31.22" in capsys.readouterr().out
