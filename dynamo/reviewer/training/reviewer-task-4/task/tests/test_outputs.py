import json
from pathlib import Path

from reference_evaluate import compute_reference


RESULTS_PATH = Path("/app/output/program_results.json")
REPORT_PATH = Path("/app/output/evaluation_report.json")


def _load(path: Path):
    return json.loads(path.read_text())


def test_output_files_exist():
    """Both required evaluation artifacts must be present."""
    assert RESULTS_PATH.exists()
    assert REPORT_PATH.exists()


def test_outputs_end_with_trailing_newline():
    """Both output files must end with a trailing newline."""
    assert RESULTS_PATH.read_text().endswith("\n")
    assert REPORT_PATH.read_text().endswith("\n")


def test_program_results_match_reference():
    """Program results must match the reference recomputed from /app/data."""
    actual = _load(RESULTS_PATH)
    expected, _ = compute_reference()
    assert actual == expected


def test_evaluation_report_match_reference():
    """Evaluation report must match the reference recomputed from /app/data."""
    actual = _load(REPORT_PATH)
    _, expected = compute_reference()
    assert actual == expected


def test_results_sorted_by_program_id():
    """program_results.json must be sorted by program_id ascending."""
    rows = _load(RESULTS_PATH)
    ids = [row["program_id"] for row in rows]
    assert ids == sorted(ids)


def test_add_basic_final_stack():
    """add-basic must finish with a single stack cell."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["add-basic"]["final_stack"] == [7]
    assert rows["add-basic"]["halt_reason"] == "HALT"


def test_div_trunc_result():
    """div-trunc must finish with one stack cell after division."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["div-trunc"]["final_stack"] == [-3]


def test_img_06_final_stack():
    """img-06 must finish with one stack cell from a pack_b image."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["img-06"]["final_stack"] == [256]


def test_img_16_final_stack():
    """img-16 must finish with one stack cell from a pack_b image."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["img-16"]["final_stack"] == [512]


def test_img_03_final_stack():
    """img-03 must finish with one stack cell."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["img-03"]["final_stack"] == [1]


def test_img_08_final_stack():
    """img-08 must finish with one stack cell."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["img-08"]["final_stack"] == [2]


def test_img_14_final_stack():
    """img-14 must finish with one stack cell."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["img-14"]["final_stack"] == [-7]


def test_mul_sub_final_stack():
    """mul-sub must finish with one stack cell after multiply and subtract."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["mul-sub"]["final_stack"] == [21]


def test_img_19_final_stack():
    """img-19 must finish with one stack cell after subtraction."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["img-19"]["final_stack"] == [5]


def test_nested_call_final_stack():
    """nested-call must finish with three stack cells."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["nested-call"]["final_stack"] == [2, 3, 10]


def test_img_07_halt_reason():
    """img-07 must halt with DIVISION_BY_ZERO."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["img-07"]["halt_reason"] == "DIVISION_BY_ZERO"
    assert rows["img-07"]["final_stack"] == []


def test_img_10_halt_reason():
    """img-10 must halt with STACK_UNDERFLOW."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["img-10"]["halt_reason"] == "STACK_UNDERFLOW"


def test_img_13_halt_reason():
    """img-13 must halt with RET_UNDERFLOW."""
    rows = {row["program_id"]: row for row in _load(RESULTS_PATH)}
    assert rows["img-13"]["halt_reason"] == "RET_UNDERFLOW"


def test_report_total_programs():
    """Report must count all catalog programs."""
    report = _load(REPORT_PATH)
    assert report["total_programs"] == 13


def test_report_halted_cleanly():
    """Report must count programs that halted with HALT."""
    report = _load(REPORT_PATH)
    assert report["halted_cleanly"] == 10


def test_report_stack_underflow_halts():
    """Report must count STACK_UNDERFLOW halts."""
    report = _load(REPORT_PATH)
    assert report["stack_underflow_halts"] == 1


def test_report_division_by_zero_halts():
    """Report must count DIVISION_BY_ZERO halts."""
    report = _load(REPORT_PATH)
    assert report["division_by_zero_halts"] == 1


def test_report_wide_immediate_programs():
    """Report must count pack_b image headers."""
    report = _load(REPORT_PATH)
    assert report["wide_immediate_programs"] == 2
