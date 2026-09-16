import json
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def outputs():
    shutil.copy("/tests/events_hidden.csv", "/app/data/events.csv")
    subprocess.run(["python3", "/app/pipeline/main.py"], check=True)
    result = json.loads(Path("/app/report.json").read_text())
    reference = json.loads(Path("/tests/reference_hidden.json").read_text())
    return result, reference


def test_report_exists():
    """Pipeline writes /app/report.json after processing the event records."""
    assert Path("/app/report.json").exists()


def test_total_events(outputs):
    """total_events is the exact integer count of all records processed."""
    result, ref = outputs
    assert result["total_events"] == ref["total_events"]


def test_total_amount(outputs):
    """total_amount is the sum of raw event amounts, within 1e-6 absolute tolerance."""
    result, ref = outputs
    assert abs(result["total_amount"] - ref["total_amount"]) < 1e-6


def test_events_per_region(outputs):
    """events_per_region contains exact integer event counts for each region."""
    result, ref = outputs
    assert result["events_per_region"] == ref["events_per_region"]


def test_amount_per_region(outputs):
    """amount_per_region contains the sum of raw event amounts per region, within 1e-6."""
    result, ref = outputs
    for region, expected in ref["amount_per_region"].items():
        assert abs(result["amount_per_region"].get(region, 0.0) - expected) < 1e-6


def test_hourly_counts(outputs):
    """hourly_counts contains exact integer counts per half-open hour window [H, H+1) in UTC."""
    result, ref = outputs
    assert result["hourly_counts"] == ref["hourly_counts"]
