"""Lightweight native Windows desktop GUI for BitNet-WinBench."""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from bitnet_winbench.bench_schema import BenchmarkResult
from bitnet_winbench.gui_controller import BenchController, format_hardware_summary
from bitnet_winbench.model_fetcher import DEFAULT_REPO_ID


class BitNetWinBenchApp(ttk.Frame):
    """Tkinter main frame for one-click BitNet CPU setup and benchmarking."""

    def __init__(self, master: tk.Tk, controller: BenchController | None = None) -> None:
        super().__init__(master, padding=14)
        self.ctrl = controller or BenchController()
        self.pack(fill="both", expand=True)
        self.source_var = tk.StringVar(value=DEFAULT_REPO_ID)
        self.threads_var = tk.IntVar(value=self.ctrl.default_threads)
        self.reps_var = tk.IntVar(value=3)
        self.status_var = tk.StringVar(value="Ready.")
        self.metrics = {k: tk.StringVar(value="—") for k in ("tg", "pp", "ttft", "ram")}
        self._build_widgets()

    def _build_widgets(self) -> None:
        ttk.Label(self, text="BitNet-WinBench", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        ttk.Label(self, text=format_hardware_summary(self.ctrl.hardware), wraplength=540).pack(anchor="w", pady=(2, 10))

        form = ttk.LabelFrame(self, text="Configuration", padding=10)
        form.pack(fill="x", pady=4)
        ttk.Label(form, text="HF Repo / URL:").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.source_var, width=48).grid(row=0, column=1, padx=6, pady=2)
        ttk.Label(form, text="Threads (Physical default):").grid(row=1, column=0, sticky="w")
        ttk.Spinbox(form, from_=1, to=max(1, self.ctrl.hardware.logical_cores), textvariable=self.threads_var, width=8).grid(
            row=1, column=1, sticky="w", padx=6, pady=2
        )
        ttk.Label(form, text="Repetitions (-r):").grid(row=2, column=0, sticky="w")
        ttk.Spinbox(form, from_=1, to=20, textvariable=self.reps_var, width=8).grid(row=2, column=1, sticky="w", padx=6, pady=2)

        btns = ttk.Frame(self)
        btns.pack(fill="x", pady=8)
        self.setup_btn = ttk.Button(btns, text="Setup Binaries & Model", command=self._on_setup)
        self.bench_btn = ttk.Button(btns, text="Run Benchmark", command=self._on_bench)
        self.setup_btn.pack(side="left", padx=(0, 8))
        self.bench_btn.pack(side="left")

        res = ttk.LabelFrame(self, text="Benchmark Results", padding=10)
        res.pack(fill="x", pady=4)
        labels = [("Generation (tokens/s):", "tg"), ("Prompt Prefill (tokens/s):", "pp"), ("TTFT (ms):", "ttft"), ("Peak RAM (MB):", "ram")]
        for idx, (label, key) in enumerate(labels):
            ttk.Label(res, text=label).grid(row=idx, column=0, sticky="w", pady=1)
            ttk.Label(res, textvariable=self.metrics[key], font=("Segoe UI", 10, "bold")).grid(row=idx, column=1, sticky="w", padx=10)

        exp = ttk.Frame(self)
        exp.pack(fill="x", pady=6)
        ttk.Button(exp, text="Export JSON", command=lambda: self._on_export("json")).pack(side="left", padx=(0, 8))
        ttk.Button(exp, text="Export CSV", command=lambda: self._on_export("csv")).pack(side="left")
        ttk.Label(self, textvariable=self.status_var).pack(anchor="w", pady=(6, 0))

    def _run_bg(self, label: str, work: Callable[[], None]) -> None:
        self.setup_btn.config(state="disabled")
        self.bench_btn.config(state="disabled")
        self.status_var.set(label)

        def worker() -> None:
            try:
                work()
            except Exception as exc:
                self.after(0, lambda e=exc: messagebox.showerror("Error", str(e)))
                self.after(0, lambda: self.status_var.set("Failed."))
            finally:
                self.after(0, lambda: self.setup_btn.config(state="normal"))
                self.after(0, lambda: self.bench_btn.config(state="normal"))

        threading.Thread(target=worker, daemon=True).start()

    def _on_setup(self) -> None:
        src = self.source_var.get()
        self._run_bg("Downloading binaries & model...", lambda: (
            self.ctrl.setup_assets(src),
            self.after(0, lambda: self.status_var.set("Binaries and model ready.")),
        ))

    def _on_bench(self) -> None:
        src = self.source_var.get()
        threads, reps = int(self.threads_var.get()), int(self.reps_var.get())
        self._run_bg(f"Running benchmark ({threads} threads, {reps} reps)...", lambda: (
            res := self.ctrl.execute_benchmark(threads=threads, source=src, repetitions=reps),
            self.after(0, lambda r=res: self._show_result(r)),
        ))

    def _show_result(self, res: BenchmarkResult) -> None:
        self.metrics["tg"].set(f"{res.tokens_per_sec:.2f} ± {res.tokens_per_sec_std:.2f}")
        self.metrics["pp"].set(f"{res.prompt_tokens_per_sec:.2f}" if res.prompt_tokens_per_sec is not None else "—")
        self.metrics["ttft"].set(f"{res.time_to_first_token_ms:.2f}")
        self.metrics["ram"].set(f"{res.peak_ram_mb:.2f}")
        self.status_var.set(f"Completed ({res.threads} threads, {res.repetitions} reps).")

    def _on_export(self, fmt: str) -> None:
        if self.ctrl.last_result is None:
            messagebox.showinfo("Export", "Run a benchmark first before exporting.")
            return
        path = filedialog.asksaveasfilename(defaultextension=f".{fmt}", filetypes=[(fmt.upper(), f"*.{fmt}")])
        if path:
            self.ctrl.export_result(path, fmt)
            self.status_var.set(f"Exported {fmt.upper()} to {path}")


def main() -> int:
    """Launch the BitNet-WinBench desktop GUI."""
    root = tk.Tk()
    root.title("BitNet-WinBench")
    root.resizable(False, False)
    BitNetWinBenchApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
