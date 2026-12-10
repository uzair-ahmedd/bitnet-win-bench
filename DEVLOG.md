# Development Log (DEVLOG)

An educational log of milestones, architectural decisions, and post-mortems for **BitNet-WinBench**.

---

## Phase 1: Repository Scaffold, CI Workflow, and Core Schemas (2026-11-29)

We scaffolded the `BitNet-WinBench` repository using a modern `src/` layout, added JOSS-compliant governance files (`AI_DISCLOSURE.md`, `.gitignore`, `paper/`), and created a GitHub Actions workflow to compile `microsoft/BitNet`'s `I2_S` CPU kernels on `windows-latest`. We also implemented two focused standard-library modules—`hardware_check.py` to query Windows CPU name, cores, RAM, and `AVX2`/`AVX-512` support via `winreg` and `kernel32.dll`, and `bench_schema.py` to validate and export benchmark metrics to JSON and CSV. During local verification, `pip install` initially failed inside the offline sandbox until run with network access to fetch `pytest` and `setuptools`, after which all 11 unit tests passed in 0.17s.

## Bug Fix: MSVC STL1000 vs. Clang 20 Version Mismatch on `windows-latest` (2026-11-29)

Our first GitHub Actions run failed because the `windows-latest` runner includes Visual Studio 2026 (MSVC 14.52), whose `yvals_core.h` header rejects Clang versions older than 22 (`error STL1000`), while Chocolatey installed Clang 20. We fixed the CMake configure step in `.github/workflows/build-bitnet-windows.yml` by passing `-DCMAKE_CXX_FLAGS="-D_ALLOW_COMPILER_AND_STL_VERSION_MISMATCH"`, which tells MSVC's standard library to allow Clang 20. This keeps us on `windows-latest` while unblocking the `I2_S` binary build.

## Bug Fix: Cross-DLL Linker Failure for `quantize_i2_s` and `dequantize_row_i2_s` (2026-11-30)

The second CI run failed during linking because `ggml-base.dll` referenced `quantize_i2_s` and `dequantize_row_i2_s`, which are implemented in the separate `ggml-cpu` library (`src/ggml-bitnet-mad.cpp`). With CMake's default `BUILD_SHARED_LIBS=ON`, Windows `lld-link` cannot resolve those symbols across standalone DLL boundaries. We fixed this by adding `-DBUILD_SHARED_LIBS=OFF` in `.github/workflows/build-bitnet-windows.yml`, statically linking `ggml-base` and `ggml-cpu` into self-contained `.exe` binaries.

## Bug Fix: Missing `.exe` Artifacts (`LLAMA_BUILD_EXAMPLES=OFF` Default) (2026-11-30)

The third CI run compiled and linked successfully, but `actions/upload-artifact` failed because `dist/bitnet-windows-x64/` was empty. In `microsoft/BitNet`'s `llama.cpp` submodule, CLI executables such as `llama-cli.exe` and `llama-bench.exe` are gated behind `LLAMA_BUILD_EXAMPLES`, which defaults to `OFF`. We fixed this by adding `-DLLAMA_BUILD_EXAMPLES=ON` to the CMake configure step and tightening the PowerShell artifact collection filter to fail immediately if no `.exe` or `.dll` files are produced.

## Bug Fix: Enabling `LLAMA_BUILD_TOOLS=ON` for Executable Targets (2026-11-30)

The fourth CI run still produced no `.exe` files because upstream `llama.cpp` moved `llama-cli`, `llama-bench`, and `llama-quantize` under `LLAMA_BUILD_TOOLS`, so only static `.lib` archives were compiled. We fixed this in `.github/workflows/build-bitnet-windows.yml` by adding `-DLLAMA_BUILD_TOOLS=ON` and `-DLLAMA_BUILD_SERVER=ON` to CMake, and passing `--target llama-cli llama-bench llama-quantize llama-server` to `cmake --build`. This ensures the exact inference and benchmarking executables we need are built and collected.

## Bug Fix: Adding `LLAMA_BUILD_COMMON=ON` to Generate CLI/Benchmark Targets (2026-11-30)

