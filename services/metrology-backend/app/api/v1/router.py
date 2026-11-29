from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
import uuid
import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_gauge_db, get_metro_db
from app.core.minio_worm import store_worm_artifact
from app.core.security import get_current_actor, record_audit_event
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
from app.engines.protocol_registry import DEFAULT_ACCEPTANCE_MATRIX, PROTOCOL_CATALOG
from app.models.domain import AcceptanceLimitRule, CalibrationRun, ComplianceAuditLog, Instrument
from app.schemas.calibration import (
    CalibrationExecuteRequest,
    CalibrationRunOut,
    InstrumentCreate,
    InstrumentOut,
    QADecisionRequest,
)
from app.services.certificate_generator import dispatch_to_documenso, render_calibration_certificate_pdf

router = APIRouter()


@router.get("/protocols")
async def list_protocols() -> Dict[str, Any]:
    return {"protocols": list(PROTOCOL_CATALOG.values())}


@router.post("/instruments", response_model=InstrumentOut)
async def register_instrument(
    payload: InstrumentCreate,
    gauge_db: AsyncSession = Depends(get_gauge_db),
    metro_db: AsyncSession = Depends(get_metro_db),
    actor: Dict[str, str] = Depends(get_current_actor),
):
    inst = Instrument(**payload.model_dump())
    gauge_db.add(inst)
    await gauge_db.commit()
    await gauge_db.refresh(inst)

    await record_audit_event(
        metro_db,
        actor_id=actor["actor_id"],
        actor_role=actor["actor_role"],
        service_source="core-api",
        action_type="REGISTER_INSTRUMENT",
        entity_ref=inst.unit_code,
        payload=payload.model_dump(),
    )
    return inst


@router.get("/instruments", response_model=List[InstrumentOut])
async def list_instruments(gauge_db: AsyncSession = Depends(get_gauge_db)):
    res = await gauge_db.execute(select(Instrument).order_by(Instrument.id.asc()))
    return list(res.scalars().all())


@router.get("/qa-matrix/{protocol_code}")
async def get_acceptance_limit_matrix(protocol_code: str, gauge_db: AsyncSession = Depends(get_gauge_db)):
    res = await gauge_db.execute(
        select(AcceptanceLimitRule).where(AcceptanceLimitRule.protocol_code == protocol_code)
    )
    rules = list(res.scalars().all())
    if not rules:
        for item in DEFAULT_ACCEPTANCE_MATRIX:
            if item["protocol_code"] == protocol_code:
                rule = AcceptanceLimitRule(**item, qa_approved=True, approved_by="qa.director@sbdma.gov.ye")
                gauge_db.add(rule)
        await gauge_db.commit()
        res = await gauge_db.execute(
            select(AcceptanceLimitRule).where(AcceptanceLimitRule.protocol_code == protocol_code)
        )
        rules = list(res.scalars().all())

    return {
        "protocol_code": protocol_code,
        "limits": [
            {
                "id": r.id,
                "test_code": r.test_code,
                "metric_name": r.metric_name,
                "source_s1_vendor": r.source_s1_vendor,
                "source_s2_usp": r.source_s2_usp,
                "source_s3_iso": r.source_s3_iso,
                "source_s4_sop": r.source_s4_sop,
                "active_limit_expr": r.active_limit_expr,
                "qa_approved": r.qa_approved,
                "approved_by": r.approved_by,
            }
            for r in rules
        ],
    }


@router.patch("/qa-matrix/rules/{rule_id}/decision")
async def update_qa_limit_decision(
    rule_id: int,
    decision: QADecisionRequest,
    gauge_db: AsyncSession = Depends(get_gauge_db),
    metro_db: AsyncSession = Depends(get_metro_db),
    actor: Dict[str, str] = Depends(get_current_actor),
):
    res = await gauge_db.execute(select(AcceptanceLimitRule).where(AcceptanceLimitRule.id == rule_id))
    rule = res.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Acceptance limit rule not found.")

    rule.qa_approved = decision.qa_approved
    if decision.active_limit_expr:
        rule.active_limit_expr = decision.active_limit_expr
    if decision.operator:
        rule.operator = decision.operator
    if decision.min_val is not None:
        rule.min_val = decision.min_val
    if decision.max_val is not None:
        rule.max_val = decision.max_val
    rule.approved_by = actor["actor_id"]
    rule.approved_at = datetime.now(timezone.utc)

    await gauge_db.commit()
    await record_audit_event(
        metro_db,
        actor_id=actor["actor_id"],
        actor_role=actor["actor_role"],
        service_source="core-api",
        action_type="QA_LIMIT_DECISION",
        entity_ref=f"RULE-{rule_id}",
        payload=decision.model_dump(),
    )
    return {"status": "signed", "rule_id": rule_id, "qa_approved": rule.qa_approved}


