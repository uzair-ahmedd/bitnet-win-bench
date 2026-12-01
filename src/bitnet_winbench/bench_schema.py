"""Standardized JSON and CSV schema for BitNet-WinBench results."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence


def _utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class BenchmarkResult:
    """Validated record of a single BitNet CPU inference benchmark run."""

    model_name: str
    cpu_model: str
    tokens_per_sec: float
    time_to_first_token_ms: float
    peak_ram_mb: float
    prompt_tokens_per_sec: float | None = None
    tokens_per_sec_std: float = 0.0
    repetitions: int = 3
    threads: int = 1
    kernel: str = "I2_S"
    timestamp_utc: str = field(default_factory=_utc_now_iso)

    def __post_init__(self) -> None:
        """Validate required string fields and non-negative numeric metrics."""
        if not self.model_name.strip():
            raise ValueError("model_name must be a non-empty string.")
        if not self.cpu_model.strip():
            raise ValueError("cpu_model must be a non-empty string.")
        if self.tokens_per_sec < 0:
            raise ValueError("tokens_per_sec must be non-negative.")
        if self.time_to_first_token_ms < 0:
            raise ValueError("time_to_first_token_ms must be non-negative.")
        if self.peak_ram_mb < 0:
            raise ValueError("peak_ram_mb must be non-negative.")
        if self.prompt_tokens_per_sec is not None and self.prompt_tokens_per_sec < 0:
            raise ValueError("prompt_tokens_per_sec must be non-negative.")
        if self.tokens_per_sec_std < 0:
            raise ValueError("tokens_per_sec_std must be non-negative.")
        if self.repetitions < 1:
            raise ValueError("repetitions must be at least 1.")
        if self.threads < 1:
            raise ValueError("threads must be at least 1.")

    def to_dict(self) -> dict[str, Any]:
        """Serialize the benchmark result to a plain dictionary."""
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        """Serialize the benchmark result to a JSON string."""
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_json(cls, raw: str) -> BenchmarkResult:
        """Deserialize a JSON string into a validated BenchmarkResult."""
        return cls(**json.loads(raw))


def write_json(results: Sequence[BenchmarkResult], path: Path | str) -> None:
    """Write a sequence of BenchmarkResult records to a JSON file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = [item.to_dict() for item in results]
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def write_csv(results: Sequence[BenchmarkResult], path: Path | str) -> None:
    """Write a sequence of BenchmarkResult records to a CSV file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    column_names = [f.name for f in fields(BenchmarkResult)]
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=column_names)
        writer.writeheader()
        for item in results:
            writer.writerow(item.to_dict())
