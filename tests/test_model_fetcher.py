"""Unit tests for bitnet_winbench.model_fetcher."""

from pathlib import Path
from unittest.mock import patch

import pytest

from bitnet_winbench.model_fetcher import (
    DEFAULT_FILENAME,
    DEFAULT_REPO_ID,
    fetch_model,
    parse_hf_source,
)


def test_parse_hf_source_repo_id_and_urls() -> None:
    """Verify repo IDs and Hugging Face URLs resolve to (repo_id, filename)."""
    assert parse_hf_source(DEFAULT_REPO_ID) == (DEFAULT_REPO_ID, DEFAULT_FILENAME)
    assert parse_hf_source(
        "https://huggingface.co/microsoft/bitnet-b1.58-2B-4T-gguf"
    ) == ("microsoft/bitnet-b1.58-2B-4T-gguf", DEFAULT_FILENAME)
    assert parse_hf_source(
        "https://huggingface.co/custom-org/custom-repo/resolve/main/model-q4.gguf"
    ) == ("custom-org/custom-repo", "model-q4.gguf")


@pytest.mark.parametrize(
    "bad_source",
    ["", "   ", "not-a-repo", "https://example.com/owner/repo"],
)
def test_parse_hf_source_invalid(bad_source: str) -> None:
    """Verify invalid model sources raise ValueError."""
    with pytest.raises(ValueError):
        parse_hf_source(bad_source)


def test_fetch_model_calls_hf_hub_download(tmp_path: Path) -> None:
    """Verify fetch_model delegates to hf_hub_download with default repo."""
    fake_gguf = tmp_path / DEFAULT_FILENAME
    fake_gguf.write_bytes(b"GGUF")

    with patch(
        "bitnet_winbench.model_fetcher.hf_hub_download",
        return_value=str(fake_gguf),
    ) as mock_dl:
        result = fetch_model(cache_dir=tmp_path)

    mock_dl.assert_called_once_with(
        repo_id=DEFAULT_REPO_ID,
        filename=DEFAULT_FILENAME,
        local_dir=str(tmp_path),
    )
    assert result == fake_gguf.resolve()
