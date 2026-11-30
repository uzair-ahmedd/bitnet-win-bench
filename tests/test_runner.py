"""Unit tests for bitnet_winbench.runner."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from bitnet_winbench.hardware_check import HardwareInfo
from bitnet_winbench.runner import parse_llama_metrics, run_benchmark


def test_parse_llama_metrics_standard_output() -> None:
    """Verify TTFT and tokens/sec are parsed from llama.cpp timing lines."""
    sample_stderr = (
        "llama_perf_context_print: prompt eval time =   145.60 ms /    12 tokens\n"
        "llama_perf_context_print:        eval time =  1500.00 ms /    63 runs   "
        "(   23.81 ms per token,    42.00 tokens per second)\n"
    )
    tps, ttft = parse_llama_metrics(sample_stderr, elapsed_sec=2.0, n_predict=64)
    assert tps == 42.0
    assert ttft == 145.6


def test_parse_llama_metrics_fallback() -> None:
    """Verify wall-clock fallback when timing lines are absent."""
    tps, ttft = parse_llama_metrics("no timing lines", elapsed_sec=2.0, n_predict=50)
    assert tps == 25.0
    assert ttft == 2000.0


def test_run_benchmark_with_mocked_process(tmp_path: Path) -> None:
    """Verify run_benchmark tracks peak RAM with psutil and returns BenchmarkResult."""
    model = tmp_path / "ggml-model-i2_s.gguf"
    model.write_bytes(b"GGUF")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "llama-cli.exe").write_bytes(b"MZ")

    hw = HardwareInfo("AMD Ryzen 7 7840U", 16, 32.0, True, False)

    mock_proc = MagicMock()
    mock_proc.pid = 12345
    mock_proc.returncode = 0
    mock_proc.poll.side_effect = [None, 0]
    mock_proc.communicate.return_value = (
        "Generated text",
        "prompt eval time = 100.5 ms / 8 tokens\n"
        "eval time = 1000.0 ms / 32 runs ( 31.25 ms per token, 32.00 tokens per second)\n",
    )

    mock_ps_proc = MagicMock()
    mock_ps_proc.memory_info.return_value.rss = 512 * 1024 * 1024  # 512 MB

    with (
        patch("bitnet_winbench.runner.subprocess.Popen", return_value=mock_proc),
        patch("bitnet_winbench.runner.psutil.Process", return_value=mock_ps_proc),
        patch("bitnet_winbench.runner.time.sleep"),
    ):
        result = run_benchmark(model_path=model, bin_dir=bin_dir, hardware=hw)

    assert result.model_name == "ggml-model-i2_s.gguf"
    assert result.cpu_model == "AMD Ryzen 7 7840U"
    assert result.tokens_per_sec == 32.0
    assert result.time_to_first_token_ms == 100.5
    assert result.peak_ram_mb == 512.0
    assert result.threads == 8


def test_run_benchmark_missing_model_raises(tmp_path: Path) -> None:
    """Verify FileNotFoundError is raised if the model file does not exist."""
    with pytest.raises(FileNotFoundError):
        run_benchmark(model_path=tmp_path / "missing.gguf", bin_dir=tmp_path)
