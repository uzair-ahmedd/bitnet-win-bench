# Contributing to BitNet-WinBench

Thank you for contributing to **BitNet-WinBench**! We follow Journal of Open Source Software (JOSS) engineering and reproducibility standards.

## Development Setup

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

## Coding & Architecture Guidelines

1. **Modularity:** Keep every Python module focused on a single responsibility and under ~100 lines where practical.
2. **Docstrings & Typing:** Include concise docstrings and type annotations on all public classes, functions, and methods.
3. **Tests:** Add `pytest` unit tests using `unittest.mock` for any new external API, process, or hardware call. All tests must pass before opening a pull request.
4. **DEVLOG:** Document significant milestones or bug fixes with a concise 3-sentence post-mortem in `DEVLOG.md`.
5. **No Model Weights in Git:** Never commit `.gguf`, `.exe`, `.dll`, or `venv/` artifacts.

## Reporting Issues

Please open a GitHub issue with your `bitnet-winbench check-hw` output, model name, and the full error trace.
