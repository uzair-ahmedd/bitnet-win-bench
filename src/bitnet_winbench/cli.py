"""Command-line interface for BitNet-WinBench."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from typing import Sequence

from bitnet_winbench.bench_schema import BenchmarkResult, write_csv, write_json
from bitnet_winbench.hardware_check import detect_hardware
from bitnet_winbench.model_fetcher import DEFAULT_REPO_ID, fetch_model
from bitnet_winbench.runner import run_benchmark, run_cli_inference


def build_parser() -> argparse.ArgumentParser:
    """Construct the bitnet-winbench CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="bitnet-winbench",
        description="Reproducible Windows benchmarking toolkit for BitNet b1.58 LLMs.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check-hw", help="Inspect CPU, RAM, and AVX2/AVX-512 support.")
    sub.add_parser("gui", help="Launch the BitNet-WinBench desktop GUI.")

    fetch_p = sub.add_parser("fetch-model", help="Download a BitNet GGUF model.")
    fetch_p.add_argument("--source", default=DEFAULT_REPO_ID, help="Hugging Face repo ID or URL.")
    fetch_p.add_argument("--filename", default=None, help="Override GGUF filename.")
    fetch_p.add_argument("--cache-dir", default="models", help="Local model cache directory.")

    for name in ("bench", "run"):
        p = sub.add_parser(name, help=f"Run BitNet CPU benchmark ({name}).")
        if name == "bench":
            p.add_argument("--model", default="models/ggml-model-i2_s.gguf", help="Path to local .gguf model.")
            p.add_argument("--n-prompt", type=int, default=64, help="Prompt tokens to prefill.")
            p.add_argument("--n-predict", type=int, default=32, help="Tokens to generate.")
            p.add_argument("--repetitions", type=int, default=3, help="Benchmark repetitions (default: 3).")
        else:
            p.add_argument("--source", default=DEFAULT_REPO_ID, help="Hugging Face repo ID or URL.")
            p.add_argument("--filename", default=None, help="Override GGUF filename.")
            p.add_argument("--cache-dir", default="models", help="Local model cache directory.")
            p.add_argument("--n-predict", type=int, default=64, help="Tokens to generate.")
            p.add_argument("--prompt", default="Explain 1-bit LLMs in one sentence.", help="Prompt.")
        p.add_argument("--bin-dir", default="bin", help="Directory containing BitNet .exe files.")
        p.add_argument("--threads", type=int, default=None, help="CPU threads (default: physical cores).")
        p.add_argument("--timeout", type=float, default=120.0, help="Timeout in seconds.")
        p.add_argument("--out-json", default=None, help="Optional JSON output path.")
        p.add_argument("--out-csv", default=None, help="Optional CSV output path.")

    return parser


def _save_outputs(result: BenchmarkResult, args: argparse.Namespace) -> None:
    """Write benchmark results to requested JSON/CSV files and print JSON."""
    if args.out_json:
        write_json([result], args.out_json)
    if args.out_csv:
        write_csv([result], args.out_csv)
    print(result.to_json())


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning process exit code."""
    args = build_parser().parse_args(argv)
    if args.command == "check-hw":
        print(json.dumps(asdict(detect_hardware()), indent=2))
        return 0
    if args.command == "gui":
        from bitnet_winbench.gui import main as gui_main
        return gui_main()
    if args.command == "fetch-model":
        print(str(fetch_model(args.source, filename=args.filename, cache_dir=args.cache_dir)))
        return 0

    threads = args.threads if args.threads is not None else detect_hardware().physical_cores
    if args.command == "bench":
        result = run_benchmark(
            model_path=args.model, bin_dir=args.bin_dir, n_prompt=args.n_prompt,
            n_predict=args.n_predict, threads=threads, repetitions=args.repetitions,
            timeout_sec=args.timeout,
        )
    else:
        model_path = fetch_model(args.source, filename=args.filename, cache_dir=args.cache_dir)
        result = run_cli_inference(
            model_path=model_path, bin_dir=args.bin_dir, prompt=args.prompt,
            n_predict=args.n_predict, threads=threads, timeout_sec=args.timeout,
        )
    _save_outputs(result, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
