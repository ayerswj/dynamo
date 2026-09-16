import json
from pathlib import Path

from reference_migrate import compute_reference


MIGRATED_PATH = Path("/app/output/migrated_services.json")
REPORT_PATH = Path("/app/output/migration_report.json")


def _load(path: Path):
    return json.loads(path.read_text())


def _service_map(migrated):
    return {svc["service_id"]: svc for svc in migrated}


def test_output_files_exist():
    """Both required migration output artifacts must be present."""
    assert MIGRATED_PATH.exists()
    assert REPORT_PATH.exists()


def test_outputs_end_with_trailing_newline():
    """Both output files must end with a trailing newline as required by the instruction."""
    assert MIGRATED_PATH.read_text().endswith("\n")
    assert REPORT_PATH.read_text().endswith("\n")


def test_migrated_services_matches_reference():
    """Migrated services must match the reference recomputed from /app/data inputs."""
    migrated = _load(MIGRATED_PATH)
    expected, _ = compute_reference()
    assert migrated == expected


def test_report_matches_reference():
    """The migration report must match the reference recomputed from /app/data inputs."""
    report = _load(REPORT_PATH)
    _, expected = compute_reference()
    assert report == expected


def test_dependencies_and_ordering_invariants():
    """Service ordering and dependency cleanup invariants must hold in output."""
    migrated = _load(MIGRATED_PATH)
    service_ids = [svc["service_id"] for svc in migrated]
    assert service_ids == sorted(service_ids)

    for svc in migrated:
        assert svc["service_id"] not in svc["dependencies"]
        assert all(not dep.startswith("legacy-") for dep in svc["dependencies"])
        assert len(svc["dependencies"]) == len(set(svc["dependencies"]))


def test_report_consistent_with_migrated_content():
    """Report summary must be internally consistent with migrated service data."""
    migrated = _load(MIGRATED_PATH)
    report = _load(REPORT_PATH)
    deprecated_count = sum(1 for svc in migrated if svc["deprecated"])
    assert report["total_services"] == len(migrated)
    assert report["deprecated_services"] == deprecated_count


def test_invoice_api_requires_alias_clearance():
    """invoice-api must not resolve aliases without RESOLVE_ALIASES clearance."""
    migrated = _service_map(_load(MIGRATED_PATH))
    assert migrated["invoice-api"]["dependencies"] == ["billing-worker"]


def test_reporting_cron_grace_suppresses_stale_deprecation():
    """reporting-cron must remain active under GRACE_PERIOD despite stale age."""
    migrated = _service_map(_load(MIGRATED_PATH))
    assert migrated["reporting-cron"]["deprecated"] is False


def test_invoice_api_inherits_effective_parent_scaling():
    """invoice-api must inherit billing-worker's post-swap effective scaling."""
    migrated = _service_map(_load(MIGRATED_PATH))
    assert migrated["invoice-api"]["scaling"] == {"min": 2, "max": 5}
