
import os
import base64
import hashlib
import zipfile
import sys

from pathlib import Path

import boto3
from boto3.s3.transfer import TransferConfig
from botocore.config import Config

from dotenv import load_dotenv
from botocore.exceptions import ClientError


ROOT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(ROOT_DIR / ".env")

ZIP_FILE = ROOT_DIR / "dist" / "mecodex-lambda.zip"


def obtener_variable(nombre, valor_default=None):

    valor = os.getenv(
        nombre,
        valor_default,
    )

    if valor is None or not valor.strip():
        raise RuntimeError(
            f"Variable requerida no configurada: {nombre}"
        )

    return valor.strip()


def obtener_variables_lambda():

    if obtener_variable(
        "EMAIL_TEST_MODE", "true"
    ).lower() != "true":

        raise RuntimeError(
            "El modo seguro de pruebas debe estar activo."
        )

    variables = {
        "APP_NAME": "Mecodex Cloud Automation",
        "APP_ENV": "development",
        "APP_TIMEZONE": "America/Bogota",

        # Mecodex
        "MECODEX_API_URL": obtener_variable(
            "MECODEX_API_URL"
        ),
        "MECODEX_SERVICE_TOKEN": obtener_variable(
            "MECODEX_SERVICE_TOKEN"
        ),
        "MECODEX_API_TIMEOUT": obtener_variable(
            "MECODEX_API_TIMEOUT", "30"
        ),
        "MECODEX_ACCOUNT_STATEMENT_ENDPOINT": (
            obtener_variable(
                "MECODEX_ACCOUNT_STATEMENT_ENDPOINT",
                "/api/reporte/recover/estado-cuenta",
            )
        ),

        # Amazon S3
        "AWS_S3_BUCKET_PREFIX": obtener_variable(
            "AWS_S3_BUCKET_PREFIX",
            "mecodex-cloud-automation-dev",
        ),

        # Gmail SMTP
        "SMTP_HOST": obtener_variable(
            "SMTP_HOST", "smtp.gmail.com"
        ),
        "SMTP_PORT": obtener_variable(
            "SMTP_PORT", "587"
        ),
        "SMTP_USER": obtener_variable(
            "SMTP_USER"
        ),
        "SMTP_PASSWORD": obtener_variable(
            "SMTP_PASSWORD"
        ),
        "SMTP_TIMEOUT": obtener_variable(
            "SMTP_TIMEOUT", "30"
        ),

        # Identificación del entorno académico
        "EMAIL_TEST_MODE": "true",
    }

    if not variables["MECODEX_API_URL"].startswith(
        "https://"
    ):
        raise RuntimeError(
            "La API de Mecodex debe utilizar HTTPS."
        )

    return variables


def validar_paquete():

    if not ZIP_FILE.is_file():
        raise RuntimeError(
            "No existe el paquete ZIP de Lambda. "
            "Ejecute scripts/build_lambda.sh."
        )

    contenido = ZIP_FILE.read_bytes()


    with zipfile.ZipFile(ZIP_FILE) as archivo:

        nombres = archivo.namelist()

        if "lambda_function.py" not in nombres:
            raise RuntimeError(
                "No se encontró lambda_function.py "
                "en la raíz del ZIP."
            )

        if "services/__init__.py" not in nombres:
            raise RuntimeError(
                "No se encontraron los servicios Python."
            )

        total_descomprimido = sum(
            item.file_size
            for item in archivo.infolist()
        )

        if total_descomprimido > 250 * 1024 * 1024:
            raise RuntimeError(
                "El paquete supera el límite "
                "descomprimido."
            )

        certificados_permitidos = {
            "botocore/cacert.pem",
            "certifi/cacert.pem",
        }

        for nombre in nombres:

            partes = Path(nombre).parts

            if any(
                parte == ".env"
                or parte.startswith(".env.")
                or parte == ".aws"
                for parte in partes
            ):
                raise RuntimeError(
                    "El ZIP contiene configuración sensible."
                )

            if (
                nombre.endswith((".pem", ".key"))
                and nombre not in certificados_permitidos
            ):
                raise RuntimeError(
                    "El ZIP contiene archivos "
                    "de claves o certificados no autorizados."
                )

        if archivo.testzip() is not None:
            raise RuntimeError(
                "El paquete ZIP está dañado."
            )

    hash_base64 = base64.b64encode(
        hashlib.sha256(contenido).digest()
    ).decode("ascii")

    return contenido, hash_base64



