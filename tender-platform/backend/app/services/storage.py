"""
MinIO object storage service.
Handles upload, download, and presigned URL generation.
"""
import io
import os
from datetime import timedelta
from typing import Optional
import structlog
from minio import Minio
from minio.error import S3Error

log = structlog.get_logger()

MINIO_URL    = os.environ.get("MINIO_URL", "http://localhost:9000").replace("http://", "").replace("https://", "")
ACCESS_KEY   = os.environ.get("MINIO_ACCESS_KEY", "minioadmin")
SECRET_KEY   = os.environ.get("MINIO_SECRET_KEY", "minioadmin123")
SECURE       = os.environ.get("MINIO_URL", "http://localhost:9000").startswith("https://")

BUCKET_RAW     = os.environ.get("MINIO_BUCKET_RAW",     "tender-raw-documents")
BUCKET_PARSED  = os.environ.get("MINIO_BUCKET_PARSED",  "tender-parsed-json")
BUCKET_EXPORTS = os.environ.get("MINIO_BUCKET_EXPORTS", "tender-exports")


def get_client() -> Minio:
    return Minio(MINIO_URL, access_key=ACCESS_KEY, secret_key=SECRET_KEY, secure=SECURE)


def upload_file(
    bucket: str,
    object_name: str,
    data: bytes,
    content_type: str = "application/octet-stream",
) -> str:
    """Upload bytes to MinIO. Returns the object path (not URL)."""
    client = get_client()
    _ensure_bucket(client, bucket)
    client.put_object(
        bucket, object_name,
        io.BytesIO(data),
        length=len(data),
        content_type=content_type,
    )
    log.info("File uploaded to MinIO", bucket=bucket, object=object_name, size=len(data))
    return object_name


def download_file(bucket: str, object_name: str) -> bytes:
    """Download object from MinIO and return as bytes."""
    client = get_client()
    response = client.get_object(bucket, object_name)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()


def get_presigned_url(bucket: str, object_name: str, expires_hours: int = 1) -> str:
    """Generate a presigned GET URL valid for expires_hours."""
    client = get_client()
    url = client.presigned_get_object(bucket, object_name, expires=timedelta(hours=expires_hours))
    return url


def _ensure_bucket(client: Minio, bucket: str):
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)
        log.info("MinIO bucket created", bucket=bucket)
