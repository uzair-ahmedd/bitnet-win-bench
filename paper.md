---
title: 'BitNet-WinBench: A Reproducible Windows Packaging and Benchmarking Toolkit for 1-Bit Ternary Large Language Models'
tags:
  - Python
  - Windows
  - 1-bit LLM
  - BitNet
  - benchmarking
  - CPU inference
authors:
  - name: Uzair Ahmed
    orcid: '0009-0006-1307-4596' # Placeholder ORCID (valid Mod 11-2 checksum); replace before JOSS submission
    corresponding: true
    affiliation: 1
affiliations:
  - name: Independent Researcher, Pakistan
    index: 1
date: 10 December 2026
bibliography: paper.bib
---

# Summary

`BitNet-WinBench` is an open-source Python toolkit, desktop graphical interface, and continuous-integration (CI) packaging pipeline for running and reproducibly benchmarking 1.58-bit ternary large language models (`BitNet b1.58`, weights in $\{-1, 0, +1\}$) [@ma2024era; @ma2025bitnet2b4t] on consumer Windows x86-64 processors. It pairs automated CI builds of portable `AVX2` (`x86-64-v3`) `bitnet.cpp` (`I2_S` kernel) Windows binaries [@wang2025bitnetcpp] with Win32 hardware inspection, Hugging Face model retrieval, multi-repetition throughput and latency profiling, and resident set size (RSS) memory tracking via `psutil` [@rodola2009psutil]. Users can execute standardized benchmarks or single-turn inference via the `bitnet-winbench` command-line interface (CLI) or a native `tkinter` desktop application packaged as a Windows installer (`BitNet-WinBench-Setup.exe`), exporting validated results to JSON and CSV.

# Statement of Need

Ternary 1.58-bit large language models replace floating-point matrix multiplications with integer additions and specialized mixed-precision kernels (`I2_S`), allowing multi-billion-parameter models such as `BitNet b1.58 2B4T` to run on edge CPUs within approximately 1.2 GB of RAM [@ma2024era; @wang2025bitnetcpp; @ma2025bitnet2b4t]. In practice, however, deploying and benchmarking these kernels reproducibly on consumer Windows x86-64 hardware faces three systems barriers:

1. **Toolchain fragility:** Compiling `microsoft/BitNet` (`bitnet.cpp`) on Windows requires aligning Visual Studio C++, LLVM/Clang, CMake, and Ninja while resolving MSVC header version checks (`error STL1000`), cross-DLL symbol visibility between `ggml-base` and `ggml-cpu` (`quantize_i2_s`, `dequantize_row_i2_s`), and `llama.cpp` CMake target flags.
2. **Instruction-set crashes:** Default `-march=native` (`GGML_NATIVE=ON`) CI builds emit server-class `AVX-512` instructions, causing immediate `0xC000001D` (`STATUS_ILLEGAL_INSTRUCTION`) crashes on consumer Intel and AMD laptops supporting only `AVX2`.
3. **Hybrid-CPU measurement variance:** Single-pass timings and logical-thread defaults on hybrid Performance/Efficient (P+E) processors introduce scheduling jitter and hyper-threading contention that obscure true prefill and decoding performance.

`BitNet-WinBench` removes these barriers by pairing portable `AVX2` Windows binaries with a tested Python benchmarking harness.

# State of the Field

Existing local LLM tools leave a distinct gap for reproducible Windows ternary benchmarking:

- **`microsoft/BitNet` (`bitnet.cpp`)** [@wang2025bitnetcpp] supplies the reference `I2_S` and lookup-table (`TL1`/`TL2`) C++ kernels, but relies on local source compilation (`setup_env.py`) without prebuilt portable Windows binaries, RSS memory telemetry, GUI workflows, or structured benchmark exports.
- **Upstream `llama.cpp`** [@gerganov2023llamacpp] provides cross-platform GGUF inference and `llama-bench`, yet mainline releases target general quantizations (`Q4_K_M`, `IQ2_XXS`) rather than `bitnet.cpp`'s specialized `I2_S` pipeline, leaving Windows RSS polling, physical-core defaults, and model retrieval to external scripts.
- **Ollama** [@ollama2023] simplifies model serving via a background daemon, but abstracts away deterministic `llama-bench` repetition controls, isolated prefill/generation token windows, per-run standard deviations, and isolated subprocess RSS measurement.

Rather than forking C++ kernels, `BitNet-WinBench` compiles unmodified upstream `microsoft/BitNet` sources in CI and wraps them in a validated Python harness backed by 40 unit tests on Windows and Linux.

# Software design

`BitNet-WinBench` combines a modular `src/bitnet_winbench` Python package with GitHub Actions release automation:

