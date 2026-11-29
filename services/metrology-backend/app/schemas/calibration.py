from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class InstrumentCreate(BaseModel):
    unit_code: str = Field(..., examples=["QC-I-104"])
    name: str = Field(..., examples=["Shimadzu HPLC2 LC-2050C"])
    category: str = Field(..., examples=["HPLC"])
    manufacturer: str = Field(..., examples=["Shimadzu Corporation (Japan)"])
    model: str = Field(..., examples=["LC-2050C / SPD-M40"])
    serial_number: str = Field(..., examples=["L22976302572"])
    lab_branch: str = Field(default="ADEN_NQCL")
    protocol_code: str = Field(..., examples=["SHIMADZU-LC2050C-UV-CAL"])


class InstrumentOut(InstrumentCreate):
    id: int
    status: str
    last_calibrated_at: Optional[datetime] = None
    next_due_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class QADecisionRequest(BaseModel):
    qa_approved: bool
    active_limit_expr: Optional[str] = None
    operator: Optional[str] = None
    min_val: Optional[float] = None
    max_val: Optional[float] = None


class CalibrationExecuteRequest(BaseModel):
    instrument_code: str
    protocol_code: str
    test_code: str
    inputs: Dict[str, Any]
    include_uncertainty: bool = True
    type_b_components: Optional[List[Dict[str, Any]]] = None


class CalibrationRunOut(BaseModel):
    id: int
    run_number: str
    instrument_code: str
    protocol_code: str
    test_code: str
    overall_verdict: str
    computed_metrics_json: Dict[str, Any]
    uncertainty_budget_json: Optional[Dict[str, Any]] = None
    raw_evidence_sha256: Optional[str] = None
    signature_status: str
    executed_by: str
    executed_at: datetime

    class Config:
        from_attributes = True
