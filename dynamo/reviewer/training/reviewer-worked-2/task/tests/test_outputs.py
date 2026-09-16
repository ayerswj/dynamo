import os
import json
import pytest

OUTPUT_PATH = "/app/output.json"

@pytest.fixture
def output_data():
    """Loads the agent's output JSON file."""
    assert os.path.exists(OUTPUT_PATH), f"Output file not found at {OUTPUT_PATH}"
    with open(OUTPUT_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def test_output_schema(output_data):
    """Verify that the output JSON follows the exact schema requested in instruction.md."""
    assert isinstance(output_data, dict), "Output must be a JSON object"
    
    # Check top-level keys
    for key in ["delta", "vega", "curvature", "total"]:
        assert key in output_data, f"Missing key '{key}' in output"

    # Check risk structure
    for risk in ["delta", "vega", "curvature"]:
        risk_data = output_data[risk]
        assert isinstance(risk_data, dict), f"'{risk}' must be a nested JSON object"
        for scenario in ["medium", "high", "low", "final"]:
            assert scenario in risk_data, f"Missing '{scenario}' in '{risk}' object"
            assert isinstance(risk_data[scenario], (int, float)), f"Value '{scenario}' in '{risk}' must be a number"

    assert isinstance(output_data["total"], (int, float)), "'total' must be a number"

def test_delta_capital_charges(output_data):
    """Verify that Delta SBM capital charges are calculated correctly under all scenarios."""
    delta = output_data["delta"]
    
    # Expected values derived from reference calculation:
    # Medium: 3766427.35, High: 3797848.9, Low: 3702784.43, Final: 3797848.9
    assert delta["medium"] == pytest.approx(3766427.35, abs=1e-1)
    assert delta["high"] == pytest.approx(3797848.9, abs=1e-1)
    assert delta["low"] == pytest.approx(3702784.43, abs=1e-1)
    assert delta["final"] == pytest.approx(3797848.9, abs=1e-1)

def test_vega_capital_charges(output_data):
    """Verify that Vega SBM capital charges are calculated correctly under all scenarios."""
    vega = output_data["vega"]
    
    # Expected values derived from reference calculation:
    # Medium: 71586.80, High: 74253.81, Low: 64700.03, Final: 74253.81
    assert vega["medium"] == pytest.approx(71586.80, abs=1e-1)
    assert vega["high"] == pytest.approx(74253.81, abs=1e-1)
    assert vega["low"] == pytest.approx(64700.03, abs=1e-1)
    assert vega["final"] == pytest.approx(74253.81, abs=1e-1)

def test_curvature_capital_charges(output_data):
    """Verify that Curvature SBM capital charges are calculated correctly under all scenarios."""
    curvature = output_data["curvature"]
    
    # Expected values derived from reference calculation:
    # Medium: 1341810.76, High: 1353187.28, Low: 1326490.31, Final: 1353187.28
    assert curvature["medium"] == pytest.approx(1341810.76, abs=1e-1)
    assert curvature["high"] == pytest.approx(1353187.28, abs=1e-1)
    assert curvature["low"] == pytest.approx(1326490.31, abs=1e-1)
    assert curvature["final"] == pytest.approx(1353187.28, abs=1e-1)

def test_total_capital_charge(output_data):
    """Verify that the total capital charge is the sum of final Delta, Vega, and Curvature charges."""
    total = output_data["total"]
    
    # Expected total = 3797848.90 + 74253.81 + 1353187.28 = 5225289.99
    assert total == pytest.approx(5225289.99, abs=1e-1)
    
    # Check that total actually matches the sum of the agent's reported final charges
    delta_final = output_data["delta"]["final"]
    vega_final = output_data["vega"]["final"]
    curvature_final = output_data["curvature"]["final"]
    assert total == pytest.approx(delta_final + vega_final + curvature_final, abs=1e-2)
