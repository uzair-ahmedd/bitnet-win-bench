# BitNet-WinBench

A one-click Windows packager and reproducible benchmarking toolkit for 1-bit (`BitNet b1.58`) LLMs on consumer CPUs.

## Phase 1 Status

- [x] Repository scaffold (`src/` layout, `pyproject.toml`, `.gitignore`, `paper/`, `DEVLOG.md`, `AI_DISCLOSURE.md`)
- [x] GitHub Actions CI workflow (`.github/workflows/build-bitnet-windows.yml`) to compile `microsoft/BitNet` (`I2_S` kernels) on `windows-latest`
- [x] `hardware_check.py`: Windows CPU model, core count, total RAM, and `AVX2` / `AVX-512` detection
- [x] `bench_schema.py`: Standardized JSON and CSV schema for reproducible benchmark metrics
- [x] `pytest` unit tests

## Development Quickstart (Windows)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

## Documentation & Governance

- [DEVLOG.md](DEVLOG.md) — Engineering post-mortems for each milestone and bug fix.
- [AI_DISCLOSURE.md](AI_DISCLOSURE.md) — Transparency statement on AI-assisted development.
