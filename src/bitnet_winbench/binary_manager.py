"""Locate, verify, and auto-fetch compiled BitNet Windows binaries."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path

CORE_BINARIES = ("llama-cli.exe", "llama-bench.exe")
DEFAULT_RELEASE_REPO = "uzair-ahmedd/bitnet-win-bench"
RELEASE_ASSET_NAME = "bitnet-windows-x64-i2s.zip"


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
        "Run ensure_binaries() or download the Windows release zip into 'bin/'."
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
            [str(target), "--help"], capture_output=True, text=True, timeout=timeout_sec, check=False
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def fetch_latest_binaries(
    bin_dir: Path | str = "bin",
    repo: str = DEFAULT_RELEASE_REPO,
    asset_name: str = RELEASE_ASSET_NAME,
    timeout_sec: float = 60.0,
) -> Path:
    """Download and extract the latest Windows release zip from GitHub into bin_dir."""
    api_url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(api_url, headers={"User-Agent": "BitNet-WinBench"})
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        release = json.loads(resp.read().decode("utf-8"))

    assets = release.get("assets", [])
    match = next((a for a in assets if a.get("name") == asset_name), None)
    if match is None:
        match = next((a for a in assets if str(a.get("name", "")).endswith(".zip")), None)
    if match is None:
        raise RuntimeError(f"No '{asset_name}' asset found in latest release for '{repo}'.")

    dl_req = urllib.request.Request(match["browser_download_url"], headers={"User-Agent": "BitNet-WinBench"})
    with urllib.request.urlopen(dl_req, timeout=timeout_sec) as resp:
        archive_bytes = resp.read()

    dest = Path(bin_dir)
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
        for member in zf.namelist():
            filename = Path(member).name
            if filename.lower().endswith((".exe", ".dll")):
                (dest / filename).write_bytes(zf.read(member))
    return dest.resolve()


def ensure_binaries(bin_dir: Path | str = "bin", repo: str = DEFAULT_RELEASE_REPO) -> Path:
    """Return bin_dir if llama-bench.exe exists, otherwise fetch the latest GitHub Release."""
    try:
        return find_binary("llama-bench.exe", bin_dir=bin_dir).parent
    except FileNotFoundError:
        return fetch_latest_binaries(bin_dir=bin_dir, repo=repo)
