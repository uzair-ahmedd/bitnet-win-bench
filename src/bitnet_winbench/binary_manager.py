"""Locate and verify compiled BitNet Windows inference binaries."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

CORE_BINARIES = ("llama-cli.exe", "llama-bench.exe")


def find_binary(name: str, bin_dir: Path | str = "bin") -> Path:
    """Locate a BitNet executable in bin_dir or on the system PATH."""
    base_dir = Path(bin_dir)
    candidates = [base_dir / name]
    if not name.lower().endswith(".exe"):
        candidates.append(base_dir / f"{name}.exe")

    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()

    on_path = shutil.which(name)
    if on_path:
        return Path(on_path).resolve()

    raise FileNotFoundError(
        f"Could not find '{name}' in '{base_dir}' or PATH. "
        "Download the Windows CI artifact and place .exe files in 'bin/'."
    )


def list_available_binaries(bin_dir: Path | str = "bin") -> dict[str, Path | None]:
    """Return a map of expected BitNet binaries to their resolved paths."""
    found: dict[str, Path | None] = {}
    for binary_name in CORE_BINARIES:
        try:
            found[binary_name] = find_binary(binary_name, bin_dir=bin_dir)
        except FileNotFoundError:
            found[binary_name] = None
    return found


def verify_binary(binary_path: Path | str, timeout_sec: float = 10.0) -> bool:
    """Verify an executable runs cleanly by invoking it with --help."""
    target = Path(binary_path)
    if not target.is_file():
        return False
    try:
        proc = subprocess.run(
            [str(target), "--help"],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False
