from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import boto3

from app.kernel.settings import Settings


def _expires_in(expires_at: datetime) -> int:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    now = datetime.now(UTC)
    seconds = int((expires_at - now).total_seconds())
    return max(1, seconds)


class S3StorageAdapter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.bucket = settings.s3_bucket
        self.client = boto3.client(
            "s3",
            region_name=settings.s3_region,
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
        )

    def presign_upload(
        self, *, key: str, content_type: str, size_bytes: int, expires_at: datetime
    ) -> dict[str, Any]:
        expires_in = _expires_in(expires_at)
        # generate_presigned_post expects Conditions/Fields; we constrain key and content type/length.
        post = self.client.generate_presigned_post(
            Bucket=self.bucket,
            Key=key,
            Fields={"Content-Type": content_type},
            Conditions=[
                {"bucket": self.bucket},
                {"key": key},
                {"Content-Type": content_type},
                ["content-length-range", 1, max(1, int(size_bytes))],
            ],
            ExpiresIn=expires_in,
        )
        return {
            "url": post["url"],
            "fields": post["fields"],
            "method": "POST",
            "storage_key": key,
        }

    def presign_download(self, *, key: str, expires_at: datetime) -> str:
        expires_in = _expires_in(expires_at)
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=expires_in,
        )
