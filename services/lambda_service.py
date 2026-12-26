
import os
import json
import base64
import logging

import boto3

from dotenv import load_dotenv
from botocore.config import Config
from botocore.exceptions import ClientError, BotoCoreError


load_dotenv()

logger = logging.getLogger(__name__)


class LambdaServiceError(Exception):
    """Error durante la invocación de AWS Lambda."""


class LambdaService:

    def __init__(self):

        self.region = os.getenv(
            "AWS_DEFAULT_REGION", "us-east-1"
        )

        self.function_name = os.getenv(
            "LAMBDA_FUNCTION_NAME",
            "mecodex-generate-account-statement",
        )

        timeout = int(
            os.getenv("LAMBDA_TIMEOUT", "60")
        )

        self.session = boto3.Session(
            region_name=self.region
        )

        self.client = self.session.client(
            "lambda",
            config=Config(
                connect_timeout=10,
                read_timeout=timeout + 30,
                retries={
                    "total_max_attempts": 1,
                    "mode": "standard",
                },
            ),
        )

    def invocar(self, evento, incluir_logs=False):

        if not isinstance(evento, dict):
            raise LambdaServiceError(
                "El evento debe ser un objeto JSON."
            )

        try:

            respuesta = self.client.invoke(
                FunctionName=self.function_name,
                InvocationType="RequestResponse",
                LogType=(
                    "Tail"
                    if incluir_logs
                    else "None"
                ),
                Payload=json.dumps(
                    evento,
                    ensure_ascii=False,
                ).encode("utf-8"),
            )

        except ClientError as exc:

            codigo = exc.response["Error"]["Code"]

            raise LambdaServiceError(
                f"Error de AWS Lambda: {codigo}"
            ) from exc

        except BotoCoreError as exc:

            raise LambdaServiceError(
                "No fue posible confirmar la ejecución "
                "de Lambda. No reintentar automáticamente."
            ) from exc

        # Recuperar respuesta de ejecución

        payload = respuesta["Payload"]

        try:

            contenido = payload.read()

        finally:

            payload.close()

        if respuesta.get("StatusCode") != 200:
            raise LambdaServiceError(
                "La invocación no fue exitosa."
            )

        if respuesta.get("FunctionError"):

            logger.error(
                "Error interno durante la ejecución de Lambda."
            )

            raise LambdaServiceError(
                "AWS Lambda reportó un error de ejecución."
            )

        try:

            resultado = json.loads(
                contenido.decode("utf-8")
            )

        except (ValueError, UnicodeDecodeError) as exc:

            raise LambdaServiceError(
                "La respuesta de Lambda no es válida."
            ) from exc

        if not isinstance(resultado, dict):
            raise LambdaServiceError(
                "La respuesta de Lambda debe ser un objeto JSON."
            )

        # Recuperar registros de ejecución

        logs = None

        if respuesta.get("LogResult"):

            logs = base64.b64decode(
                respuesta["LogResult"]
            ).decode(
                "utf-8",
                errors="replace",
            )

        return {
            "http_status": respuesta["StatusCode"],
            "version_ejecutada": respuesta.get(
                "ExecutedVersion"
            ),
            "respuesta": resultado,
            "logs": logs,
        }

    def consultar_cartera(self, incluir_logs=False):

        return self.invocar(
            evento={
                "operacion": "consultar_cartera"
            },
            incluir_logs=incluir_logs,
        )


    def consultar_clientes_en_mora(
        self,
        incluir_logs=False,
    ):

        return self.invocar(
            evento={
                "operacion": "consultar_clientes_en_mora"
            },
            incluir_logs=incluir_logs,
        )


    def generar_estado_cuenta(
        self,
        id_cliente,
        incluir_logs=False,
    ):

        return self.invocar(
            evento={
                "operacion": "generar_estado_cuenta",
                "id_cliente": id_cliente,
            },
            incluir_logs=incluir_logs,
        )

    def enviar_estado_cuenta(
        self,
        registro_key,
        incluir_logs=False,
    ):

        return self.invocar(
            evento={
                "operacion": "enviar_estado_cuenta",
                "registro_key": registro_key,
            },
            incluir_logs=incluir_logs,
        )

    def generar_y_enviar(
        self,
        id_cliente,
        incluir_logs=False,
    ):

        return self.invocar(
            evento={
                "operacion": "generar_y_enviar",
                "id_cliente": id_cliente,
            },
            incluir_logs=incluir_logs,
        )
