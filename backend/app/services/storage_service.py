"""
MinIO 对象存储服务
"""
import json
import io
import uuid
from datetime import datetime
from minio import Minio
from minio.error import S3Error
from app.core.config import settings


class StorageService:
    def __init__(self):
        self.client = Minio(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self.bucket = settings.MINIO_BUCKET
        self._ensure_bucket()

    def _ensure_bucket(self):
        """确保 bucket 存在并设置公开读策略"""
        bucket_exists = self.client.bucket_exists(self.bucket)
        if not bucket_exists:
            self.client.make_bucket(self.bucket)
        # 始终确保公开读策略生效（修复已存在 bucket 的旧策略）
        policy = {
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Principal": {"AWS": ["*"]},
                "Action": ["s3:GetObject"],
                "Resource": [f"arn:aws:s3:::{self.bucket}/*"],
            }],
        }
        try:
            self.client.set_bucket_policy(self.bucket, json.dumps(policy))
        except S3Error:
            pass

    def upload_bytes(self, data: bytes, content_type: str, folder: str = "generated") -> str:
        """上传字节数据并返回访问路径"""
        ext_map = {
            "image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp",
            "video/mp4": ".mp4", "video/webm": ".webm",
        }
        ext = ext_map.get(content_type, ".bin")
        object_name = f"{folder}/{datetime.now().strftime('%Y/%m/%d')}/{uuid.uuid4()}{ext}"

        self.client.put_object(
            bucket_name=self.bucket,
            object_name=object_name,
            data=io.BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return f"http://{settings.MINIO_ENDPOINT}/{self.bucket}/{object_name}"

    def get_presigned_url(self, object_name: str, expires: int = 3600) -> str:
        """获取预签名URL"""
        return self.client.presigned_get_object(self.bucket, object_name, expires=timedelta(seconds=expires))


storage_service = StorageService()
