import os

import boto3
from dotenv import load_dotenv


load_dotenv()


def test_aws_connection():
    """Valida la conexión con AWS mediante STS."""

    session = boto3.Session(
        region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    )

    sts_client = session.client("sts")

    identity = sts_client.get_caller_identity()

    assert identity.get("Account"), "No se obtuvo la cuenta de AWS"
    assert identity.get("Arn"), "No se obtuvo la identidad de AWS"

    print("\nConexión con AWS establecida correctamente")
    print(f"Cuenta AWS: {identity['Account']}")
    print(f"Identidad: {identity['Arn']}")
    print(f"Región configurada: {session.region_name}")