The fifth CI run failed with `unknown target 'llama-cli'` because `llama.cpp`'s CMake configuration gates all CLI, benchmark, and server executables behind `LLAMA_BUILD_COMMON=ON`. Without `LLAMA_BUILD_COMMON=ON`, enabling `LLAMA_BUILD_TOOLS` and `LLAMA_BUILD_EXAMPLES` did not register any executable targets in Ninja. We fixed `.github/workflows/build-bitnet-windows.yml` by adding `-DLLAMA_BUILD_COMMON=ON` (matching `microsoft/BitNet`'s `setup_env.py`) and building all default targets with `cmake --build build --config Release --parallel`.

## Phase 2: Binary Manager, Model Fetcher, Benchmark Runner, and CLI (2026-11-30)

We implemented four focused, single-responsibility modules under `src/bitnet_winbench/`: `binary_manager.py` to locate and verify Windows `.exe` binaries, `model_fetcher.py` to download `microsoft/bitnet-b1.58-2B-4T-gguf` (`ggml-model-i2_s.gguf`) or any custom Hugging Face repo/URL, `runner.py` to measure tokens/sec, TTFT, and peak RSS RAM via `psutil`, and `cli.py` to expose the `bitnet-winbench` CLI. We also added `.github/workflows/test-python.yml` to run `pytest` automatically on `windows-latest` alongside the C++ build workflow. After installing `psutil` and `huggingface-hub` in the local virtual environment, all 28 unit tests across 6 test files passed in 0.71s.

## Bug Fix: Portable `x86-64-v3` (AVX2) Build for Consumer CPUs (`0xC000001D`) (2026-11-30)

Our first real local benchmark on an Intel Core i5-12450HX (`avx512_supported: false`) crashed immediately with `exit 3221225501` (`0xC000001D`, `STATUS_ILLEGAL_INSTRUCTION`) because `GGML_NATIVE=ON` caused the GitHub Actions runner to compile with `-march=native` and emit server-grade instructions (such as AVX-512) unsupported on consumer 12th-gen Intel CPUs. We fixed `.github/workflows/build-bitnet-windows.yml` by disabling `GGML_NATIVE` and AVX-512 flags while explicitly targeting portable `x86-64-v3` (`AVX2`, `FMA`, `F16C`, `BMI2`), and trimmed the artifact collection step to only `llama-cli.exe`, `llama-bench.exe`, `llama-server.exe`, and `ggml*.dll`/`llama*.dll`. We also updated `cli.py` so `bitnet-winbench bench` defaults `--model` to `models/ggml-model-i2_s.gguf` when omitted.

## Milestone & Bug Fix: First Live i5-12450HX Benchmark & Pipe Deadlock Fix (2026-11-30)

Our portable AVX2 `llama-bench.exe` binary ran natively on an Intel Core i5-12450HX (`-t 8 -p 64 -n 32 -r 1`), achieving 106.84 tokens/sec prompt processing and 28.06 tokens/sec token generation. However, `bitnet-winbench bench` hung silently because polling `subprocess.Popen` with `PIPE` buffers on Windows deadlocks when the child fills `stdout`/`stderr`, and `llama-cli.exe` waited on interactive `stdin`. We fixed `runner.py` and `cli.py` by switching `run_benchmark()` to `llama-bench.exe -o json`, passing `-st` to `llama-cli.exe` in `run`, redirecting `stdout`/`stderr` to `tempfile.TemporaryFile()` with `stdin=subprocess.DEVNULL`, and adding a 120s timeout guard.

## Phase 3: Physical-Core Defaults, Auto-Release Fetch, Native GUI, and Packaging (2026-12-01)

Thread-scaling benchmarks on a hybrid Intel Core i5-12450HX showed that using all 12 logical threads dropped generation speed by 49.3% (15.83 t/s vs. 31.22 t/s at 8 physical cores) due to hyper-threading AVX2 contention, so we updated `hardware_check.py`, `runner.py`, `cli.py`, and the GUI to default to `physical_cores`. We added GitHub Release zip publishing on `v*` tags in `.github/workflows/build-bitnet-windows.yml`, auto-download helpers (`fetch_latest_binaries`/`ensure_binaries`) in `binary_manager.py`, a decoupled `tkinter` desktop GUI (`gui_controller.py` + `gui.py`), Windows PyInstaller/Inno Setup packaging scripts under `packaging/`, and JOSS essentials (`CONTRIBUTING.md`, `CITATION.cff`, and the benchmark table in `README.md`). All 38 unit tests across 7 test modules—including headless GUI controller and mocked GitHub release extraction tests—passed in 0.69s.

