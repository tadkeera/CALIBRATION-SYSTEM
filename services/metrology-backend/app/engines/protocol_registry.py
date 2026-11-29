from typing import Any, Dict, List

PROTOCOL_CATALOG: Dict[str, Dict[str, Any]] = {
    "SHIMADZU-LC2050C-UV-CAL": {
        "protocol_code": "SHIMADZU-LC2050C-UV-CAL",
        "title": "HPLC OQ/PQ Qualification Protocol (USP <1058>, <621>, <857> & Shimadzu iOQ)",
        "category": "HPLC",
        "tests": [
            {"code": "T01", "name": "Automatic Validation (GRAD mode)", "module": "AUTO", "limits": "Shimadzu Integrity Guide Ch.2"},
            {"code": "T02", "name": "Pump Flow Rate Accuracy", "module": "PUMP", "limits": "Dev <= 3.0%, RSD <= 2.0%"},
            {"code": "T03", "name": "Pressure Pulsation & Pressure Limiter", "module": "PUMP", "limits": "Pulsation <= 0.2 MPa"},
            {"code": "T04", "name": "Gradient Proportioning Valve Accuracy", "module": "PUMP", "limits": "Dev <= 2.0%, R^2 >= 0.999"},
            {"code": "T05", "name": "Injection Volume Accuracy (Gravimetric)", "module": "AUTOSAMPLER", "limits": "50 uL x 10, +/- 1.3%"},
            {"code": "T06", "name": "Injection Linearity & Loop Precision", "module": "AUTOSAMPLER", "limits": "R^2 >= 0.9990, RSD <= 1.0%"},
            {"code": "T07", "name": "Sample Cooler Temperature Accuracy", "module": "AUTOSAMPLER", "limits": "4 C +/- 3.0 C"},
            {"code": "T08", "name": "Column Oven Temperature & Gas Sensor", "module": "OVEN", "limits": "+/- 2.0 C, Stability <= 0.2 C"},
            {"code": "T09", "name": "D2 Lamp Energy, Hours & Wavelength Accuracy", "module": "DETECTOR", "limits": ">= 400 mV, Dev <= 1 nm"},
            {"code": "T10", "name": "Absorbance Accuracy & Detector Linearity", "module": "DETECTOR", "limits": "R^2 >= 0.9990, Dev <= 2%"},
            {"code": "T11", "name": "UV Baseline Noise & Drift", "module": "DETECTOR", "limits": "Noise <= 0.02 mAU, Drift <= 0.6 mAU/h"},
            {"code": "T12", "name": "System Repeatability & Carryover", "module": "SYSTEM", "limits": "RT RSD <= 0.5%, Area RSD <= 1%, Carryover <= 0.01%"},
            {"code": "T13", "name": "Leak Sensors & System Adjustment", "module": "SYSTEM", "limits": "Functional"},
            {"code": "T14", "name": "Wavelength Accuracy & Repeatability - UV (USP <857>)", "module": "DETECTOR", "limits": "<= 1 nm, SD <= 0.5 nm"},
            {"code": "T15", "name": "Wavelength Accuracy & Repeatability - Vis (USP <857>)", "module": "DETECTOR", "limits": "<= 2 nm, SD <= 0.5 nm"},
            {"code": "T16", "name": "Absorbance Accuracy (< 1.0 AU) - USP <857>", "module": "DETECTOR", "limits": "<= 0.01 AU, SD <= 0.005 AU"},
            {"code": "T17", "name": "Absorbance Accuracy (> 1.0 AU) - USP <857>", "module": "DETECTOR", "limits": "<= 1%, SD <= 0.5%"},
            {"code": "T18", "name": "Stray Light Limit (USP <857>)", "module": "DETECTOR", "limits": "<= 0.01"},
            {"code": "T19", "name": "Spectral Resolution (USP <857>)", "module": "DETECTOR", "limits": ">= 1.3"},
            {"code": "T20", "name": "Chromatographic System Suitability (USP <621>)", "module": "SYSTEM", "limits": "S/N >= 10, Asymmetry <= 1.8, Plates >= 2000, Rs >= 2.0"},
        ],
    },
    "QC-105D-BALANCE": {
        "protocol_code": "QC-105D-BALANCE",
        "title": "Analytical Balance & Moisture Analyzer Qualification (SOP QC-105D / QC-020D)",
        "category": "BALANCE",
        "tests": [
            {"code": "B01", "name": "Span Calibration Test", "module": "WEIGHING", "limits": "Dev <= +/- 0.0004 g"},
            {"code": "B02", "name": "Reproducibility Test (6 Weighings)", "module": "WEIGHING", "limits": "SD <= 0.0004 g"},
            {"code": "B03", "name": "Off-Center Load (Eccentricity) Test", "module": "WEIGHING", "limits": "Center + 4 Corners <= +/- 0.0004 g"},
            {"code": "B04", "name": "5-Point Linearity Test", "module": "WEIGHING", "limits": "R^2 >= 0.9999, Dev <= +/- 0.0004 g"},
        ],
    },
    "QC-032D-POLARIMETER": {
        "protocol_code": "QC-032D-POLARIMETER",
        "title": "Polarimeter Validation Protocol (SOP QC-032D)",
        "category": "POLARIMETER",
        "tests": [
            {"code": "P01", "name": "Specific Optical Rotation Accuracy", "module": "OPTICAL", "limits": "+66.3 to +67.0 deg"},
            {"code": "P02", "name": "Optical Rotation Repeatability", "module": "OPTICAL", "limits": "Spread <= +/- 0.05 deg"},
            {"code": "P03", "name": "Concentration vs Optical Rotation Linearity", "module": "OPTICAL", "limits": "Correlation r >= 0.99"},
        ],
    },
    "QC-011D-DISSOLUTION": {
        "protocol_code": "QC-011D-DISSOLUTION",
        "title": "Dissolution & Disintegration Tester Qualification (SOP QC-011D / QC-012C)",
        "category": "DISSOLUTION",
        "tests": [
            {"code": "D01", "name": "6-Vessel & Water Bath Temperature Uniformity", "module": "THERMAL", "limits": "36.5 to 37.5 C"},
            {"code": "D02", "name": "Stirring Speed Accuracy (25-200 rpm)", "module": "MECHANICAL", "limits": "Set RPM +/- 4%"},
            {"code": "D03", "name": "Basket & Paddle Shaft Wobble Test", "module": "MECHANICAL", "limits": "0.00 to 0.35 mm"},
        ],
    },
}

