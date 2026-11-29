import numpy as np
from app.engines.chromatography_engine import (
    analyze_chromatogram_suitability,
    evaluate_flow_rate,
    evaluate_gradient_accuracy,
    evaluate_uv_linearity,
)
from app.engines.metrology_gum_engine import (
    compute_gum_uncertainty,
    evaluate_analytical_balance,
    evaluate_dissolution_tester,
    evaluate_polarimeter,
)
from app.core.security import compute_audit_hash


def test_hplc_flow_rate_accuracy_matches_shimadzu_report():
    readings = [0.994, 0.993, 0.995, 0.993, 0.992, 0.992, 0.990, 0.990, 0.991, 0.991]
    res = evaluate_flow_rate(set_flow=1.000, readings=readings)
    assert res["verdict"] == "PASS"
    assert abs(res["mean_flow_ml_min"] - 0.9921) < 0.001
    assert res["rsd_pct"] < 0.2


def test_hplc_gradient_accuracy():
    res = evaluate_gradient_accuracy(
        set_pct_b=[0.0, 10.0, 50.0, 90.0, 100.0],
        responses=[0.0, 102643.0, 509556.0, 915015.0, 1016322.0],
    )
    assert res["verdict"] == "PASS"
    assert res["r_squared"] >= 0.9999
    assert res["max_deviation_pct"] <= 0.2


def test_hplc_uv_linearity():
    res = evaluate_uv_linearity(
        nominal_responses=[0.0, 0.2190, 0.4540, 0.6640, 0.8880],
        measured_responses=[0.0, 0.2350, 0.4860, 0.7260, 0.9610],
    )
    assert res["verdict"] == "PASS"
    assert res["r_squared"] >= 0.999


def test_chromatogram_system_suitability_usp_621():
    t = np.linspace(0, 10, 2000)
    peak1 = 120.0 * np.exp(-0.5 * ((t - 4.5) / 0.12) ** 2)
    peak2 = 250.0 * np.exp(-0.5 * ((t - 6.8) / 0.14) ** 2)
    noise = np.random.default_rng(7).normal(0, 0.05, size=len(t))
    sig = peak1 + peak2 + noise

    res = analyze_chromatogram_suitability(t.tolist(), sig.tolist())
    assert res["verdict"] == "PASS"
    assert res["peaks_detected"] == 2
    assert res["sn_ratio"] > 100
    assert res["plate_n"] > 2000
    assert res["rs"] > 2.0


def test_analytical_balance_and_gum_uncertainty():
    bal = evaluate_analytical_balance(
        span_weight=200.0,
        span_displayed=200.0,
        repeatability_weights=[200.0000, 200.0000, 199.9999, 199.9999, 199.9999, 200.0000],
        eccentricity_positions={"Center": 200.0, "C1": 200.0, "C2": 199.9999, "C3": 199.9999, "C4": 200.0},
        eccentricity_test_weight=200.0,
        linearity_nominal=[0, 50, 100, 150, 200],
        linearity_displayed=[0.0, 50.0, 99.9999, 150.0, 200.0],
    )
    assert bal["verdict"] == "PASS"

    gum = compute_gum_uncertainty(
        readings=[200.0000, 200.0000, 199.9999, 199.9999, 199.9999, 200.0000],
        type_b_components=[{"name": "Reference Weight F1 Cert", "value": 0.00005, "distribution": "normal"}],
        tolerance_limit=0.0004,
    )
    assert gum["expanded_uncertainty_U"] > 0
    assert gum["tur_compliant"] is True


def test_polarimeter_and_dissolution():
    pol = evaluate_polarimeter(
        optical_rotation_deg=26.74,
        tube_length_dm=2.0,
        concentration_g_100ml=20.0204,
        repeatability_readings=[26.74, 26.76, 26.74, 26.75, 26.74],
        linearity_conc=[0, 10.0185, 20.0204, 30.0132, 40.0077],
        linearity_rot=[0, 13.29, 26.74, 39.91, 53.25],
    )
    assert pol["verdict"] == "PASS"
    assert abs(pol["specific_rotation_deg"] - 66.78) < 0.02

    diss = evaluate_dissolution_tester(
        vessel_temps=[37.2, 37.1, 37.2, 37.3, 37.3, 37.2],
        set_rpm=100.0,
        actual_rpm=100.5,
        wobble_readings_mm=[0.0, 0.05, 0.0, 0.02, 0.0, 0.0],
    )
    assert diss["verdict"] == "PASS"


def test_audit_hash_chain_determinism():
    h1 = compute_audit_hash("0" * 64, "2026-11-29T12:00:00Z", "salah", "RUN", "CAL-001", {"verdict": "PASS"})
    h2 = compute_audit_hash("0" * 64, "2026-11-29T12:00:00Z", "salah", "RUN", "CAL-001", {"verdict": "PASS"})
    assert len(h1) == 64
    assert h1 == h2