## Enhancement: Multi-Repetition Statistical Reporting (`mean ± std`) (2026-12-01)

GUI smoke testing on the Intel i5-12450HX revealed that single-pass (`-r 1`) runs had high OS and thermal variance (12 threads hit 33.47 t/s vs. 15.83 t/s earlier), making `-r 1` too noisy for publishable benchmarks. We upgraded `bench_schema.py`, `runner.py`, `cli.py`, and `gui.py` to default to `repetitions=3`, parse `stddev_ts` from `llama-bench.exe -o json` into `tokens_per_sec_std`, and display `XX.XX ± Y.YY` in the GUI. We also toned down the single-run hyper-threading claim in `README.md` pending a full multi-repetition sweep.

## Milestone: Phase 3 Verified & `v0.1.0` Release Readiness (2026-12-01)

A 5-repetition thread-scaling sweep on the 12th Gen Intel Core i5-12450HX confirmed our architecture end-to-end: prompt prefill peaked on 4 P-cores (125.91 t/s, 508.85 ms TTFT), while 8 physical cores achieved the lowest generation variance (31.60 ± 0.36 t/s, 1.14% CV) compared to 12 logical threads (32.23 ± 2.29 t/s, 7.11% CV, 6.36× higher std). Peak RSS remained flat at ~1224–1226 MB across all thread counts, validating both our `psutil` memory monitor and our `physical_cores` default. We updated `README.md` with the 5-rep dataset and prepared `v0.1.0` to trigger our first automated GitHub Release containing `bitnet-windows-x64-i2s.zip`.

## Milestone: Automated Windows Installer & Cross-Platform JOSS Test CI (2026-12-10)

We verified the local PyInstaller `--onedir` build (`dist/BitNet-WinBench/BitNet-WinBench.exe` compiled cleanly with `tkinter` and `psutil` hooks) and added `*.spec` to `.gitignore` alongside `build/` and `dist/`. We then extended `.github/workflows/build-bitnet-windows.yml` so `v*` tag pushes automatically bundle the PyInstaller app, compile `BitNet-WinBench-Setup.exe` via Inno Setup, and attach it to the GitHub Release alongside `bitnet-windows-x64-i2s.zip`. Finally, we replaced the single-OS test workflow with `.github/workflows/tests.yml` (a Windows + Ubuntu matrix on Python 3.11 and 3.12), guarded Windows-only hardware calls in `tests/`, added the CI badge to `README.md`, and confirmed all 40 `pytest` tests pass.

## Release `v0.2.0`: JOSS Manuscript, Governance Files, and Metadata Sync (2026-12-10)

We finalized the JOSS submission package by adding `paper.md`, `paper.bib`, `.github/workflows/paper-draft.yml` (`openjournals/inara`), and `CODE_OF_CONDUCT.md` (Contributor Covenant v2.1), updating `AI_DISCLOSURE.md` with full model and human-verification details, and bumping `pyproject.toml`, `packaging/installer.iss`, `CITATION.cff`, and `__version__` to `0.2.0` for the `v0.2.0` GitHub Release.

## Release `v0.2.1`: JOSS Manuscript Polish, Community Benchmark Template, and Zenodo DOI (2026-12-10)

We refined `paper.md` (updating affiliation to `Independent Researcher, Pakistan`, shortening Table 1 headers to prevent PDF wrapping, renaming the design section to `Software design`, adding a `Research impact statement`, and aligning `AI Usage Disclosure` with `AI_DISCLOSURE.md`), added `.github/ISSUE_TEMPLATE/community-benchmark.yml` for cross-hardware community submissions, and bumped all package and citation metadata to `0.2.1` to trigger Zenodo DOI minting.
