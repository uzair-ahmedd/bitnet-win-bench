"""Unit tests for bitnet_winbench.runner."""

import json
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from bitnet_winbench.hardware_check import HardwareInfo
from bitnet_winbench.runner import (
    parse_llama_bench_json,
    parse_llama_metrics,
    run_benchmark,
    run_cli_inference,
)


def test_parse_llama_bench_json() -> None:
    """Verify llama-bench -o json array extracts tg_tps, ttft_ms, pp_tps, and tg_std."""
    payload = json.dumps([
        {"n_prompt": 64, "n_gen": 0, "avg_ns": 599_000_000, "avg_ts": 106.84},
        {"n_prompt": 0, "n_gen": 32, "avg_ns": 1_140_000_000, "avg_ts": 28.06, "stddev_ts": 1.25},
    ])
    tg_tps, ttft_ms, pp_tps, tg_std = parse_llama_bench_json(payload)
    assert tg_tps == 28.06
    assert ttft_ms == 599.0
    assert pp_tps == 106.84
    assert tg_std == 1.25


def test_parse_llama_bench_json_invalid() -> None:
    """Verify invalid or incomplete llama-bench JSON raises ValueError."""
    with pytest.raises(ValueError):
        parse_llama_bench_json("[]")
    with pytest.raises(ValueError):
        parse_llama_bench_json(json.dumps([{"n_prompt": 64, "n_gen": 0, "avg_ts": 100.0}]))


def test_parse_llama_metrics_standard_and_fallback() -> None:
    """Verify TTFT and tokens/sec parsing and wall-clock fallback."""
    sample_stderr = (
        "llama_perf_context_print: prompt eval time =   145.60 ms /    12 tokens\n"
        "llama_perf_context_print:        eval time =  1500.00 ms /    63 runs   "
        "(   23.81 ms per token,    42.00 tokens per second)\n"
    )
    assert parse_llama_metrics(sample_stderr, elapsed_sec=2.0, n_predict=64) == (42.0, 145.6)
    assert parse_llama_metrics("no timing lines", elapsed_sec=2.0, n_predict=50) == (25.0, 2000.0)


def test_run_benchmark_with_mocked_llama_bench(tmp_path: Path) -> None:
    """Verify run_benchmark invokes llama-bench.exe -o json with DEVNULL and tempfile."""
    model = tmp_path / "ggml-model-i2_s.gguf"
    model.write_bytes(b"GGUF")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "llama-bench.exe").write_bytes(b"MZ")

    hw = HardwareInfo("Intel Core i5-12450HX", 12, 16.0, True, False)
    bench_json = json.dumps([
        {"n_prompt": 64, "n_gen": 0, "avg_ns": 599_000_000, "avg_ts": 106.84},
        {"n_prompt": 0, "n_gen": 32, "avg_ns": 1_140_000_000, "avg_ts": 28.06, "stddev_ts": 0.94},
    ]).encode("utf-8")

    mock_proc = MagicMock(pid=12345, returncode=0)
    mock_proc.poll.side_effect = [None, 0]

    def fake_popen(cmd, stdin=None, stdout=None, stderr=None):
        assert stdin is subprocess.DEVNULL
        assert "-o" in cmd and "json" in cmd
        assert "-r" in cmd and "5" in cmd
        stdout.write(bench_json)
        return mock_proc

    mock_ps = MagicMock()
    mock_ps.memory_info.return_value.rss = 512 * 1024 * 1024

    with (
        patch("bitnet_winbench.runner.subprocess.Popen", side_effect=fake_popen),
        patch("bitnet_winbench.runner.psutil.Process", return_value=mock_ps),
        patch("bitnet_winbench.runner.time.sleep"),
    ):
        result = run_benchmark(model_path=model, bin_dir=bin_dir, threads=8, repetitions=5, hardware=hw)

    assert result.tokens_per_sec == 28.06
    assert result.tokens_per_sec_std == 0.94
    assert result.repetitions == 5
    assert result.prompt_tokens_per_sec == 106.84
    assert result.time_to_first_token_ms == 599.0
    assert result.peak_ram_mb == 512.0
    assert result.threads == 8


def test_run_cli_inference_passes_single_turn(tmp_path: Path) -> None:
    """Verify run_cli_inference passes -st and DEVNULL to llama-cli.exe."""
    model = tmp_path / "ggml-model-i2_s.gguf"
    model.write_bytes(b"GGUF")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "llama-cli.exe").write_bytes(b"MZ")

    hw = HardwareInfo("Intel Core i5-12450HX", 12, 16.0, True, False)
    mock_proc = MagicMock(pid=12345, returncode=0)
    mock_proc.poll.side_effect = [None, 0]

    def fake_popen(cmd, stdin=None, stdout=None, stderr=None):
        assert stdin is subprocess.DEVNULL
        assert "-st" in cmd
        stderr.write(b"prompt eval time = 100.5 ms / 8 tokens\neval time = 1000.0 ms / 32 runs ( 31.25 ms per token, 32.00 tokens per second)\n")
        return mock_proc

    mock_ps = MagicMock()
    mock_ps.memory_info.return_value.rss = 400 * 1024 * 1024

    with (
        patch("bitnet_winbench.runner.subprocess.Popen", side_effect=fake_popen),
        patch("bitnet_winbench.runner.psutil.Process", return_value=mock_ps),
        patch("bitnet_winbench.runner.time.sleep"),
    ):
        result = run_cli_inference(model_path=model, bin_dir=bin_dir, hardware=hw)

    assert result.tokens_per_sec == 32.0
    assert result.time_to_first_token_ms == 100.5
    assert result.peak_ram_mb == 400.0


def test_run_benchmark_timeout_kills_process(tmp_path: Path) -> None:
    """Verify TimeoutError is raised and process is killed on timeout."""
    model = tmp_path / "ggml-model-i2_s.gguf"
    model.write_bytes(b"GGUF")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "llama-bench.exe").write_bytes(b"MZ")

    hw = HardwareInfo("Intel Core i5-12450HX", 12, 16.0, True, False)
    mock_proc = MagicMock(pid=12345)
    mock_proc.poll.return_value = None

    with (
        patch("bitnet_winbench.runner.subprocess.Popen", return_value=mock_proc),
        patch("bitnet_winbench.runner.psutil.Process", return_value=MagicMock()),
        patch("bitnet_winbench.runner.time.perf_counter", side_effect=[0.0, 200.0]),
    ):
        with pytest.raises(TimeoutError, match="timed out"):
            run_benchmark(model_path=model, bin_dir=bin_dir, timeout_sec=10.0, hardware=hw)
    mock_proc.kill.assert_called_once()


def test_run_benchmark_missing_model_raises(tmp_path: Path) -> None:
    """Verify FileNotFoundError is raised if the model file does not exist."""
    with pytest.raises(FileNotFoundError):
        run_benchmark(model_path=tmp_path / "missing.gguf", bin_dir=tmp_path)
