"""BitNet-WinBench: Windows packager and benchmarking toolkit for BitNet b1.58."""

from bitnet_winbench.bench_schema import BenchmarkResult, write_csv, write_json
from bitnet_winbench.binary_manager import find_binary, list_available_binaries, verify_binary
from bitnet_winbench.hardware_check import HardwareInfo, detect_hardware
from bitnet_winbench.model_fetcher import DEFAULT_FILENAME, DEFAULT_REPO_ID, fetch_model
from bitnet_winbench.runner import run_benchmark, run_cli_inference

__all__ = [
    "BenchmarkResult",
    "DEFAULT_FILENAME",
    "DEFAULT_REPO_ID",
    "HardwareInfo",
    "detect_hardware",
    "fetch_model",
    "find_binary",
    "list_available_binaries",
    "run_benchmark",
    "run_cli_inference",
    "verify_binary",
    "write_csv",
    "write_json",
]

__version__ = "0.1.0"
