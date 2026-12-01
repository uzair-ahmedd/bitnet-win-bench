"""PyInstaller --onedir build helper for packaging BitNet-WinBench on Windows."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRY = ROOT / "src" / "bitnet_winbench" / "gui.py"


def build_onedir() -> int:
    """Invoke PyInstaller to produce dist/BitNet-WinBench/."""
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name",
        "BitNet-WinBench",
        "--paths",
        str(ROOT / "src"),
        "--collect-all",
        "bitnet_winbench",
        str(ENTRY),
    ]
    return subprocess.run(cmd, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(build_onedir())
