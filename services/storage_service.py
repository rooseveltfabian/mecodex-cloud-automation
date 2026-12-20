
import json
import os

import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv


load_dotenv()


class StorageService:
    """Gestiona el almacenamiento privado de archivos en Amazon S3."""

    def __init__(self):
        self.region = os.getenv(
            "AWS_DEFAULT_REGION", "us-east-1"
        )

        self.bucket_prefix = os.getenv(
            "AWS_S3_BUCKET_PREFIX",
            "mecodex-cloud-automation-dev",
        )

        self.session = boto3.Session(
            region_name=self.region
        )

        self.sts = self.session.client("sts")
        self.s3 = self.session.client("s3")

        self.account_id = self.sts.get_caller_identity()["Account"]

        self.bucket_name = (
            f"{self.bucket_prefix}-{self.account_id}"
        )

    def upload_pdf(self, key: str, content: bytes) -> str:
        """Almacena un documento PDF en S3."""

        self.s3.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=content,
            ContentType="application/pdf",
            ServerSideEncryption="AES256",
            ExpectedBucketOwner=self.account_id,
        )

        return key

    def upload_json(self, key: str, data: dict) -> str:
        """Almacena un registro JSON en S3."""

        content = json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        ).encode("utf-8")

        self.s3.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=content,
            ContentType="application/json",
            ServerSideEncryption="AES256",
            ExpectedBucketOwner=self.account_id,
        )

        return key

    def list_files(self, prefix: str = "") -> list:
        """Lista los archivos almacenados bajo un prefijo."""

        paginator = self.s3.get_paginator("list_objects_v2")

        files = []

        for page in paginator.paginate(
            Bucket=self.bucket_name,
            Prefix=prefix,
            ExpectedBucketOwner=self.account_id,
        ):
            for item in page.get("Contents", []):
                files.append({
                    "key": item["Key"],
                    "size": item["Size"],
                    "last_modified": item[
                        "LastModified"
                    ].isoformat(),
                })

        return files

    def download_file(self, key: str) -> bytes:
        """Descarga el contenido de un archivo."""

        response = self.s3.get_object(
            Bucket=self.bucket_name,
            Key=key,
            ExpectedBucketOwner=self.account_id,
        )

        body = response["Body"]

        try:
            return body.read()
        finally:
            body.close()

    def file_exists(self, key: str) -> bool:
        """Verifica si un archivo existe en S3."""

        try:
            self.s3.head_object(
                Bucket=self.bucket_name,
                Key=key,
                ExpectedBucketOwner=self.account_id,
            )

            return True

        except ClientError as error:
            error_code = error.response["Error"]["Code"]

            if error_code in (
                "404",
                "NoSuchKey",
                "NotFound",
            ):
                return False

            raise