DEFAULT_ACCEPTANCE_MATRIX: List[Dict[str, Any]] = [
    {"protocol_code": "SHIMADZU-LC2050C-UV-CAL", "test_code": "T02", "metric_name": "flow_dev_pct", "source_s1_vendor": "<= 2.0%", "source_s2_usp": "<= 2.5%", "source_s3_iso": "<= 1.0%", "source_s4_sop": "<= 3.0%", "active_limit_expr": "<= 3.0%", "operator": "lte", "max_val": 3.0, "unit": "%"},
    {"protocol_code": "SHIMADZU-LC2050C-UV-CAL", "test_code": "T02", "metric_name": "flow_rsd_pct", "source_s1_vendor": "<= 1.0%", "source_s2_usp": "<= 1.0%", "source_s3_iso": "<= 1.0%", "source_s4_sop": "<= 2.0%", "active_limit_expr": "<= 2.0%", "operator": "lte", "max_val": 2.0, "unit": "%"},
    {"protocol_code": "SHIMADZU-LC2050C-UV-CAL", "test_code": "T04", "metric_name": "gradient_dev_pct", "source_s1_vendor": "<= 2.0%", "source_s2_usp": "<= 2.0%", "source_s3_iso": "<= 0.5%", "source_s4_sop": "<= 2.0%", "active_limit_expr": "<= 2.0%", "operator": "lte", "max_val": 2.0, "unit": "%"},
    {"protocol_code": "SHIMADZU-LC2050C-UV-CAL", "test_code": "T10", "metric_name": "uv_r_squared", "source_s1_vendor": ">= 0.9990", "source_s2_usp": ">= 0.9990", "source_s3_iso": ">= 0.9995", "source_s4_sop": ">= 0.9990", "active_limit_expr": ">= 0.9990", "operator": "gte", "min_val": 0.9990, "unit": ""},
    {"protocol_code": "SHIMADZU-LC2050C-UV-CAL", "test_code": "T20", "metric_name": "sn_ratio", "source_s1_vendor": ">= 10", "source_s2_usp": ">= 10", "source_s3_iso": ">= 10", "source_s4_sop": ">= 10", "active_limit_expr": ">= 10", "operator": "gte", "min_val": 10.0, "unit": ""},
    {"protocol_code": "SHIMADZU-LC2050C-UV-CAL", "test_code": "T20", "metric_name": "asymmetry_factor", "source_s1_vendor": "<= 1.8", "source_s2_usp": "<= 1.8", "source_s3_iso": "<= 1.5", "source_s4_sop": "<= 1.8", "active_limit_expr": "<= 1.8", "operator": "lte", "max_val": 1.8, "unit": ""},
    {"protocol_code": "SHIMADZU-LC2050C-UV-CAL", "test_code": "T20", "metric_name": "plate_n", "source_s1_vendor": ">= 2000", "source_s2_usp": ">= 2000", "source_s3_iso": ">= 2500", "source_s4_sop": ">= 2000", "active_limit_expr": ">= 2000", "operator": "gte", "min_val": 2000.0, "unit": "plates"},
    {"protocol_code": "SHIMADZU-LC2050C-UV-CAL", "test_code": "T20", "metric_name": "rs", "source_s1_vendor": ">= 2.0", "source_s2_usp": ">= 2.0", "source_s3_iso": ">= 2.0", "source_s4_sop": ">= 2.0", "active_limit_expr": ">= 2.0", "operator": "gte", "min_val": 2.0, "unit": ""},
]
