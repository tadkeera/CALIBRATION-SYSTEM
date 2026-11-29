from datetime import datetime, timezone
from typing import Any, Dict, Optional
from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.core.config import settings

USE_PG_SCHEMAS = settings.GAUGE_DATABASE_URL.startswith("postgresql")


def _schema_args(schema_name: str) -> Dict[str, Any]:
    return {"schema": schema_name} if USE_PG_SCHEMAS else {}


class Instrument(Base):
    __tablename__ = "instruments"
    __table_args__ = _schema_args("gauge_core")

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    unit_code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    category: Mapped[str] = mapped_column(String(64))
    manufacturer: Mapped[str] = mapped_column(String(128))
    model: Mapped[str] = mapped_column(String(128))
    serial_number: Mapped[str] = mapped_column(String(128))
    lab_branch: Mapped[str] = mapped_column(String(64), default="ADEN_NQCL")
    protocol_code: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="CALIBRATED")
    last_calibrated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    next_due_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class AcceptanceLimitRule(Base):
    __tablename__ = "acceptance_limit_rules"
    __table_args__ = _schema_args("gauge_core")

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    protocol_code: Mapped[str] = mapped_column(String(64), index=True)
    test_code: Mapped[str] = mapped_column(String(32), index=True)
    metric_name: Mapped[str] = mapped_column(String(64))
    source_s1_vendor: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    source_s2_usp: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    source_s3_iso: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    source_s4_sop: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    active_limit_expr: Mapped[str] = mapped_column(String(64))
    operator: Mapped[str] = mapped_column(String(16))
    min_val: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_val: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(32), default="")
    qa_approved: Mapped[bool] = mapped_column(Boolean, default=True)
    approved_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class CalibrationRun(Base):
    __tablename__ = "calibration_runs"
    __table_args__ = _schema_args("metrology_calc")

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_number: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    instrument_code: Mapped[str] = mapped_column(String(64), index=True)
    protocol_code: Mapped[str] = mapped_column(String(64))
    test_code: Mapped[str] = mapped_column(String(32))
    overall_verdict: Mapped[str] = mapped_column(String(16))
    raw_inputs_json: Mapped[Dict[str, Any]] = mapped_column(JSON)
    computed_metrics_json: Mapped[Dict[str, Any]] = mapped_column(JSON)
    uncertainty_budget_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    raw_evidence_uri: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_evidence_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    certificate_pdf_uri: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    documenso_envelope_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    signature_status: Mapped[str] = mapped_column(String(32), default="PENDING_VALIDATION")
    executed_by: Mapped[str] = mapped_column(String(128))
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ComplianceAuditLog(Base):
    __tablename__ = "compliance_audit_log"
    __table_args__ = _schema_args("audit_vault")

    seq_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    actor_id: Mapped[str] = mapped_column(String(128))
    actor_role: Mapped[str] = mapped_column(String(64))
    service_source: Mapped[str] = mapped_column(String(64))
    action_type: Mapped[str] = mapped_column(String(64))
    entity_ref: Mapped[str] = mapped_column(String(128))
    payload_json: Mapped[Dict[str, Any]] = mapped_column(JSON)
    prev_hash: Mapped[str] = mapped_column(String(64))
    record_hash: Mapped[str] = mapped_column(String(64))
