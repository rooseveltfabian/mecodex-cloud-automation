
import logging

from services.mecodex_api import MecodexAPI

from services.account_statement_service import (
    AccountStatementService,
)

import re

from services.notification_service import (
    NotificationService,
    NotificationError,
)

from services.email_service import (
    EmailService,
)


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class LambdaOperationError(Exception):
    """Error en la operación solicitada."""


def consultar_cartera(event):

    api = MecodexAPI()

    estado_cuenta = api.obtener_estado_cuenta()

    clientes = estado_cuenta["clientes"]

    clientes_en_mora = api.obtener_clientes_en_mora(
        estado_cuenta
    )

    total_creditos_mora = sum(
        len(api.obtener_creditos_en_mora(cliente))
        for cliente in clientes_en_mora
    )

    clientes_con_correo = sum(
        1
        for cliente in clientes_en_mora
        if (cliente.get("correo") or "").strip()
    )

    return {
        "fecha_corte": estado_cuenta["fecha_hora"],
        "total_clientes_con_saldo": len(clientes),
        "total_clientes_en_mora": len(
            clientes_en_mora
        ),
        "total_creditos_en_mora": total_creditos_mora,
        "clientes_en_mora_con_correo": (
            clientes_con_correo
        ),
        "clientes_en_mora_sin_correo": (
            len(clientes_en_mora) - clientes_con_correo
        ),
    }



def generar_estado_cuenta(event):

    id_cliente = event.get("id_cliente")

    # Validar identificador del cliente

    if (
        isinstance(id_cliente, bool)
        or not isinstance(id_cliente, (str, int))
        or not str(id_cliente).strip()
    ):
        raise LambdaOperationError(
            "Debe indicar un identificador de cliente válido."
        )

    id_cliente = str(id_cliente).strip()

    # Protección del entorno académico

    if id_cliente != "DEMO-LAMBDA":
        raise LambdaOperationError(
            "Solo se permite generar documentos ficticios "
            "en el entorno académico."
        )

    # Preparar información ficticia

    estado_cuenta = {
        "status": True,
        "fecha_hora": "2026-12-21 21:00:00",
        "empresa": {
            "nombre": "Mecodex Empresa Demo",
            "documento": "DEMO-LAMBDA",
        },
        "clientes": [
            {
                "id_cliente": "DEMO-LAMBDA",
                "nombre": "Cliente de prueba Lambda",
                "documento": "DEMO-LAMBDA",
                "correo": "cliente@example.com",
                "en_mora": True,
                "total_deuda": 500000,
                "total_mora": 200000,
                "total_facturas_pendientes": 1,
                "creditos_mora": 1,
                "creditos": [
                    {
                        "numero_venta": "DEMO-001",
                        "fecha_vencimiento": "2026-11-30",
                        "saldo": 500000,
                        "cuotas_atrasadas": 2,
                        "dias_atraso": 21,
                        "valor_mora": 200000,
                        "en_mora": True,
                    }
                ],
            }
        ],
    }

    service = AccountStatementService()

    resultado = service.generar_estado_cuenta(
        id_cliente=id_cliente,
        estado_cuenta=estado_cuenta,
    )

    return {
        "documento_id": resultado["documento_id"],
        "id_cliente": resultado["id_cliente"],
        "estado": resultado["estado"],
        "estado_correo": resultado["estado_correo"],
        "fecha_generacion": resultado["fecha_generacion"],
        "pdf": resultado["pdf"],
        "registro_key": resultado["registro_key"],
    }




def enviar_estado_cuenta(event):

    registro_key = event.get("registro_key")

    # 1. Validar parámetro requerido

    if (
        not isinstance(registro_key, str)
        or not registro_key.strip()
    ):
        raise LambdaOperationError(
            "Debe indicar la clave del registro JSON."
        )

    registro_key = registro_key.strip()

    # 2. Restringir el acceso a documentos ficticios

    patron = (
        r"records/DEMO-LAMBDA/DEMO-LAMBDA/"
        r"\d{4}/\d{2}/\d{2}/"
        r"[0-9a-f]{8}-"
        r"[0-9a-f]{4}-"
        r"[0-9a-f]{4}-"
        r"[0-9a-f]{4}-"
        r"[0-9a-f]{12}\.json"
    )

    if not re.fullmatch(patron, registro_key):
        raise LambdaOperationError(
            "Solo se permite enviar documentos ficticios "
            "generados mediante Lambda."
        )

    # 3. Validar modo seguro de pruebas

    email_service = EmailService()

    if not email_service.test_mode:
        raise LambdaOperationError(
            "El modo seguro de pruebas debe estar activo."
        )

    # 4. Inicializar servicio de notificaciones

    service = NotificationService(
        email_service=email_service
    )

    # 5. Recuperar y validar el registro

    registro = service.obtener_registro(
        registro_key
    )

    if registro.get("id_cliente") != "DEMO-LAMBDA":
        raise LambdaOperationError(
            "El documento no pertenece al cliente de prueba."
        )

    pdf_key_esperado = (
        registro_key.replace(
            "records/",
            "statements/",
            1,
        ).removesuffix(".json")
        + ".pdf"
    )

    if registro.get("pdf", {}).get("key") != pdf_key_esperado:
        raise LambdaOperationError(
            "El documento PDF no corresponde al registro."
        )

    # 6. Procesar envío

    resultado = service.enviar_estado_cuenta(
        registro_key=registro_key,
        destinatario="cliente@example.com",
        nombre_cliente="Cliente de prueba Lambda",
        nombre_empresa="Mecodex Empresa Demo",
    )

    # 7. Retornar resultado

    return {
        "documento_id": resultado["documento_id"],
        "id_cliente": resultado["id_cliente"],
        "estado": resultado["estado"],
        "estado_correo": resultado["estado_correo"],
        "fecha_envio": resultado["fecha_envio"],
        "message_id": resultado["message_id"],
        "intentos_envio": resultado["intentos_envio"],
        "modo_prueba": resultado["modo_prueba"],
        "registro_key": registro_key,
        "pdf": resultado["pdf"],
    }



