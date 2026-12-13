import uuid
import boto3
from botocore.exceptions import ClientError
from app.config import Config

ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}

def create_presigned_upload(content_type: str):
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise ValueError("Unsupported image type. Use JPEG, PNG, or WebP.")

    if not Config.S3_BUCKET_NAME:
        raise ValueError("S3_BUCKET_NAME is not configured.")

    ext = ALLOWED_CONTENT_TYPES[content_type]
    object_key = f"products/{uuid.uuid4().hex}{ext}"

    s3_client = boto3.client("s3", region_name=Config.AWS_REGION)
    try:
        upload_url = s3_client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": Config.S3_BUCKET_NAME,
                "Key": object_key,
                "ContentType": content_type,
            },
            ExpiresIn=300,
        )
    except ClientError as exc:
        raise RuntimeError(f"Failed to generate S3 pre-signed URL: {exc}") from exc

    public_url = f"https://{Config.S3_BUCKET_NAME}.s3.{Config.AWS_REGION}.amazonaws.com/{object_key}"
    return {"upload_url": upload_url, "public_url": public_url, "object_key": object_key}