# BitNet-WinBench

A one-click Windows packager and reproducible benchmarking toolkit for 1-bit (`BitNet b1.58`) LLMs on consumer CPUs.

## Preliminary Benchmark Results (Intel i5-12450HX, Single-Pass `-r 1`)

Measured on a 12th Gen Intel Core i5-12450HX (8 physical cores: 4P + 4E, 12 logical threads, AVX2) running `microsoft/bitnet-b1.58-2B-4T-gguf` (`ggml-model-i2_s.gguf`, `pp64` / `tg32`):

| Threads | Core Mapping | Generation (t/s) | Prompt Prefill (t/s) | TTFT (ms) | Peak RAM (MB) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **4** | P-cores | 29.92 | **116.71** | **548.39** | 1224.12 |
| **8** | Physical cores (4P + 4E) | **31.22** | 105.26 | 608.05 | 1225.49 |
| **12** | All logical threads (HT) | 15.83 | 96.33 | 664.37 | 1225.65 |

> **Why BitNet-WinBench defaults to `physical_cores` and `repetitions=3`:** Single-pass (`-r 1`) runs on consumer Windows laptops exhibit noticeable OS scheduling and thermal variance (for example, 12-thread runs ranged from 15.83 to 33.47 t/s across separate passes). To produce reproducible, publication-grade numbers, `BitNet-WinBench` defaults to `repetitions=3` (`mean ± std` via `llama-bench -o json`) and `physical_cores` as a conservative starting point.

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
