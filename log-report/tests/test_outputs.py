import json
from pathlib import Path

REPORT = Path("/app/report.json")


def test_report_is_valid_json():
    """Criterion 1: report is written to /app/report.json and contains valid JSON."""
    assert REPORT.exists(), "report.json not found"
    data = json.loads(REPORT.read_text())
    assert isinstance(data, dict), "report.json root is not a JSON object"


def test_total_requests():
    """Criterion 2: total_requests equals the total number of log entries."""
    data = json.loads(REPORT.read_text())
    assert data["total_requests"] == 6, (
        f"expected total_requests=6, got {data.get('total_requests')}"
    )


def test_unique_ips():
    """Criterion 3: unique_ips equals the number of distinct client IP addresses."""
    data = json.loads(REPORT.read_text())
    assert data["unique_ips"] == 3, (
        f"expected unique_ips=3, got {data.get('unique_ips')}"
    )


def test_top_path():
    """Criterion 4: top_path equals the most-requested path."""
    data = json.loads(REPORT.read_text())
    assert data["top_path"] == "/index.html", (
        f"expected top_path=/index.html, got {data.get('top_path')}"
    )
