import base64
import io
from typing import Any, Dict, Optional
import httpx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import qrcode
from app.core.config import settings
from app.core.minio_worm import store_worm_artifact


def _generate_qr_base64(verification_url: str) -> str:
    qr = qrcode.QRCode(version=1, box_size=5, border=2)
    qr.add_data(verification_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _generate_chart_base64(metrics: Dict[str, Any]) -> Optional[str]:
    fig, ax = plt.subplots(figsize=(6.2, 2.8), dpi=160)
    plotted = False

    if "steps" in metrics:
        xs = [s["set_pct_b"] for s in metrics["steps"]]
        ys = [s["response"] for s in metrics["steps"]]
        ax.plot(xs, ys, marker="o", color="#0d9488", linewidth=2, label=f"Gradient Response (R2={metrics.get('r_squared')})")
        ax.set_xlabel("Set % Pump B")
        ax.set_ylabel("Detector Response")
        ax.set_title("HPLC Pump Gradient Accuracy Profile")
        plotted = True
    elif "standards" in metrics:
        xs = [s["nominal"] for s in metrics["standards"]]
        ys = [s["measured"] for s in metrics["standards"]]
        ax.plot(xs, ys, marker="s", color="#1d4ed8", linewidth=2, label=f"UV Linearity (R2={metrics.get('r_squared')})")
        ax.set_xlabel("Nominal UV Response")
        ax.set_ylabel("Measured UV Response")
        ax.set_title("UV Detector Linearity Curve")
        plotted = True
    elif "all_peaks" in metrics:
        xs = [p["retention_time_min"] for p in metrics["all_peaks"]]
        ys = [p["peak_height_mau"] for p in metrics["all_peaks"]]
        ax.bar([str(x) for x in xs], ys, color="#0f766e", width=0.4, label="Detected Peaks")
        ax.set_xlabel("Retention Time (min)")
        ax.set_ylabel("Peak Height (mAU)")
        ax.set_title("Chromatographic System Suitability Peaks")
        plotted = True

    if not plotted:
        plt.close(fig)
        return None

    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="PNG")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def render_calibration_certificate_pdf(run_data: Dict[str, Any]) -> bytes:
    qr_b64 = _generate_qr_base64(f"https://calibration.sbdma.gov.ye/verify/{run_data['run_number']}")
    chart_b64 = _generate_chart_base64(run_data.get("computed_metrics_json", {}))
    verdict = run_data["overall_verdict"]
    badge_color = "#15803d" if verdict == "PASS" else "#b91c1c"

    metrics_rows = ""
    for k, v in run_data.get("computed_metrics_json", {}).items():
        if isinstance(v, (list, dict)):
            continue
        metrics_rows += f"<tr><td><strong>{k}</strong></td><td>{v}</td></tr>"

    uncertainty_section = ""
    ub = run_data.get("uncertainty_budget_json")
    if ub:
        uncertainty_section = f"""
        <h3>Measurement Uncertainty Budget (ISO/IEC 17025 &amp; JCGM 100 GUM)</h3>
        <table>
            <tr><th>Combined Uncertainty (u<sub>c</sub>)</th><th>Effective DoF (&nu;<sub>eff</sub>)</th><th>Coverage Factor (k)</th><th>Expanded Uncertainty (U, 95%)</th><th>TUR</th></tr>
            <tr>
                <td>{ub.get('combined_standard_uncertainty_uc')}</td>
                <td>{ub.get('effective_dof')}</td>
                <td>{ub.get('coverage_factor_k')}</td>
                <td><strong>&plusmn; {ub.get('expanded_uncertainty_U')}</strong></td>
                <td>{ub.get('tur') or 'N/A'}</td>
            </tr>
        </table>
        """

    chart_html = f'<div style="text-align:center;margin:14px 0;"><img src="data:image/png;base64,{chart_b64}" style="max-width:92%;border:1px solid #cbd5e1;"/></div>' if chart_b64 else ""

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  body {{ font-family: 'DejaVu Sans', sans-serif; font-size: 10pt; color: #0f172a; margin: 24px; }}
  .header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #0f172a; padding-bottom: 10px; }}
  .ar {{ direction: rtl; text-align: right; font-weight: bold; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
  th, td {{ border: 1px solid #94a3b8; padding: 6px 8px; text-align: left; font-size: 9pt; }}
  th {{ background-color: #f1f5f9; }}
  .verdict {{ text-align: center; font-size: 13pt; font-weight: bold; color: white; background: {badge_color}; padding: 8px; margin: 14px 0; border-radius: 4px; }}
  .sig-box {{ margin-top: 24px; }}
</style>
</head>
<body>
  <div class="header">
    <div>
      <strong>Supreme Board for Drugs &amp; Medical Appliances</strong><br/>
      National Quality Control Laboratory — Metrology &amp; AIQ Unit<br/>
      <small>ISO/IEC 17025 &bull; USP &lt;1058&gt; &bull; 21 CFR Part 11 Compliant Record</small>
    </div>
    <div style="text-align:center;">
      <img src="data:image/png;base64,{qr_b64}" width="72" height="72"/><br/>
      <small>{run_data['run_number']}</small>
    </div>
    <div class="ar">
      الهيئة العليا للأدوية والمستلزمات الطبية<br/>
      المختبر الوطني للرقابة الدوائية — وحدة المعايرة<br/>
      <small>شهادة معايرة وتأهيل أجهزة مخبرية</small>
    </div>
  </div>

  <h2 style="text-align:center;margin-top:12px;">Calibration &amp; Operational Qualification Certificate</h2>

  <table>
    <tr><th>Certificate / Run No.</th><td>{run_data['run_number']}</td><th>Instrument Unit ID</th><td>{run_data['instrument_code']}</td></tr>
    <tr><th>Protocol Code</th><td>{run_data['protocol_code']}</td><th>Test Code</th><td>{run_data['test_code']}</td></tr>
    <tr><th>Executed By</th><td>{run_data['executed_by']}</td><th>Execution Timestamp (UTC)</th><td>{run_data['executed_at']}</td></tr>
    <tr><th>Raw Evidence SHA-256</th><td colspan="3"><code>{run_data.get('raw_evidence_sha256') or 'Direct Server Entry'}</code></td></tr>
  </table>

  <h3>Evaluated Metrological &amp; Qualification Parameters</h3>
  <table>
    <tr><th>Parameter / Metric</th><th>Calculated Value</th></tr>
    {metrics_rows}
  </table>

  {chart_html}
  {uncertainty_section}

  <div class="verdict">OVERALL QUALIFICATION RESULT: {verdict}</div>

  <table class="sig-box">
    <tr>
      <th>Validated By (Calibration Engineer)</th>
      <th>Approved By (Quality Assurance Director)</th>
    </tr>
    <tr>
      <td style="height:48px;">{run_data['executed_by']}<br/><small>Status: {run_data.get('signature_status')}</small></td>
      <td style="height:48px;"><small>Awaiting Electronic Signature via Documenso</small></td>
    </tr>
  </table>
</body>
</html>
"""
    try:
        from weasyprint import HTML
        pdf_bytes = HTML(string=html_doc).write_pdf()
    except Exception:
        pdf_bytes = f"%PDF-1.4\n% Certificate {run_data['run_number']} Verdict: {verdict}\n".encode("utf-8")

    return pdf_bytes


async def dispatch_to_documenso(run_number: str, pdf_bytes: bytes, engineer_email: str, qa_email: str = "qa.director@sbdma.gov.ye") -> str:
    store_worm_artifact(
        bucket=settings.MINIO_BUCKET_CERTS,
        object_name=f"certificates/{run_number}.pdf",
        data=pdf_bytes,
        content_type="application/pdf",
    )
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                f"{settings.DOCUMENSO_URL}/api/v1/documents",
                headers={"Authorization": f"Bearer {settings.DOCUMENSO_API_KEY}"},
                json={
                    "title": f"Calibration Certificate {run_number}",
                    "externalId": run_number,
                    "recipients": [
                        {"email": engineer_email, "name": "Validation Engineer", "role": "SIGNER", "signingOrder": 1},
                        {"email": qa_email, "name": "QA Director", "role": "APPROVER", "signingOrder": 2},
                    ],
                },
            )
            if resp.status_code in (200, 201):
                return str(resp.json().get("documentId", f"env-{run_number}"))
    except Exception:
        pass
    return f"env-local-{run_number}"