def generar_y_enviar(event):

    # Validar la configuración de correo antes
    # de generar y almacenar el documento.

    email_service = EmailService()

    if not email_service.test_mode:
        raise LambdaOperationError(
            "El modo seguro de pruebas debe estar activo."
        )

    # 1. Generar y almacenar estado de cuenta

    resultado_generacion = generar_estado_cuenta(
        event
    )

    # 2. Enviar el documento generado

    try:

        resultado_envio = enviar_estado_cuenta({
            "registro_key": (
                resultado_generacion["registro_key"]
            )
        })

    except Exception as exc:

        logger.warning(
            "Documento generado, pero no se completó "
            "el proceso de notificación. Documento: %s. "
            "Tipo de error: %s",
            resultado_generacion["documento_id"],
            type(exc).__name__,
        )

        return {
            "procesamiento_completo": False,
            "generacion": resultado_generacion,
            "envio": None,
            "error_envio": {
                "codigo": "NOTIFICACION_NO_COMPLETADA",
                "mensaje": (
                    "El documento fue generado. Consulte "
                    "el registro antes de reintentar el envío."
                ),
            },
        }

    # 3. Consolidar resultado

    return {
        "procesamiento_completo": True,
        "generacion": resultado_generacion,
        "envio": resultado_envio,
    }



OPERACIONES = {
    "consultar_cartera": consultar_cartera,
    "generar_estado_cuenta": generar_estado_cuenta,
    "enviar_estado_cuenta": enviar_estado_cuenta,
    "generar_y_enviar": generar_y_enviar,
}


def lambda_handler(event, context):

    request_id = getattr(
        context,
        "aws_request_id",
        None,
    )

    operacion = None

    try:

        if not isinstance(event, dict):
            raise LambdaOperationError(
                "El evento debe ser un objeto JSON."
            )

        operacion = event.get("operacion")

        if not isinstance(operacion, str):
            raise LambdaOperationError(
                "Debe indicar una operación válida."
            )

        if operacion not in OPERACIONES:
            raise LambdaOperationError(
                "La operación solicitada no está soportada."
            )

        logger.info(
            "Inicio de operación: %s. Request ID: %s",
            operacion,
            request_id,
        )

        resultado = OPERACIONES[operacion](event)

        logger.info(
            "Operación completada: %s",
            operacion,
        )

        return {
            "status": resultado.get(
                "procesamiento_completo", True
            ),
            "operacion": operacion,
            "request_id": request_id,
            "resultado": resultado,
        }

    except LambdaOperationError as exc:

        logger.warning(
            "Solicitud de operación inválida."
        )

        return {
            "status": False,
            "operacion": (
                operacion
                if isinstance(operacion, str)
                else None
            ),
            "request_id": request_id,
            "error": {
                "codigo": "OPERACION_INVALIDA",
                "mensaje": str(exc),
            },
        }

    except NotificationError:

        logger.warning(
            "Notificación rechazada. Request ID: %s",
            request_id,
        )

        return {
            "status": False,
            "operacion": operacion,
            "request_id": request_id,
            "error": {
                "codigo": "NOTIFICACION_RECHAZADA",
                "mensaje": (
                    "No se cumplen las condiciones "
                    "para realizar el envío."
                ),
            },
        }

    

    except Exception as exc:

        logger.error(
            "Error de procesamiento. Tipo: %s. "
            "Request ID: %s",
            type(exc).__name__,
            request_id,
        )

        return {
            "status": False,
            "operacion": operacion,
            "request_id": request_id,
            "error": {
                "codigo": "ERROR_PROCESAMIENTO",
                "mensaje": (
                    "No fue posible completar "
                    "la operación solicitada."
                ),
            },
        }