- **Portable `x86-64-v3` (AVX2) CI Builds:** `.github/workflows/build-bitnet-windows.yml` compiles `microsoft/BitNet` on `windows-latest` with Clang and Ninja using static linking (`-DBUILD_SHARED_LIBS=OFF`), `-DGGML_NATIVE=OFF`, `-march=x86-64-v3` (`AVX2`, `FMA`, `F16C`, `BMI2`), and `-DGGML_AVX512*=OFF`. This prevents `0xC000001D` illegal-instruction faults on non-`AVX-512` CPUs and packages `llama-bench.exe`, `llama-cli.exe`, and `llama-server.exe` into `bitnet-windows-x64-i2s.zip`.
- **Win32 Hardware Detection (`hardware_check.py`):** Queries CPU names via `winreg`, physical RAM via `GlobalMemoryStatusEx`, `AVX2`/`AVX-512` support via `kernel32.IsProcessorFeaturePresent`, and physical versus logical core counts via `psutil.cpu_count(logical=False)`.
- **Deadlock-Free Subprocess & RSS Monitoring (`runner.py`):** Polling `subprocess.Popen` on Windows with `subprocess.PIPE` can deadlock when child output fills OS pipe buffers, while `llama-cli.exe` can block on interactive `stdin`. `_run_monitored()` redirects `stdout`/`stderr` to `tempfile.TemporaryFile()` handles, sets `stdin=subprocess.DEVNULL` (with `-st` single-turn mode for CLI runs), enforces a 120 s timeout, and polls `psutil.Process.memory_info().rss` every 50 ms to capture peak RSS.
- **Structured `llama-bench` Parsing (`runner.py`, `bench_schema.py`):** `run_benchmark()` executes `llama-bench.exe -o json` across multiple repetitions (default `r=3`), parsing mean generation throughput (`avg_ts`), standard deviation (`stddev_ts`), prompt prefill speed, and time-to-first-token (`TTFT`, from `avg_ns`) into an immutable `BenchmarkResult` dataclass with JSON/CSV serializers.
- **Native GUI & Automated Provisioning (`binary_manager.py`, `model_fetcher.py`, `gui_controller.py`, `gui.py`, `packaging/`):** `ensure_binaries()` auto-fetches `bitnet-windows-x64-i2s.zip` from GitHub Releases when absent locally, and `fetch_model()` downloads `microsoft/bitnet-b1.58-2B-4T-gguf` (`ggml-model-i2_s.gguf`) or custom Hugging Face repositories. A headless `BenchController` decouples orchestration from the `tkinter` GUI and builds into `BitNet-WinBench-Setup.exe` via PyInstaller and Inno Setup.

# Empirical Validation

To validate `BitNet-WinBench` on consumer hybrid hardware, we conducted a 5-repetition thread-scaling sweep on a 12th Gen Intel Core i5-12450HX laptop processor (8 physical cores: 4 Performance [P] + 4 Efficient [E], 12 logical threads, 23.8 GB RAM, `AVX2` enabled, `AVX-512` unsupported) evaluating `microsoft/bitnet-b1.58-2B-4T-gguf` (`ggml-model-i2_s.gguf`, `I2_S` kernel, 64 prompt tokens, 32 generated tokens, `r=5`; Table 1).

Table 1: Multi-repetition `BitNet b1.58 2B4T` (`I2_S`) benchmark results on an Intel Core i5-12450HX (`pp64`, `tg32`, 5 repetitions).

| Threads | Cores | Gen (t/s) | CV | Prefill (t/s) | TTFT (ms) | RSS (MB) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 4 | P-cores only | 30.96 ± 0.54 | 1.74% | 125.91 | 508.85 | 1224.07 |
| 8 | Physical cores (4P + 4E) | 31.60 ± 0.36 | 1.14% | 109.23 | 587.51 | 1224.77 |
| 12 | All logical threads (SMT) | 32.23 ± 2.29 | 7.11% | 107.51 | 603.52 | 1225.54 |

Two architectural regimes emerge from the measurements. First, compute-bound prompt prefill peaks at 4 threads (**125.91 t/s**, **508.85 ms** TTFT)—**15.3% faster** than 8 threads (109.23 t/s) and **17.1% faster** than 12 threads (107.51 t/s)—because restricting execution to homogeneous P-cores avoids P+E barrier synchronization delays. Second, memory-bandwidth-bound token generation plateaus near 31–32 t/s, where 8 physical cores yield the most stable throughput (**1.14% coefficient of variation [CV]**). Oversubscribing all 12 logical threads inflates generation standard deviation by **6.36×** (2.29 vs. 0.36 t/s; 7.11% CV) due to Simultaneous Multithreading (SMT) contention over shared `AVX2` execution units, with negligible mean speedup. Peak RSS remains virtually constant across thread counts (**1224.07–1225.54 MB**), empirically justifying `BitNet-WinBench`'s `physical_cores` and multi-repetition defaults.

# Research impact statement

`BitNet-WinBench` lowers the barrier to reproducible 1-bit LLM evaluation on consumer Windows systems by eliminating manual C++ toolchain setup and providing deterministic JSON/CSV telemetry. Cross-hardware community benchmarking is currently underway via a structured GitHub Issue submission template (`.github/ISSUE_TEMPLATE/community-benchmark.yml`), enabling contributors to report comparative `AVX2` and `AVX-512` throughput, latency, and RSS profiles across diverse Intel and AMD desktop and laptop processors.

# AI Usage Disclosure

In accordance with JOSS transparency guidelines, generative AI tools from Google Gemini (`Gemini 3.8 Flash` during Phases 1–3, and `Gemini 4 Carbon` / `Gemini 4 Hydrogen` during manuscript and release preparation) assisted with boilerplate scaffolding, CI workflow configuration, unit test drafting, and manuscript editing. All architectural decisions, Win32 systems integrations, empirical benchmark executions on the Intel Core i5-12450HX, `pytest` verifications, and final code and manuscript reviews were performed by the author.

# References