def _dispatch_calculation(test_code: str, inputs: Dict[str, Any]) -> Dict[str, Any]:
    if test_code == "T02":
        return evaluate_flow_rate(
            set_flow=float(inputs["set_flow"]),
            readings=[float(x) for x in inputs["readings"]],
            dev_limit_pct=float(inputs.get("dev_limit_pct", 3.0)),
            rsd_limit_pct=float(inputs.get("rsd_limit_pct", 2.0)),
        )
    if test_code == "T04":
        return evaluate_gradient_accuracy(
            set_pct_b=[float(x) for x in inputs["set_pct_b"]],
            responses=[float(x) for x in inputs["responses"]],
        )
    if test_code == "T10":
        return evaluate_uv_linearity(
            nominal_responses=[float(x) for x in inputs["nominal_responses"]],
            measured_responses=[float(x) for x in inputs["measured_responses"]],
        )
    if test_code == "T20":
        return analyze_chromatogram_suitability(
            time_min=[float(x) for x in inputs["time_min"]],
            signal_mau=[float(x) for x in inputs["signal_mau"]],
        )
    if test_code in {"B01", "B02", "B03", "B04"}:
        return evaluate_analytical_balance(
            span_weight=float(inputs["span_weight"]),
            span_displayed=float(inputs["span_displayed"]),
            repeatability_weights=[float(x) for x in inputs["repeatability_weights"]],
            eccentricity_positions={k: float(v) for k, v in inputs["eccentricity_positions"].items()},
            eccentricity_test_weight=float(inputs["eccentricity_test_weight"]),
            linearity_nominal=[float(x) for x in inputs["linearity_nominal"]],
            linearity_displayed=[float(x) for x in inputs["linearity_displayed"]],
            tolerance_g=float(inputs.get("tolerance_g", 0.0004)),
            ecc_tolerance_g=float(inputs.get("ecc_tolerance_g", 0.0004)),
        )
    if test_code in {"P01", "P02", "P03"}:
        return evaluate_polarimeter(
            optical_rotation_deg=float(inputs["optical_rotation_deg"]),
            tube_length_dm=float(inputs.get("tube_length_dm", 2.0)),
            concentration_g_100ml=float(inputs["concentration_g_100ml"]),
            repeatability_readings=[float(x) for x in inputs["repeatability_readings"]],
            linearity_conc=[float(x) for x in inputs["linearity_conc"]],
            linearity_rot=[float(x) for x in inputs["linearity_rot"]],
        )
    if test_code in {"D01", "D02", "D03"}:
        return evaluate_dissolution_tester(
            vessel_temps=[float(x) for x in inputs["vessel_temps"]],
            set_rpm=float(inputs["set_rpm"]),
            actual_rpm=float(inputs["actual_rpm"]),
            wobble_readings_mm=[float(x) for x in inputs["wobble_readings_mm"]],
        )
    raise HTTPException(status_code=400, detail=f"Unsupported test_code: {test_code}")


@router.post("/runs/execute", response_model=CalibrationRunOut)
async def execute_calibration_run(
    req: CalibrationExecuteRequest,
    gauge_db: AsyncSession = Depends(get_gauge_db),
    metro_db: AsyncSession = Depends(get_metro_db),
    actor: Dict[str, str] = Depends(get_current_actor),
):
    computed = _dispatch_calculation(req.test_code, req.inputs)

    uncertainty_budget = None
    numeric_series = req.inputs.get("readings") or req.inputs.get("repeatability_weights") or req.inputs.get("repeatability_readings")
    if req.include_uncertainty and numeric_series:
        uncertainty_budget = compute_gum_uncertainty(
            readings=[float(x) for x in numeric_series],
            type_b_components=req.type_b_components,
            tolerance_limit=req.inputs.get("tolerance_g"),
        )

    run_number = f"CAL-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    verdict = computed.get("verdict", "FAIL")

    run = CalibrationRun(
        run_number=run_number,
        instrument_code=req.instrument_code,
        protocol_code=req.protocol_code,
        test_code=req.test_code,
        overall_verdict=verdict,
        raw_inputs_json=req.inputs,
        computed_metrics_json=computed,
        uncertainty_budget_json=uncertainty_budget,
        executed_by=actor["actor_id"],
    )
    metro_db.add(run)
    await metro_db.commit()
    await metro_db.refresh(run)

    inst_res = await gauge_db.execute(select(Instrument).where(Instrument.unit_code == req.instrument_code))
    inst = inst_res.scalar_one_or_none()
    if inst:
        inst.status = "CALIBRATED" if verdict == "PASS" else "OUT_OF_TOLERANCE"
        inst.last_calibrated_at = datetime.now(timezone.utc)
        inst.next_due_at = datetime.now(timezone.utc) + timedelta(days=180)
        await gauge_db.commit()

    await record_audit_event(
        metro_db,
        actor_id=actor["actor_id"],
        actor_role=actor["actor_role"],
        service_source="core-api",
        action_type="EXECUTE_CALIBRATION_RUN",
        entity_ref=run_number,
        payload={"instrument": req.instrument_code, "test_code": req.test_code, "verdict": verdict},
    )
    return run


