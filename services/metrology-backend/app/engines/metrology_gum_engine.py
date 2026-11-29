"""
ISO/IEC 17025 & GUM (JCGM 100 / JCGM 101) Measurement Uncertainty & General Lab Instrument Engine
"""
from typing import Any, Dict, List, Optional
import numpy as np
from scipy import stats


def compute_gum_uncertainty(
    readings: List[float],
    type_b_components: Optional[List[Dict[str, Any]]] = None,
    tolerance_limit: Optional[float] = None,
    mc_iterations: int = 10000,
) -> Dict[str, Any]:
    arr = np.array(readings, dtype=float)
    n = len(arr)
    mean_val = float(np.mean(arr))
    sd = float(np.std(arr, ddof=1)) if n > 1 else 0.0
    u_type_a = sd / np.sqrt(n) if n > 0 else 0.0
    dof_a = max(n - 1, 1)

    components = [
        {"source": "Type A — Repeatability", "u_std": round(u_type_a, 7), "dof": dof_a, "distribution": "normal"}
    ]
    sum_u2 = u_type_a ** 2
    welch_denom = (u_type_a ** 4) / dof_a if u_type_a > 0 else 0.0

    for comp in type_b_components or []:
        half_width = float(comp.get("value", 0.0))
        dist = comp.get("distribution", "rectangular").lower()
        dof_b = float(comp.get("dof", 50.0))
        if dist == "rectangular":
            u_b = half_width / np.sqrt(3.0)
        elif dist == "triangular":
            u_b = half_width / np.sqrt(6.0)
        else:
            u_b = half_width / 2.0

        sum_u2 += u_b ** 2
        if u_b > 0:
            welch_denom += (u_b ** 4) / dof_b
        components.append({
            "source": comp.get("name", "Type B Component"),
            "u_std": round(float(u_b), 7),
            "dof": dof_b,
            "distribution": dist,
        })

    u_combined = float(np.sqrt(sum_u2))
    v_eff = (u_combined ** 4) / welch_denom if welch_denom > 0 else 100.0
    k_factor = float(stats.t.ppf(0.97725, df=max(v_eff, 1.0))) if v_eff < 100 else 2.0
    expanded_u = k_factor * u_combined

    rng = np.random.default_rng(42)
    mc_samples = rng.normal(loc=mean_val, scale=max(u_combined, 1e-12), size=mc_iterations)
    mc_low, mc_high = np.percentile(mc_samples, [2.275, 97.725])
    mc_expanded_u = float((mc_high - mc_low) / 2.0)

    tur = round(tolerance_limit / expanded_u, 2) if (tolerance_limit and expanded_u > 0) else None

    return {
        "mean_value": round(mean_val, 6),
        "combined_standard_uncertainty_uc": round(u_combined, 7),
        "effective_dof": round(float(v_eff), 2),
        "coverage_factor_k": round(k_factor, 4),
        "expanded_uncertainty_U": round(expanded_u, 7),
        "monte_carlo_U_95": round(mc_expanded_u, 7),
        "tur": tur,
        "tur_compliant": bool(tur >= 4.0) if tur is not None else True,
        "budget_components": components,
    }


