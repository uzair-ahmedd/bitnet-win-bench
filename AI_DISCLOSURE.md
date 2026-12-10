# AI Assistance Disclosure

In accordance with the Journal of Open Source Software (JOSS) transparency guidelines, we disclose the use of generative AI assistance (Google Gemini, matching `paper.md`) in developing **BitNet-WinBench**:

- **Models Used (Phases 1–3 & Release Preparation):**
  - **Gemini 3.8 Flash:** Assisted with Phase 1–3 boilerplate scaffolding, code generation, GitHub Actions CI workflow authoring, and unit test drafting.
  - **Google Gemini (Gemini 4 Carbon / Gemini 4 Hydrogen):** Assisted with JOSS manuscript (`paper.md`, `paper.bib`) drafting, CI PDF workflow setup, and `v0.2.0` release documentation updates.
- **Human Oversight & Verification:**
  - All architectural decisions, module boundaries, Win32 API integrations, and schema definitions were directed and reviewed by the human project author.
  - All empirical benchmarks were executed locally by the author on a 12th Gen Intel Core i5-12450HX laptop (including the 5-repetition `4T` / `8T` / `12T` thread-scaling sweep with `microsoft/bitnet-b1.58-2B-4T-gguf`).
  - Functional correctness and reproducibility were verified through the `pytest` unit test suite (40 tests), manual inspection of exported JSON and CSV benchmark files, and interactive verification of the native `tkinter` desktop GUI and PyInstaller bundle.