def cargar_paquete_s3(
    s3,
    bucket,
    cuenta,
    contenido_zip,
):

    hash_hex = hashlib.sha256(
        contenido_zip
    ).hexdigest()

    s3_key = (
        f"deployments/{hash_hex}/"
        "mecodex-lambda.zip"
    )

    print("\n=== CARGA DEL PAQUETE EN S3 ===")

    print(f"Bucket: {bucket}")
    print(f"Objeto: {s3_key}")

    transfer_config = TransferConfig(
        multipart_threshold=5 * 1024 * 1024,
        multipart_chunksize=5 * 1024 * 1024,
        max_concurrency=1,
        use_threads=False,
    )

    s3.upload_file(
        str(ZIP_FILE),
        bucket,
        s3_key,
        ExtraArgs={
            "ServerSideEncryption": "AES256",
            "ExpectedBucketOwner": cuenta,
            "ContentType": "application/zip",
        },
        Config=transfer_config,
    )

    objeto = s3.get_object(
        Bucket=bucket,
        Key=s3_key,
        ExpectedBucketOwner=cuenta,
    )

    cuerpo = objeto["Body"]

    try:
        contenido_remoto = cuerpo.read()
    finally:
        cuerpo.close()

    if len(contenido_remoto) != len(contenido_zip):
        raise RuntimeError(
            "El tamaño del ZIP almacenado no coincide."
        )

    hash_remoto = hashlib.sha256(
        contenido_remoto
    ).hexdigest()

    if hash_remoto != hash_hex:
        raise RuntimeError(
            "La integridad del ZIP en S3 no coincide."
        )

    print("Paquete almacenado correctamente.")
    print(f"SHA-256: {hash_hex}")
    print("Integridad del paquete en S3 verificada.")

    return s3_key




def esperar_funcion(
    client,
    nombre,
    waiter_name,
):

    waiter = client.get_waiter(
        waiter_name
    )

    waiter.wait(
        FunctionName=nombre,
        WaiterConfig={
            "Delay": 5,
            "MaxAttempts": 60,
        },
    )


