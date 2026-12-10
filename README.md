# BitNet-WinBench

[![Tests](https://github.com/uzair-ahmedd/bitnet-win-bench/actions/workflows/tests.yml/badge.svg)](https://github.com/uzair-ahmedd/bitnet-win-bench/actions/workflows/tests.yml)

A one-click Windows packager and reproducible benchmarking toolkit for 1-bit (`BitNet b1.58`) LLMs on consumer CPUs.

## Sample Benchmark Results (Intel i5-12450HX, 5 Repetitions)

Measured on a 12th Gen Intel Core i5-12450HX (8 physical cores: 4P + 4E, 12 logical threads, 23.8 GB RAM, AVX2) running `microsoft/bitnet-b1.58-2B-4T-gguf` (`ggml-model-i2_s.gguf`, `I2_S` kernel, `pp64` / `tg32`, `r=5`):

| Threads | Core Mapping | Generation (t/s) | Gen CV | Prompt Prefill (t/s) | TTFT (ms) | Peak RAM (MB) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **4** | P-cores | 30.96 ± 0.54 | 1.74% | **125.91** | **508.85** | 1224.07 |
| **8** | Physical cores (4P + 4E) | 31.60 ± 0.36 | **1.14%** | 109.23 | 587.51 | 1224.77 |
| **12** | All logical threads (HT) | 32.23 ± 2.29 | 7.11% | 107.51 | 603.52 | 1225.54 |

### Key Empirical Findings
1. **Compute-bound prompt prefill peaks on P-cores (4T):** Prompt processing reaches **125.91 t/s** (**508.85 ms** TTFT) at 4 threads—**15.3% faster** than 8 threads and **17.1% faster** than 12 threads—by avoiding P+E barrier synchronization stalls.
2. **Memory-bandwidth-bound token generation favors physical cores (8T):** Generation throughput plateaus near ~31–32 t/s; using 8 physical cores achieves the lowest variance (**1.14% CV**), whereas all 12 logical threads increase standard deviation by **6.36×** (2.29 vs. 0.36 t/s) for a statistically negligible mean gain.
3. **Flat memory footprint:** Peak Windows RSS stays nearly constant (~1224–1226 MB) across all thread counts.

> `BitNet-WinBench` defaults to `physical_cores` and `repetitions=3` (`mean ± std` via `llama-bench -o json`) to deliver reproducible, low-variance measurements out of the box.

## Features

- **Windows Hardware Detection (`hardware_check.py`):** Queries CPU model, physical & logical cores, total RAM, and `AVX2` / `AVX-512` support.
- **Portable `x86-64-v3` CI & Auto-Fetch (`binary_manager.py`):** Compiles portable AVX2 `microsoft/BitNet` binaries on `windows-latest`, publishes `bitnet-windows-x64-i2s.zip` on `v*` tags, and auto-downloads binaries into `bin/` when missing.
- **Model Fetcher (`model_fetcher.py`):** Defaults to `microsoft/bitnet-b1.58-2B-4T-gguf` (`ggml-model-i2_s.gguf`), or accepts any custom Hugging Face repo ID or URL.
- **Desktop GUI & CLI (`gui.py`, `cli.py`):** Native `tkinter` GUI (`bitnet-winbench gui`) and CLI (`check-hw`, `fetch-model`, `bench`, `run`) with JSON/CSV export and `psutil` peak RAM tracking.
- **Windows Installer (`packaging/`):** PyInstaller `--onedir` script and Inno Setup recipe for `BitNet-WinBench-Setup.exe`.

## Development Quickstart (Windows)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

## Usage

```powershell
# Launch the desktop GUI
bitnet-winbench gui

# Or use the CLI
bitnet-winbench check-hw
bitnet-winbench fetch-model
bitnet-winbench bench --out-json results.json --out-csv results.csv
```

## Documentation & Governance

- [DEVLOG.md](DEVLOG.md) — Engineering post-mortems for each milestone and bug fix.
- [AI_DISCLOSURE.md](AI_DISCLOSURE.md) — Transparency statement on AI-assisted development.
- [CONTRIBUTING.md](CONTRIBUTING.md) — Contribution guidelines and testing workflow.
- [CITATION.cff](CITATION.cff) — Citation metadata.