@router.post("/runs/ingest-chromatogram", response_model=CalibrationRunOut)
async def ingest_raw_chromatogram_and_qualify(
    instrument_code: str = Form(...),
    protocol_code: str = Form(default="SHIMADZU-LC2050C-UV-CAL"),
    test_code: str = Form(default="T20"),
    file: UploadFile = File(...),
    metro_db: AsyncSession = Depends(get_metro_db),
    actor: Dict[str, str] = Depends(get_current_actor),
):
    raw_bytes = await file.read()
    run_number = f"CAL-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    worm_uri, sha256_hex = store_worm_artifact(
        bucket=settings.MINIO_BUCKET_RAW,
        object_name=f"chromatograms/{instrument_code}/{run_number}_{file.filename}",
        data=raw_bytes,
        content_type=file.content_type or "application/octet-stream",
    )

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                f"{settings.OPENCHROM_URL}/parse",
                files={"file": (file.filename or "run.csv", raw_bytes, file.content_type or "text/csv")},
            )
            resp.raise_for_status()
            parsed = resp.json()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"OpenChrom parser service unavailable: {exc}") from exc

    computed = analyze_chromatogram_suitability(parsed["time_min"], parsed["signal_mau"])
    verdict = computed.get("verdict", "FAIL")

    run = CalibrationRun(
        run_number=run_number,
        instrument_code=instrument_code,
        protocol_code=protocol_code,
        test_code=test_code,
        overall_verdict=verdict,
        raw_inputs_json={"filename": file.filename, "points_count": parsed["points_count"]},
        computed_metrics_json=computed,
        raw_evidence_uri=worm_uri,
        raw_evidence_sha256=sha256_hex,
        executed_by=actor["actor_id"],
    )
    metro_db.add(run)
    await metro_db.commit()
    await metro_db.refresh(run)

    await record_audit_event(
        metro_db,
        actor_id=actor["actor_id"],
        actor_role=actor["actor_role"],
        service_source="openchrom-ingestion",
        action_type="INGEST_CHROMATOGRAM_ALCOA",
        entity_ref=run_number,
        payload={"sha256": sha256_hex, "worm_uri": worm_uri, "verdict": verdict},
    )
    return run


@router.get("/runs/{run_number}/certificate.pdf")
async def download_certificate_pdf(
    run_number: str,
    dispatch_signature: bool = False,
    metro_db: AsyncSession = Depends(get_metro_db),
    actor: Dict[str, str] = Depends(get_current_actor),
):
    res = await metro_db.execute(select(CalibrationRun).where(CalibrationRun.run_number == run_number))
    run = res.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Calibration run not found.")

    run_dict = {
        "run_number": run.run_number,
        "instrument_code": run.instrument_code,
        "protocol_code": run.protocol_code,
        "test_code": run.test_code,
        "overall_verdict": run.overall_verdict,
        "computed_metrics_json": run.computed_metrics_json,
        "uncertainty_budget_json": run.uncertainty_budget_json,
        "raw_evidence_sha256": run.raw_evidence_sha256,
        "signature_status": run.signature_status,
        "executed_by": run.executed_by,
        "executed_at": run.executed_at.isoformat(),
    }
    pdf_bytes = render_calibration_certificate_pdf(run_dict)

    if dispatch_signature:
        env_id = await dispatch_to_documenso(run.run_number, pdf_bytes, actor["actor_id"])
        run.documenso_envelope_id = env_id
        run.signature_status = "DISPATCHED_FOR_QA_APPROVAL"
        await metro_db.commit()

    return Response(content=pdf_bytes, media_type="application/pdf")


@router.get("/audit-trail")
async def get_audit_trail(limit: int = 50, metro_db: AsyncSession = Depends(get_metro_db)):
    res = await metro_db.execute(select(ComplianceAuditLog).order_by(ComplianceAuditLog.seq_id.desc()).limit(limit))
    logs = list(res.scalars().all())
    return {
        "entries": [
            {
                "seq_id": l.seq_id,
                "timestamp": l.event_timestamp.isoformat(),
                "actor_id": l.actor_id,
                "action_type": l.action_type,
                "entity_ref": l.entity_ref,
                "prev_hash": l.prev_hash,
                "record_hash": l.record_hash,
            }
            for l in logs
        ]
    }
