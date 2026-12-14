
import os

import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv


load_dotenv()


def provision_s3():
    """Crea y configura un bucket privado en Amazon S3."""

    region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

    bucket_prefix = os.getenv(
        "AWS_S3_BUCKET_PREFIX",
        "mecodex-cloud-automation-dev",
    )

    session = boto3.Session(region_name=region)

    sts = session.client("sts")
    s3 = session.client("s3")

    account_id = sts.get_caller_identity()["Account"]
    bucket_name = f"{bucket_prefix}-{account_id}"

    print(f"Cuenta AWS: {account_id}")
    print(f"Región: {region}")
    print(f"Bucket: {bucket_name}")

    # 1. Verificar existencia del bucket
    try:
        s3.head_bucket(
            Bucket=bucket_name,
            ExpectedBucketOwner=account_id,
        )
        print("El bucket ya existe.")

    except ClientError as error:
        error_code = error.response["Error"]["Code"]

        if error_code not in ("404", "NoSuchBucket", "NotFound"):
            raise

        # 2. Crear el bucket
        params = {"Bucket": bucket_name}

        if region != "us-east-1":
            params["CreateBucketConfiguration"] = {
                "LocationConstraint": region
            }

        s3.create_bucket(**params)

        s3.get_waiter("bucket_exists").wait(
            Bucket=bucket_name,
            ExpectedBucketOwner=account_id,
        )

        print("Bucket creado correctamente.")

    # 3. Bloquear todo el acceso público
    s3.put_public_access_block(
        Bucket=bucket_name,
        ExpectedBucketOwner=account_id,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True,
            "IgnorePublicAcls": True,
            "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True,
        },
    )

    print("Bloqueo de acceso público configurado.")

    # 4. Deshabilitar las ACL
    s3.put_bucket_ownership_controls(
        Bucket=bucket_name,
        ExpectedBucketOwner=account_id,
        OwnershipControls={
            "Rules": [
                {"ObjectOwnership": "BucketOwnerEnforced"}
            ]
        },
    )

    print("ACL deshabilitadas.")

    # 5. Configurar cifrado SSE-S3
    s3.put_bucket_encryption(
        Bucket=bucket_name,
        ExpectedBucketOwner=account_id,
        ServerSideEncryptionConfiguration={
            "Rules": [
                {
                    "ApplyServerSideEncryptionByDefault": {
                        "SSEAlgorithm": "AES256"
                    }
                }
            ]
        },
    )

    print("Cifrado SSE-S3 configurado.")

    # 6. Verificar configuración de seguridad
    public_access = s3.get_public_access_block(
        Bucket=bucket_name,
        ExpectedBucketOwner=account_id,
    )["PublicAccessBlockConfiguration"]

    ownership = s3.get_bucket_ownership_controls(
        Bucket=bucket_name,
        ExpectedBucketOwner=account_id,
    )["OwnershipControls"]["Rules"]

    encryption = s3.get_bucket_encryption(
        Bucket=bucket_name,
        ExpectedBucketOwner=account_id,
    )["ServerSideEncryptionConfiguration"]["Rules"]

    if not all(public_access.values()):
        raise RuntimeError("El bloqueo público no está completo.")

    if ownership[0]["ObjectOwnership"] != "BucketOwnerEnforced":
        raise RuntimeError("Las ACL no están deshabilitadas.")

    algorithm = encryption[0][
        "ApplyServerSideEncryptionByDefault"
    ]["SSEAlgorithm"]

    if algorithm != "AES256":
        raise RuntimeError("El cifrado SSE-S3 no está configurado.")

    print("Configuración de seguridad verificada.")
    print("\nAprovisionamiento de S3 completado correctamente.")

    return bucket_name


if __name__ == "__main__":
    try:
        provision_s3()

    except ClientError as error:
        print(f"Error de AWS: {error}")
        raise SystemExit(1)
