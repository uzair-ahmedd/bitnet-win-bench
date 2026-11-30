"""Execute BitNet CPU benchmarks and measure throughput, TTFT, and peak RAM."""

from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path

import psutil

from bitnet_winbench.bench_schema import BenchmarkResult
from bitnet_winbench.binary_manager import find_binary
from bitnet_winbench.hardware_check import HardwareInfo, detect_hardware

_PROMPT_EVAL_RE = re.compile(r"prompt eval time\s*=\s*([0-9.]+)\s*ms")
_EVAL_TPS_RE = re.compile(r"(?<!prompt )eval time\s*=.*?([0-9.]+)\s*tokens per second")


def parse_llama_metrics(output: str, elapsed_sec: float, n_predict: int) -> tuple[float, float]:
    """Extract (tokens_per_sec, time_to_first_token_ms) from llama.cpp output."""
    ttft_match = _PROMPT_EVAL_RE.search(output)
    tps_match = _EVAL_TPS_RE.search(output)

    ttft_ms = float(ttft_match.group(1)) if ttft_match else round(elapsed_sec * 1000.0, 2)
    if tps_match:
        tps = float(tps_match.group(1))
    else:
        tps = round(n_predict / elapsed_sec, 2) if elapsed_sec > 0 else 0.0
    return tps, ttft_ms


def _monitor_peak_rss_mb(proc: subprocess.Popen[str], poll_sec: float = 0.05) -> float:
    """Poll a running subprocess with psutil and return peak RSS memory in MB."""
    peak_bytes = 0
    try:
        ps_proc = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                peak_bytes = max(peak_bytes, ps_proc.memory_info().rss)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                break
            time.sleep(poll_sec)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
    return round(peak_bytes / (1024 * 1024), 2)


def run_benchmark(
    model_path: Path | str,
    bin_dir: Path | str = "bin",
    prompt: str = "Explain 1-bit LLMs in one sentence.",
    n_predict: int = 64,
    threads: int | None = None,
    hardware: HardwareInfo | None = None,
) -> BenchmarkResult:
    """Run llama-cli.exe on a GGUF model and return a validated BenchmarkResult."""
    model = Path(model_path)
    if not model.is_file():
        raise FileNotFoundError(f"Model file not found: '{model}'.")

    exe = find_binary("llama-cli.exe", bin_dir=bin_dir)
    hw = hardware or detect_hardware()
    num_threads = threads if threads is not None else max(1, hw.logical_cores // 2)

    cmd = [
        str(exe),
        "-m", str(model),
        "-p", prompt,
        "-n", str(n_predict),
        "-t", str(num_threads),
    ]
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    peak_ram_mb = _monitor_peak_rss_mb(proc)
    stdout, stderr = proc.communicate()
    elapsed_sec = time.perf_counter() - start

    if proc.returncode != 0:
        raise RuntimeError(f"llama-cli.exe failed (exit {proc.returncode}): {stderr.strip()}")

    tps, ttft_ms = parse_llama_metrics(f"{stdout}\n{stderr}", elapsed_sec, n_predict)
    return BenchmarkResult(
        model_name=model.name,
        cpu_model=hw.cpu_name,
        tokens_per_sec=tps,
        time_to_first_token_ms=ttft_ms,
        peak_ram_mb=peak_ram_mb,
        threads=num_threads,
        kernel="I2_S",
    )