def evaluate_analytical_balance(
    span_weight: float,
    span_displayed: float,
    repeatability_weights: List[float],
    eccentricity_positions: Dict[str, float],
    eccentricity_test_weight: float,
    linearity_nominal: List[float],
    linearity_displayed: List[float],
    tolerance_g: float = 0.0004,
    ecc_tolerance_g: float = 0.0004,
) -> Dict[str, Any]:
    span_dev = span_displayed - span_weight
    span_pass = abs(span_dev) <= tolerance_g

    rep_arr = np.array(repeatability_weights, dtype=float)
    rep_sd = float(np.std(rep_arr, ddof=1))
    rep_max_dev = float(np.max(np.abs(rep_arr - np.mean(rep_arr))))
    rep_pass = rep_sd <= tolerance_g and rep_max_dev <= tolerance_g

    ecc_devs = {pos: round(val - eccentricity_test_weight, 5) for pos, val in eccentricity_positions.items()}
    ecc_max_dev = max(abs(d) for d in ecc_devs.values())
    ecc_pass = ecc_max_dev <= ecc_tolerance_g

    x = np.array(linearity_nominal, dtype=float)
    y = np.array(linearity_displayed, dtype=float)
    lin_devs = np.abs(y - x)
    reg = stats.linregress(x, y)
    r2 = float(reg.rvalue ** 2)
    lin_pass = bool(np.max(lin_devs) <= tolerance_g and r2 >= 0.9999)

    overall = span_pass and rep_pass and ecc_pass and lin_pass
    return {
        "span_deviation_g": round(span_dev, 5),
        "span_pass": span_pass,
        "repeatability_sd_g": round(rep_sd, 6),
        "repeatability_pass": rep_pass,
        "eccentricity_deviations_g": ecc_devs,
        "eccentricity_max_dev_g": round(ecc_max_dev, 5),
        "eccentricity_pass": ecc_pass,
        "linearity_slope": round(float(reg.slope), 7),
        "linearity_intercept": round(float(reg.intercept), 7),
        "linearity_r2": round(r2, 7),
        "linearity_max_dev_g": round(float(np.max(lin_devs)), 5),
        "linearity_pass": lin_pass,
        "verdict": "PASS" if overall else "FAIL",
    }


def evaluate_polarimeter(
    optical_rotation_deg: float,
    tube_length_dm: float,
    concentration_g_100ml: float,
    repeatability_readings: List[float],
    linearity_conc: List[float],
    linearity_rot: List[float],
    specific_rot_min: float = 66.3,
    specific_rot_max: float = 67.0,
) -> Dict[str, Any]:
    specific_rotation = (100.0 * optical_rotation_deg) / (tube_length_dm * concentration_g_100ml)
    acc_pass = specific_rot_min <= specific_rotation <= specific_rot_max

    rep_arr = np.array(repeatability_readings, dtype=float)
    rep_range = float(np.max(rep_arr) - np.min(rep_arr))
    rep_pass = rep_range <= 0.05

    reg = stats.linregress(np.array(linearity_conc, dtype=float), np.array(linearity_rot, dtype=float))
    corr_r = float(reg.rvalue)
    lin_pass = corr_r >= 0.99

    return {
        "specific_rotation_deg": round(specific_rotation, 4),
        "accuracy_pass": acc_pass,
        "repeatability_spread_deg": round(rep_range, 4),
        "repeatability_pass": rep_pass,
        "slope": round(float(reg.slope), 6),
        "intercept": round(float(reg.intercept), 6),
        "correlation_factor_r": round(corr_r, 8),
        "linearity_pass": lin_pass,
        "verdict": "PASS" if (acc_pass and rep_pass and lin_pass) else "FAIL",
    }


def evaluate_dissolution_tester(
    vessel_temps: List[float],
    set_rpm: float,
    actual_rpm: float,
    wobble_readings_mm: List[float],
) -> Dict[str, Any]:
    temp_pass = all(36.5 <= t <= 37.5 for t in vessel_temps)
    rpm_dev_pct = abs(actual_rpm - set_rpm) / set_rpm * 100.0
    rpm_pass = rpm_dev_pct <= 4.0
    wobble_pass = all(0.0 <= w <= 0.35 for w in wobble_readings_mm)

    return {
        "vessel_temp_min": min(vessel_temps),
        "vessel_temp_max": max(vessel_temps),
        "temp_pass": temp_pass,
        "rpm_deviation_pct": round(rpm_dev_pct, 2),
        "rpm_pass": rpm_pass,
        "max_wobble_mm": max(wobble_readings_mm),
        "wobble_pass": wobble_pass,
        "verdict": "PASS" if (temp_pass and rpm_pass and wobble_pass) else "FAIL",
    }
