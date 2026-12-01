"""Unit tests for bitnet_winbench.binary_manager."""

import io
import json
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from bitnet_winbench.binary_manager import (
    RELEASE_ASSET_NAME,
    ensure_binaries,
    fetch_latest_binaries,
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
    with patch("bitnet_winbench.binary_manager.subprocess.run", return_value=MagicMock(returncode=0)):
        assert verify_binary(exe) is True


def test_fetch_latest_binaries_extracts_exe(tmp_path: Path) -> None:
    """Verify fetch_latest_binaries downloads and extracts .exe files from release zip."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("nested/llama-bench.exe", b"MZ-bench")
        zf.writestr("nested/README.txt", b"ignore-me")
    zip_bytes = buf.getvalue()

    release_json = json.dumps({
        "assets": [{"name": RELEASE_ASSET_NAME, "browser_download_url": "https://example.com/asset.zip"}]
    }).encode("utf-8")

    resp_meta = MagicMock()
    resp_meta.__enter__.return_value.read.return_value = release_json
    resp_zip = MagicMock()
    resp_zip.__enter__.return_value.read.return_value = zip_bytes

    with patch("bitnet_winbench.binary_manager.urllib.request.urlopen", side_effect=[resp_meta, resp_zip]):
        out_dir = fetch_latest_binaries(bin_dir=tmp_path)

    assert out_dir == tmp_path.resolve()
    assert (tmp_path / "llama-bench.exe").read_bytes() == b"MZ-bench"
    assert not (tmp_path / "README.txt").exists()


def test_ensure_binaries_skips_download_when_present(tmp_path: Path) -> None:
    """Verify ensure_binaries returns bin_dir without network when llama-bench.exe exists."""
    (tmp_path / "llama-bench.exe").write_bytes(b"MZ")
    with patch("bitnet_winbench.binary_manager.fetch_latest_binaries") as mock_fetch:
        resolved = ensure_binaries(bin_dir=tmp_path)
    assert resolved == tmp_path.resolve()
    mock_fetch.assert_not_called()
