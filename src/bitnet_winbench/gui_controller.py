"""Headless-testable controller logic for the BitNet-WinBench desktop GUI."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from bitnet_winbench.bench_schema import BenchmarkResult, write_csv, write_json
from bitnet_winbench.binary_manager import ensure_binaries
from bitnet_winbench.hardware_check import HardwareInfo, detect_hardware
from bitnet_winbench.model_fetcher import DEFAULT_REPO_ID, fetch_model, parse_hf_source
from bitnet_winbench.runner import run_benchmark


def format_hardware_summary(hw: HardwareInfo) -> str:
    """Format a concise one-line hardware summary for display in the GUI."""
    avx2 = "AVX2: Yes" if hw.avx2_supported else "AVX2: No"
    avx512 = "AVX-512: Yes" if hw.avx512_supported else "AVX-512: No"
    return (
        f"{hw.cpu_name} | {hw.physical_cores}P / {hw.logical_cores}L cores | "
        f"{hw.total_ram_gb:.1f} GB RAM | {avx2} | {avx512}"
    )


@dataclass
class BenchController:
    """Coordinates binary setup, model fetching, benchmarking, and result export."""

    bin_dir: Path = field(default_factory=lambda: Path("bin"))
    cache_dir: Path = field(default_factory=lambda: Path("models"))
    hardware: HardwareInfo = field(default_factory=detect_hardware)
    model_path: Path | None = None
    last_result: BenchmarkResult | None = None

    @property
    def default_threads(self) -> int:
        """Return recommended thread count based on physical cores."""
        return max(1, self.hardware.physical_cores)

    def setup_assets(self, source: str = DEFAULT_REPO_ID) -> tuple[Path, Path]:
        """Ensure Windows binaries and the requested GGUF model are present locally."""
        resolved_bin = ensure_binaries(bin_dir=self.bin_dir)
        resolved_model = fetch_model(source=source, cache_dir=self.cache_dir)
        self.model_path = resolved_model
        return resolved_bin, resolved_model

    def execute_benchmark(
        self,
        threads: int | None = None,
        source: str = DEFAULT_REPO_ID,
        n_prompt: int = 64,
        n_predict: int = 32,
        repetitions: int = 3,
    ) -> BenchmarkResult:
        """Run a benchmark against the configured model, auto-fetching if needed."""
        ensure_binaries(bin_dir=self.bin_dir)
        _, target_file = parse_hf_source(source)
        candidate = self.model_path or (self.cache_dir / target_file)
        if not candidate.is_file():
            candidate = fetch_model(source=source, cache_dir=self.cache_dir)
        self.model_path = candidate

        chosen_threads = threads if threads is not None else self.default_threads
        result = run_benchmark(
            model_path=candidate,
            bin_dir=self.bin_dir,
            n_prompt=n_prompt,
            n_predict=n_predict,
            threads=chosen_threads,
            repetitions=repetitions,
            hardware=self.hardware,
        )
        self.last_result = result
        return result

    def export_result(self, path: Path | str, fmt: str) -> Path:
        """Export the most recent BenchmarkResult to JSON or CSV."""
        if self.last_result is None:
            raise ValueError("No benchmark result available to export yet.")
        target = Path(path)
        kind = fmt.lower().strip()
        if kind == "json":
            write_json([self.last_result], target)
        elif kind == "csv":
            write_csv([self.last_result], target)
        else:
            raise ValueError(f"Unsupported export format: '{fmt}'. Use 'json' or 'csv'.")
        return target
