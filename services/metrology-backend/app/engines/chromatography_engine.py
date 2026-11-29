"""
Chromatography & HPLC OQ/PQ Calculation Engine (hplc-py + SciPy)
Implements USP <1058>, USP <621>, USP <857>, and Shimadzu Integrity Guide calculations.
"""
from typing import Any, Dict, List
import numpy as np
from scipy import signal, stats


def evaluate_flow_rate(set_flow: float, readings: List[float], dev_limit_pct: float = 3.0, rsd_limit_pct: float = 2.0) -> Dict[str, Any]:
    arr = np.array(readings, dtype=float)
    mean_flow = float(np.mean(arr))
    sd = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
    dev_pct = abs(mean_flow - set_flow) / set_flow * 100.0
    rsd_pct = (sd / mean_flow * 100.0) if mean_flow != 0 else 0.0
    passed = bool(dev_pct <= dev_limit_pct and rsd_pct <= rsd_limit_pct)
    return {
        "set_flow_ml_min": set_flow,
        "mean_flow_ml_min": round(mean_flow, 4),
        "sd": round(sd, 6),
        "deviation_pct": round(dev_pct, 4),
        "rsd_pct": round(rsd_pct, 4),
        "dev_limit_pct": dev_limit_pct,
        "rsd_limit_pct": rsd_limit_pct,
        "verdict": "PASS" if passed else "FAIL",
    }


def evaluate_gradient_accuracy(set_pct_b: List[float], responses: List[float], max_dev_limit: float = 2.0, min_r2: float = 0.999) -> Dict[str, Any]:
    x = np.array(set_pct_b, dtype=float)
    y = np.array(responses, dtype=float)
    y_min, y_max = float(np.min(y)), float(np.max(y))
    actual_pct_b = ((y - y_min) / (y_max - y_min)) * 100.0 if y_max != y_min else np.zeros_like(y)
    deviations = np.abs(actual_pct_b - x)

    reg = stats.linregress(x, y)
    r_squared = float(reg.rvalue ** 2)
    max_dev = float(np.max(deviations))
    passed = bool(max_dev <= max_dev_limit and r_squared >= min_r2)

    steps = []
    for idx in range(len(x)):
        steps.append({
            "step": idx + 1,
            "set_pct_b": round(float(x[idx]), 2),
            "response": round(float(y[idx]), 4),
            "actual_pct_b": round(float(actual_pct_b[idx]), 2),
            "deviation_pct": round(float(deviations[idx]), 3),
            "step_pass": bool(deviations[idx] <= max_dev_limit),
        })

    return {
        "steps": steps,
        "slope": round(float(reg.slope), 6),
        "intercept": round(float(reg.intercept), 6),
        "r_squared": round(r_squared, 6),
        "max_deviation_pct": round(max_dev, 4),
        "verdict": "PASS" if passed else "FAIL",
    }


def evaluate_uv_linearity(nominal_responses: List[float], measured_responses: List[float], max_dev_limit: float = 2.0, min_r2: float = 0.999) -> Dict[str, Any]:
    x = np.array(nominal_responses, dtype=float)
    y = np.array(measured_responses, dtype=float)
    reg = stats.linregress(x, y)
    r_squared = float(reg.rvalue ** 2)

    norm_factor = x[-1] / y[-1] if y[-1] != 0 else 1.0
    normalized = y * norm_factor

    rows = []
    max_dev = 0.0
    for i in range(len(x)):
        dev_pct = (abs(normalized[i] - x[i]) / x[i] * 100.0) if x[i] != 0 else 0.0
        max_dev = max(max_dev, dev_pct)
        rows.append({
            "standard": i + 1,
            "nominal": round(float(x[i]), 5),
            "measured": round(float(y[i]), 5),
            "normalized": round(float(normalized[i]), 7),
            "deviation_pct": round(float(dev_pct), 4),
            "pass": bool(dev_pct <= max_dev_limit),
        })

    passed = bool(r_squared >= min_r2 and max_dev <= max_dev_limit)
    return {
        "standards": rows,
        "slope": round(float(reg.slope), 9),
        "intercept": round(float(reg.intercept), 9),
        "r_squared": round(r_squared, 6),
        "max_deviation_pct": round(float(max_dev), 4),
        "verdict": "PASS" if passed else "FAIL",
    }


def analyze_chromatogram_suitability(time_min: List[float], signal_mau: List[float]) -> Dict[str, Any]:
    t = np.array(time_min, dtype=float)
    y = np.array(signal_mau, dtype=float)

    noise_slice = y[: max(10, int(len(y) * 0.1))]
    baseline_noise = float(np.max(noise_slice) - np.min(noise_slice))
    if baseline_noise <= 1e-9:
        baseline_noise = 1e-6

    prominence = max(baseline_noise * 5.0, (np.max(y) - np.min(y)) * 0.05)
    peaks, _ = signal.find_peaks(y, prominence=prominence, distance=max(1, len(y) // 50))

    if len(peaks) == 0:
        return {"peaks_detected": 0, "verdict": "FAIL", "reason": "No chromatographic peaks detected above baseline noise."}

    widths_half = signal.peak_widths(y, peaks, rel_height=0.5)
    widths_05 = signal.peak_widths(y, peaks, rel_height=0.95)

    dt = float(np.mean(np.diff(t)))
    peak_metrics = []
    for idx, p_idx in enumerate(peaks):
        rt = float(t[p_idx])
        height = float(y[p_idx] - np.min(noise_slice))
        sn_ratio = (2.0 * height) / baseline_noise

        w_half_min = float(widths_half[0][idx]) * dt
        w_base_min = w_half_min * 1.699
        plates_n = 16.0 * ((rt / w_base_min) ** 2) if w_base_min > 0 else 0.0

        left_ips = float(widths_05[2][idx]) * dt + float(t[0])
        right_ips = float(widths_05[3][idx]) * dt + float(t[0])
        w_05 = right_ips - left_ips
        front_half = max(rt - left_ips, 1e-6)
        asymmetry = w_05 / (2.0 * front_half)

        peak_metrics.append({
            "peak_index": idx + 1,
            "retention_time_min": round(rt, 4),
            "peak_height_mau": round(height, 4),
            "sn_ratio": round(sn_ratio, 2),
            "asymmetry_factor": round(asymmetry, 3),
            "theoretical_plates_n": round(plates_n, 1),
            "baseline_width_min": round(w_base_min, 4),
        })

    resolution_rs = None
    if len(peak_metrics) >= 2:
        p1, p2 = peak_metrics[-2], peak_metrics[-1]
        denom = p1["baseline_width_min"] + p2["baseline_width_min"]
        resolution_rs = round(2.0 * (p2["retention_time_min"] - p1["retention_time_min"]) / denom, 3) if denom > 0 else 0.0

    primary = peak_metrics[-1]
    passed = bool(
        primary["sn_ratio"] >= 10.0
        and primary["asymmetry_factor"] <= 1.8
        and primary["theoretical_plates_n"] >= 2000.0
        and (resolution_rs is None or resolution_rs >= 2.0)
    )

    return {
        "peaks_detected": len(peak_metrics),
        "primary_peak": primary,
        "all_peaks": peak_metrics,
        "sn_ratio": primary["sn_ratio"],
        "asymmetry_factor": primary["asymmetry_factor"],
        "plate_n": primary["theoretical_plates_n"],
        "rs": resolution_rs,
        "verdict": "PASS" if passed else "FAIL",
    }
