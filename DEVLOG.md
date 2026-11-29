# Development Log (DEVLOG)

An educational log of milestones, architectural decisions, and post-mortems for **BitNet-WinBench**.

---

## Phase 1: Repository Scaffold, CI Workflow, and Core Schemas (2026-11-29)

We scaffolded the `BitNet-WinBench` repository using a modern `src/` layout, added JOSS-compliant governance files (`AI_DISCLOSURE.md`, `.gitignore`, `paper/`), and created a GitHub Actions workflow to compile `microsoft/BitNet`'s `I2_S` CPU kernels on `windows-latest`. We also implemented two focused standard-library modules—`hardware_check.py` to query Windows CPU name, cores, RAM, and `AVX2`/`AVX-512` support via `winreg` and `kernel32.dll`, and `bench_schema.py` to validate and export benchmark metrics to JSON and CSV. During local verification, `pip install` initially failed inside the offline sandbox until run with network access to fetch `pytest` and `setuptools`, after which all 11 unit tests passed in 0.17s.

## Bug Fix: MSVC STL1000 vs. Clang 20 Version Mismatch on `windows-latest` (2026-11-29)

Our first GitHub Actions run failed because the `windows-latest` runner includes Visual Studio 2026 (MSVC 14.52), whose `yvals_core.h` header rejects Clang versions older than 22 (`error STL1000`), while Chocolatey installed Clang 20. We fixed the CMake configure step in `.github/workflows/build-bitnet-windows.yml` by passing `-DCMAKE_CXX_FLAGS="-D_ALLOW_COMPILER_AND_STL_VERSION_MISMATCH"`, which tells MSVC's standard library to allow Clang 20. This keeps us on `windows-latest` while unblocking the `I2_S` binary build.
