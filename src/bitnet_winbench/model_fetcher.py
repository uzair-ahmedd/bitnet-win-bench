"""Download and cache BitNet b1.58 GGUF models from Hugging Face."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from huggingface_hub import hf_hub_download

DEFAULT_REPO_ID = "microsoft/bitnet-b1.58-2B-4T-gguf"
DEFAULT_FILENAME = "ggml-model-i2_s.gguf"


def parse_hf_source(source: str, filename: str | None = None) -> tuple[str, str]:
    """Parse a Hugging Face repo ID or URL into (repo_id, filename)."""
    cleaned = source.strip().rstrip("/")
    if not cleaned:
        raise ValueError("Model source must be a non-empty repo ID or Hugging Face URL.")

    if cleaned.startswith(("http://", "https://")):
        parsed = urlparse(cleaned)
        if "huggingface.co" not in parsed.netloc.lower():
            raise ValueError(f"Unsupported model host: '{parsed.netloc}'. Expected huggingface.co.")
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) < 2:
            raise ValueError(f"Invalid Hugging Face URL: '{source}'.")
        repo_id = f"{parts[0]}/{parts[1]}"
        if len(parts) >= 5 and parts[2] in ("blob", "resolve"):
            url_file = "/".join(parts[4:])
            return repo_id, filename or url_file
        return repo_id, filename or DEFAULT_FILENAME

    if "/" not in cleaned or cleaned.count("/") != 1:
        raise ValueError(f"Invalid Hugging Face repo ID: '{source}'. Expected 'owner/repo'.")
    return cleaned, filename or DEFAULT_FILENAME


def fetch_model(
    source: str = DEFAULT_REPO_ID,
    filename: str | None = None,
    cache_dir: Path | str = "models",
) -> Path:
    """Download a GGUF model from Hugging Face into cache_dir and return its path."""
    repo_id, target_file = parse_hf_source(source, filename=filename)
    dest = Path(cache_dir)
    dest.mkdir(parents=True, exist_ok=True)
    local_path = hf_hub_download(
        repo_id=repo_id,
        filename=target_file,
        local_dir=str(dest),
    )
    return Path(local_path).resolve()
