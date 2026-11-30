# BitNet-WinBench

A one-click Windows packager and reproducible benchmarking toolkit for 1-bit (`BitNet b1.58`) LLMs on consumer CPUs.

## Features (Phase 1 & 2)

- **Windows Hardware Detection (`hardware_check.py`):** Queries CPU model, logical cores, total RAM, and `AVX2` / `AVX-512` support.
- **Automated Windows CI Build:** Compiles `microsoft/BitNet` (`I2_S` CPU kernels) on `windows-latest` and publishes `.exe` artifacts.
- **Model Fetcher (`model_fetcher.py`):** Downloads `microsoft/bitnet-b1.58-2B-4T-gguf` (`ggml-model-i2_s.gguf`) or any custom Hugging Face repo/URL.
- **Benchmark Runner (`runner.py` & `bench_schema.py`):** Executes inference, tracks peak RAM with `psutil`, measures tokens/sec and TTFT, and exports JSON/CSV.
- **Unified CLI (`bitnet-winbench`):** `check-hw`, `fetch-model`, `bench`, and `run`.

## Development Quickstart (Windows)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

## CLI Usage

```powershell
bitnet-winbench check-hw
bitnet-winbench fetch-model
bitnet-winbench bench --model models/ggml-model-i2_s.gguf --bin-dir bin
```

## Documentation & Governance

- [DEVLOG.md](DEVLOG.md) — Engineering post-mortems for each milestone and bug fix.
- [AI_DISCLOSURE.md](AI_DISCLOSURE.md) — Transparency statement on AI-assisted development.
