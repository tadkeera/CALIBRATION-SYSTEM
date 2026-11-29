import hashlib
import hmac
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from fastapi import Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.domain import ComplianceAuditLog


def compute_audit_hash(prev_hash: str, timestamp_iso: str, actor_id: str, action: str, entity_ref: str, payload: Dict[str, Any]) -> str:
    canonical = json.dumps(
        {
            "prev_hash": prev_hash,
            "timestamp": timestamp_iso,
            "actor_id": actor_id,
            "action": action,
            "entity_ref": entity_ref,
            "payload": payload,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hmac.new(settings.AUDIT_HMAC_SECRET.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


async def record_audit_event(
    db: AsyncSession,
    actor_id: str,
    actor_role: str,
    service_source: str,
    action_type: str,
    entity_ref: str,
    payload: Dict[str, Any],
) -> ComplianceAuditLog:
    stmt = select(ComplianceAuditLog).order_by(ComplianceAuditLog.seq_id.desc()).limit(1)
    result = await db.execute(stmt)
    last_entry = result.scalar_one_or_none()
    prev_hash = last_entry.record_hash if last_entry else "0" * 64

    now = datetime.now(timezone.utc)
    rec_hash = compute_audit_hash(prev_hash, now.isoformat(), actor_id, action_type, entity_ref, payload)

    entry = ComplianceAuditLog(
        event_timestamp=now,
        actor_id=actor_id,
        actor_role=actor_role,
        service_source=service_source,
        action_type=action_type,
        entity_ref=entity_ref,
        payload_json=payload,
        prev_hash=prev_hash,
        record_hash=rec_hash,
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return entry


async def get_current_actor(
    x_actor_id: Optional[str] = Header(default="engineer.salah@sbdma.gov.ye"),
    x_actor_role: Optional[str] = Header(default="lab_engineer"),
) -> Dict[str, str]:
    return {"actor_id": x_actor_id or "system", "actor_role": x_actor_role or "lab_engineer"}
