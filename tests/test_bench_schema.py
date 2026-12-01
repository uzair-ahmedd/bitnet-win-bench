"""Unit tests for bitnet_winbench.bench_schema."""

import csv
import json
from pathlib import Path

import pytest

from bitnet_winbench.bench_schema import BenchmarkResult, write_csv, write_json


def _sample_result() -> BenchmarkResult:
    """Create a deterministic BenchmarkResult fixture."""
    return BenchmarkResult(
        model_name="BitNet-b1.58-2B-4T",
        cpu_model="AMD Ryzen 7 7840U",
        tokens_per_sec=42.5,
        time_to_first_token_ms=118.4,
        peak_ram_mb=1420.0,
        threads=8,
        kernel="I2_S",
        timestamp_utc="2026-11-29T18:00:00+00:00",
    )


def test_benchmark_result_json_roundtrip() -> None:
    """Verify JSON serialization and deserialization preserve all fields."""
    original = _sample_result()
    reloaded = BenchmarkResult.from_json(original.to_json())
    assert reloaded == original


@pytest.mark.parametrize(
    "kwargs",
    [
        {"model_name": "   "},
        {"cpu_model": ""},
        {"tokens_per_sec": -1.0},
        {"time_to_first_token_ms": -0.1},
        {"peak_ram_mb": -50.0},
        {"tokens_per_sec_std": -0.5},
        {"repetitions": 0},
        {"threads": 0},
    ],
)
def test_benchmark_result_validation_errors(kwargs: dict) -> None:
    """Verify invalid field values raise ValueError."""
    base = _sample_result().to_dict()
    base.update(kwargs)
    with pytest.raises(ValueError):
        BenchmarkResult(**base)


def test_write_json_and_csv(tmp_path: Path) -> None:
    """Verify write_json and write_csv produce valid, readable output files."""
    results = [_sample_result()]
    json_path = tmp_path / "out" / "results.json"
    csv_path = tmp_path / "out" / "results.csv"

    write_json(results, json_path)
    write_csv(results, csv_path)

    loaded_json = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(loaded_json) == 1
    assert loaded_json[0]["tokens_per_sec"] == 42.5
    assert loaded_json[0]["cpu_model"] == "AMD Ryzen 7 7840U"

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    assert rows[0]["model_name"] == "BitNet-b1.58-2B-4T"
    assert rows[0]["peak_ram_mb"] == "1420.0"
