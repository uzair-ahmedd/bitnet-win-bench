"""Execute BitNet CPU benchmarks and measure throughput, TTFT, and peak RAM."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

import psutil

from bitnet_winbench.bench_schema import BenchmarkResult
from bitnet_winbench.binary_manager import find_binary
from bitnet_winbench.hardware_check import HardwareInfo, detect_hardware

_PROMPT_EVAL_RE = re.compile(r"prompt eval time\s*=\s*([0-9.]+)\s*ms")
_EVAL_TPS_RE = re.compile(r"(?<!prompt )eval time\s*=.*?([0-9.]+)\s*tokens per second")


def parse_llama_bench_json(raw_json: str) -> tuple[float, float, float | None, float]:
    """Parse llama-bench -o json output into (tg_tps, ttft_ms, pp_tps, tg_std)."""
    entries = json.loads(raw_json)
    if not isinstance(entries, list) or not entries:
        raise ValueError("Expected non-empty JSON array from llama-bench.")

    pp_entry = next((e for e in entries if e.get("n_prompt", 0) > 0 and e.get("n_gen", 0) == 0), None)
    tg_entry = next((e for e in entries if e.get("n_gen", 0) > 0 and e.get("n_prompt", 0) == 0), None)
    if tg_entry is None:
        raise ValueError("Missing token-generation (tg) entry in llama-bench JSON.")

    tg_tps = round(float(tg_entry["avg_ts"]), 2)
    tg_std = round(float(tg_entry.get("stddev_ts", 0.0)), 2)
    pp_tps = round(float(pp_entry["avg_ts"]), 2) if pp_entry and "avg_ts" in pp_entry else None
    ttft_ms = round(float(pp_entry["avg_ns"]) / 1_000_000.0, 2) if pp_entry and "avg_ns" in pp_entry else 0.0
    return tg_tps, ttft_ms, pp_tps, tg_std


def parse_llama_metrics(output: str, elapsed_sec: float, n_predict: int) -> tuple[float, float]:
    """Extract (tokens_per_sec, time_to_first_token_ms) from llama-cli output."""
    ttft_match = _PROMPT_EVAL_RE.search(output)
    tps_match = _EVAL_TPS_RE.search(output)
    ttft_ms = float(ttft_match.group(1)) if ttft_match else round(elapsed_sec * 1000.0, 2)
    tps = float(tps_match.group(1)) if tps_match else (round(n_predict / elapsed_sec, 2) if elapsed_sec > 0 else 0.0)
    return tps, ttft_ms


def _run_monitored(cmd: list[str], timeout_sec: float = 120.0) -> tuple[str, str, float, float]:
    """Run a command with tempfile I/O (no pipe deadlock), timeout, and psutil RAM polling."""
    with (
        tempfile.TemporaryFile(mode="w+b") as out_f,
        tempfile.TemporaryFile(mode="w+b") as err_f,
    ):
        start = time.perf_counter()
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=out_f, stderr=err_f)
        peak_bytes = 0
        try:
            ps_proc = psutil.Process(proc.pid)
            while proc.poll() is None:
                if time.perf_counter() - start > timeout_sec:
                    proc.kill()
                    proc.wait()
                    raise TimeoutError(f"Command timed out after {timeout_sec}s: {cmd[0]}")
                try:
                    peak_bytes = max(peak_bytes, ps_proc.memory_info().rss)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    break
                time.sleep(0.05)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            proc.wait()

        elapsed_sec = time.perf_counter() - start
        out_f.seek(0)
        err_f.seek(0)
        stdout = out_f.read().decode("utf-8", errors="replace")
        stderr = err_f.read().decode("utf-8", errors="replace")
        if proc.returncode != 0:
            raise RuntimeError(f"{Path(cmd[0]).name} failed (exit {proc.returncode}): {stderr.strip()}")
        return stdout, stderr, round(peak_bytes / (1024 * 1024), 2), elapsed_sec


def run_benchmark(
    model_path: Path | str,
    bin_dir: Path | str = "bin",
    n_prompt: int = 64,
    n_predict: int = 32,
    threads: int | None = None,
    repetitions: int = 3,
    timeout_sec: float = 120.0,
    hardware: HardwareInfo | None = None,
) -> BenchmarkResult:
    """Run llama-bench.exe -o json and return a validated BenchmarkResult."""
    if repetitions < 1:
        raise ValueError("repetitions must be at least 1.")
    model = Path(model_path)
    if not model.is_file():
        raise FileNotFoundError(f"Model file not found: '{model}'.")

    exe = find_binary("llama-bench.exe", bin_dir=bin_dir)
    hw = hardware or detect_hardware()
    num_threads = threads if threads is not None else max(1, hw.physical_cores)
    cmd = [
        str(exe), "-m", str(model), "-t", str(num_threads),
        "-p", str(n_prompt), "-n", str(n_predict), "-r", str(repetitions), "-o", "json",
    ]

    stdout, _, peak_ram_mb, _ = _run_monitored(cmd, timeout_sec=timeout_sec)
    tps, ttft_ms, pp_tps, tg_std = parse_llama_bench_json(stdout)
    return BenchmarkResult(
        model_name=model.name, cpu_model=hw.cpu_name, tokens_per_sec=tps,
        time_to_first_token_ms=ttft_ms, peak_ram_mb=peak_ram_mb,
        prompt_tokens_per_sec=pp_tps, tokens_per_sec_std=tg_std,
        repetitions=repetitions, threads=num_threads, kernel="I2_S",
    )


def run_cli_inference(
    model_path: Path | str,
    bin_dir: Path | str = "bin",
    prompt: str = "Explain 1-bit LLMs in one sentence.",
    n_predict: int = 64,
    threads: int | None = None,
    timeout_sec: float = 120.0,
    hardware: HardwareInfo | None = None,
) -> BenchmarkResult:
    """Run llama-cli.exe with -st (single-turn) and return a validated BenchmarkResult."""
    model = Path(model_path)
    if not model.is_file():
        raise FileNotFoundError(f"Model file not found: '{model}'.")

    exe = find_binary("llama-cli.exe", bin_dir=bin_dir)
    hw = hardware or detect_hardware()
    num_threads = threads if threads is not None else max(1, hw.physical_cores)
    cmd = [str(exe), "-m", str(model), "-p", prompt, "-n", str(n_predict), "-t", str(num_threads), "-st"]

    stdout, stderr, peak_ram_mb, elapsed_sec = _run_monitored(cmd, timeout_sec=timeout_sec)
    tps, ttft_ms = parse_llama_metrics(f"{stdout}\n{stderr}", elapsed_sec, n_predict)
    return BenchmarkResult(
        model_name=model.name, cpu_model=hw.cpu_name, tokens_per_sec=tps,
        time_to_first_token_ms=ttft_ms, peak_ram_mb=peak_ram_mb,
        threads=num_threads, kernel="I2_S",
    )