def main():

    print("=== APROVISIONAMIENTO AWS LAMBDA ===")

    region = obtener_variable(
        "AWS_DEFAULT_REGION", "us-east-1"
    )

    nombre = obtener_variable(
        "LAMBDA_FUNCTION_NAME",
        "mecodex-generate-account-statement",
    )

    role_arn = obtener_variable(
        "LAMBDA_ROLE_ARN"
    )

    runtime = obtener_variable(
        "LAMBDA_RUNTIME", "python3.12"
    )

    arquitectura = obtener_variable(
        "LAMBDA_ARCHITECTURE", "x86_64"
    )

    memoria = int(
        obtener_variable(
            "LAMBDA_MEMORY_SIZE", "512"
        )
    )

    timeout = int(
        obtener_variable(
            "LAMBDA_TIMEOUT", "60"
        )
    )

    handler = "lambda_function.lambda_handler"

    if runtime != "python3.12":
        raise RuntimeError(
            "El paquete fue construido para Python 3.12."
        )

    if arquitectura != "x86_64":
        raise RuntimeError(
            "El paquete fue construido para Linux x86_64."
        )

    variables = obtener_variables_lambda()

    contenido_zip, hash_esperado = validar_paquete()

    session = boto3.Session(
        region_name=region
    )

    sts = session.client("sts")
    iam = session.client("iam")
    s3 = session.client(
        "s3",
        config=Config(
            connect_timeout=15,
            read_timeout=120,
            retries={
                "mode": "standard",
                "total_max_attempts": 5,
            },
        ),
    )

    client = session.client("lambda")

    identidad = sts.get_caller_identity()

    cuenta = identidad["Account"]

    print(f"Cuenta AWS: {cuenta}")
    print(f"Región: {region}")
    print(f"Función: {nombre}")

    # 1. Validar rol de ejecución

    if role_arn.split(":")[4] != cuenta:
        raise RuntimeError(
            "El rol IAM pertenece a otra cuenta AWS."
        )

    role_name = role_arn.rsplit("/", 1)[-1]

    rol = iam.get_role(
        RoleName=role_name
    )["Role"]

    if rol["Arn"] != role_arn:
        raise RuntimeError(
            "El ARN del rol IAM no coincide."
        )

    print(f"Rol de ejecución: {role_name}")

    # 2. Validar disponibilidad del bucket

    bucket = (
        f"{variables['AWS_S3_BUCKET_PREFIX']}"
        f"-{cuenta}"
    )

    s3.head_bucket(
        Bucket=bucket,
        ExpectedBucketOwner=cuenta,
    )

    print(f"Bucket verificado: {bucket}")

    print(
        f"Tamaño ZIP: "
        f"{len(contenido_zip) / 1024 / 1024:.2f} MiB"
    )

    # 3. Consultar función existente

    try:

        configuracion = (
            client.get_function_configuration(
                FunctionName=nombre
            )
        )

        existe = True

    except client.exceptions.ResourceNotFoundException:

        configuracion = None

        existe = False

    # 4. Crear o actualizar función

    configuracion_deseada = {
        "Runtime": runtime,
        "Role": role_arn,
        "Handler": handler,
        "MemorySize": memoria,
        "Timeout": timeout,
        "Environment": {
            "Variables": variables
        },
    }

    if not existe:

        print("\nCreando función Lambda...")

        s3_key = cargar_paquete_s3(
            s3,
            bucket,
            cuenta,
            contenido_zip,
        )

        client.create_function(
            FunctionName=nombre,
            PackageType="Zip",
            Architectures=[arquitectura],
            Code={
                "S3Bucket": bucket,
                "S3Key": s3_key,
            },
            Description=(
                "Automatización de estados de cuenta "
                "de Mecodex - Proyecto académico"
            ),
            Publish=False,
            **configuracion_deseada,
        )

        esperar_funcion(
            client,
            nombre,
            "function_active_v2",
        )

        print("Función creada correctamente.")

    else:

        print("\nLa función Lambda ya existe.")

        if configuracion.get("PackageType") != "Zip":
            raise RuntimeError(
                "La función existente no utiliza "
                "paquetes ZIP."
            )

        esperar_funcion(
            client,
            nombre,
            "function_updated_v2",
        )

        configuracion = (
            client.get_function_configuration(
                FunctionName=nombre
            )
        )


        # Actualizar código únicamente si cambió

        if (
            configuracion.get("CodeSha256")
            != hash_esperado
            or configuracion.get("Architectures")
            != [arquitectura]
        ):

            print("Actualizando código de Lambda...")

            s3_key = cargar_paquete_s3(
                s3,
                bucket,
                cuenta,
                contenido_zip,
            )

            client.update_function_code(
                FunctionName=nombre,
                S3Bucket=bucket,
                S3Key=s3_key,
                Architectures=[arquitectura],
                RevisionId=configuracion["RevisionId"],
                Publish=False,
            )

            esperar_funcion(
                client,
                nombre,
                "function_updated_v2",
            )

        else:

            print("El código no presenta cambios.")


        # Actualizar configuración únicamente si cambió

        configuracion = (
            client.get_function_configuration(
                FunctionName=nombre
            )
        )

        cambios = {
            clave: valor
            for clave, valor
            in configuracion_deseada.items()
            if configuracion.get(clave) != valor
        }

        if cambios:

            print("Actualizando configuración...")

            client.update_function_configuration(
                FunctionName=nombre,
                **cambios,
            )

            esperar_funcion(
                client,
                nombre,
                "function_updated_v2",
            )

        else:

            print("La configuración no presenta cambios.")

    # 5. Verificar resultado final

    esperar_funcion(
        client,
        nombre,
        "function_active_v2",
    )

    final = client.get_function_configuration(
        FunctionName=nombre
    )

    if final["State"] != "Active":
        raise RuntimeError(
            "La función Lambda no está activa."
        )

    if final.get("LastUpdateStatus") != "Successful":
        raise RuntimeError(
            "La configuración no se actualizó correctamente."
        )

    if final["CodeSha256"] != hash_esperado:
        raise RuntimeError(
            "El hash del código desplegado no coincide."
        )

    for clave, valor in configuracion_deseada.items():

        if final.get(clave) != valor:
            raise RuntimeError(
                f"No coincide la configuración: {clave}"
            )

    if final.get("Architectures") != [arquitectura]:
        raise RuntimeError(
            "La arquitectura desplegada no coincide."
        )

    print("\n=== RESULTADO DEL APROVISIONAMIENTO ===")

    print(f"Nombre: {final['FunctionName']}")
    print(f"ARN: {final['FunctionArn']}")
    print(f"Runtime: {final['Runtime']}")
    print(f"Handler: {final['Handler']}")
    print(f"Arquitectura: {final['Architectures'][0]}")
    print(f"Memoria: {final['MemorySize']} MB")
    print(f"Timeout: {final['Timeout']} segundos")
    print(f"Estado: {final['State']}")
    print(f"Actualización: {final['LastUpdateStatus']}")

    print("Integridad SHA-256 verificada.")
    print("Variables de entorno verificadas.")
    print("Modo académico: ACTIVADO.")
    print("Destinatarios obtenidos desde Mecodex.")

    print(
        "\nAprovisionamiento de Lambda "
        "completado correctamente."
    )


if __name__ == "__main__":

    try:

        main()

    except ClientError as exc:

        error = exc.response.get("Error", {})
        metadata = exc.response.get("ResponseMetadata", {})

        print("\n=== ERROR DE AWS ===")

        print("Código:", error.get("Code"))

        print("Operación:", exc.operation_name)

        print("Mensaje:", error.get("Message"))

        print("Código HTTP:", metadata.get("HTTPStatusCode"))

        print("Request ID:", metadata.get("RequestId"))

        sys.exit(1)

    except RuntimeError as exc:

        print(f"\nError: {exc}")

        sys.exit(1)

    except Exception as exc:

        print(
            "\nError inesperado:",
            type(exc).__name__,
        )

        sys.exit(1)
