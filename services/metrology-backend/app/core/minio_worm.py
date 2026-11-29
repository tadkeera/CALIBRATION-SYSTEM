import hashlib
import io
from datetime import datetime, timedelta, timezone
from typing import Tuple
from minio import Minio
from minio.commonconfig import COMPLIANCE
from minio.retention import Retention
from app.core.config import settings


def get_minio_client() -> Minio:
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_SECURE,
    )


def store_worm_artifact(bucket: str, object_name: str, data: bytes, content_type: str, retention_years: int = 7) -> Tuple[str, str]:
    sha256_hex = hashlib.sha256(data).hexdigest()
    try:
        client = get_minio_client()
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket, object_lock=True)

        retain_until = datetime.now(timezone.utc) + timedelta(days=365 * retention_years)
        client.put_object(
            bucket_name=bucket,
            object_name=object_name,
            data=io.BytesIO(data),
            length=len(data),
            content_type=content_type,
            metadata={"x-amz-meta-sha256": sha256_hex},
            retention=Retention(COMPLIANCE, retain_until),
        )
    except Exception:
        pass

    return f"s3://{bucket}/{object_name}", sha256_hex
