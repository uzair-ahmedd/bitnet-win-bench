"""Unit tests for bitnet_winbench.binary_manager."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from bitnet_winbench.binary_manager import (
    find_binary,
    list_available_binaries,
    verify_binary,
)


def test_find_binary_in_bin_dir(tmp_path: Path) -> None:
    """Verify find_binary locates an executable inside bin_dir."""
    exe = tmp_path / "llama-cli.exe"
    exe.write_bytes(b"MZ")

    assert find_binary("llama-cli.exe", bin_dir=tmp_path) == exe.resolve()
    assert find_binary("llama-cli", bin_dir=tmp_path) == exe.resolve()


def test_find_binary_missing_raises(tmp_path: Path) -> None:
    """Verify FileNotFoundError is raised when binary is absent."""
    with patch("bitnet_winbench.binary_manager.shutil.which", return_value=None):
        with pytest.raises(FileNotFoundError, match="llama-cli.exe"):
            find_binary("llama-cli.exe", bin_dir=tmp_path)


def test_list_available_binaries(tmp_path: Path) -> None:
    """Verify list_available_binaries reports present and missing binaries."""
    (tmp_path / "llama-cli.exe").write_bytes(b"MZ")
    with patch("bitnet_winbench.binary_manager.shutil.which", return_value=None):
        result = list_available_binaries(bin_dir=tmp_path)

    assert result["llama-cli.exe"] == (tmp_path / "llama-cli.exe").resolve()
    assert result["llama-bench.exe"] is None


def test_verify_binary_success_and_failure(tmp_path: Path) -> None:
    """Verify verify_binary checks returncode == 0 and missing files."""
    assert verify_binary(tmp_path / "missing.exe") is False

    exe = tmp_path / "llama-cli.exe"
    exe.write_bytes(b"MZ")
    mock_proc = MagicMock(returncode=0)
    with patch("bitnet_winbench.binary_manager.subprocess.run", return_value=mock_proc):
        assert verify_binary(exe) is True
