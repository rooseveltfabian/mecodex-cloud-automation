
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

import hashlib
from urllib.parse import quote


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class LambdaOperationError(Exception):
    """Error en la operación solicitada."""



EMPRESA_PRUEBAS_DOCUMENTO = "1116555111"


def consultar_empresa_autorizada(api):
    """
    Consulta Mecodex y verifica que la información
    corresponda a la empresa de pruebas autorizada.
    """

    estado_cuenta = api.obtener_estado_cuenta()

    empresa = estado_cuenta["empresa"]

    documento = str(
        empresa.get("documento") or ""
    ).strip()

    if documento != EMPRESA_PRUEBAS_DOCUMENTO:
        raise LambdaOperationError(
            "La empresa consultada no está autorizada."
        )

    return estado_cuenta



def consultar_cartera(event):

    api = MecodexAPI()

    estado_cuenta = consultar_empresa_autorizada(api)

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




def consultar_clientes_en_mora(event):
    """
    Consulta los clientes con obligaciones vencidas
    registrados en Mecodex.
    """

    api = MecodexAPI()

    estado_cuenta = consultar_empresa_autorizada(api)

    clientes_en_mora = api.obtener_clientes_en_mora(
        estado_cuenta
    )

    clientes = []

    for cliente in clientes_en_mora:

        correo = (cliente.get("correo") or "").strip()

        clientes.append({
            "id_cliente": str(cliente["id_cliente"]),
            "nombre": cliente.get("nombre"),
            "documento": cliente.get("documento"),
            "total_deuda": cliente.get("total_deuda"),
            "total_mora": cliente.get("total_mora"),
            "total_facturas_pendientes": cliente.get(
                "total_facturas_pendientes"
            ),
            "creditos_mora": len(
                api.obtener_creditos_en_mora(cliente)
            ),
            "correo_disponible": bool(correo),
        })

    clientes.sort(
        key=lambda cliente: (
            cliente.get("nombre") or ""
        ).casefold()
    )

    return {
        "fecha_corte": estado_cuenta["fecha_hora"],
        "total_clientes": len(clientes),
        "clientes_con_correo": sum(
            1
            for cliente in clientes
            if cliente["correo_disponible"]
        ),
        "clientes": clientes,
    }




def generar_estado_cuenta(event):
    """
    Genera un estado de cuenta utilizando información
    obtenida directamente desde Mecodex.
    """

    id_cliente = event.get("id_cliente")

    # 1. Validar identificador del cliente

    if (
        isinstance(id_cliente, bool)
        or not isinstance(id_cliente, (str, int))
        or not str(id_cliente).strip()
    ):
        raise LambdaOperationError(
            "Debe indicar un identificador de cliente válido."
        )

    id_cliente = str(id_cliente).strip()

    # 2. Consultar información de Mecodex

    api = MecodexAPI()

    estado_cuenta = consultar_empresa_autorizada(api)

    # 3. Verificar existencia del cliente

    cliente = api.obtener_cliente(
        id_cliente,
        estado_cuenta,
    )

    if cliente is None:
        raise LambdaOperationError(
            "No se encontró el cliente solicitado."
        )

    # 4. Verificar que el cliente presenta mora

    if cliente.get("en_mora") is not True:
        raise LambdaOperationError(
            "El cliente no presenta obligaciones vencidas."
        )

    # 5. Generar y almacenar el estado de cuenta

    service = AccountStatementService(api=api)

    resultado = service.generar_estado_cuenta(
        id_cliente=id_cliente,
        estado_cuenta=estado_cuenta,
    )

    # 6. Retornar información del procesamiento

    return {
        "documento_id": resultado["documento_id"],
        "id_cliente": resultado["id_cliente"],
        "nombre_cliente": cliente.get("nombre"),
        "fecha_corte": resultado["fecha_corte"],
        "total_deuda": resultado["total_deuda"],
        "total_mora": resultado["total_mora"],
        "correo_disponible": resultado[
            "correo_disponible"
        ],
        "estado": resultado["estado"],
        "estado_correo": resultado["estado_correo"],
        "fecha_generacion": resultado[
            "fecha_generacion"
        ],
        "pdf": resultado["pdf"],
        "registro_key": resultado["registro_key"],
    }





def enviar_estado_cuenta(event):
    """
    Envía un estado de cuenta al correo electrónico
    registrado para el cliente en Mecodex.
    """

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

    # 2. Validar ruta del documento

    empresa_autorizada = quote(
        EMPRESA_PRUEBAS_DOCUMENTO,
        safe="",
    )

    patron = (
        rf"records/{re.escape(empresa_autorizada)}/"
        r"([0-9]+)/"
        r"\d{4}/\d{2}/\d{2}/"
        r"([0-9a-f]{8}-"
        r"[0-9a-f]{4}-"
        r"[0-9a-f]{4}-"
        r"[0-9a-f]{4}-"
        r"[0-9a-f]{12})\.json"
    )

    coincidencia = re.fullmatch(
        patron,
        registro_key,
    )

    if not coincidencia:
        raise LambdaOperationError(
            "La ruta del documento no está autorizada."
        )

    id_cliente_ruta = coincidencia.group(1)
    documento_id = coincidencia.group(2)

    # 3. Validar configuración de correo

    email_service = EmailService()

    if not email_service.test_mode:
        raise LambdaOperationError(
            "El modo académico debe estar activo."
        )

    service = NotificationService(
        email_service=email_service
    )

    # 4. Recuperar registro de procesamiento

    registro = service.obtener_registro(
        registro_key
    )

    id_cliente = str(
        registro.get("id_cliente") or ""
    )

    if id_cliente != id_cliente_ruta:
        raise LambdaOperationError(
            "El cliente no corresponde al documento."
        )

    if registro.get("documento_id") != documento_id:
        raise LambdaOperationError(
            "El identificador del documento no coincide."
        )

    if registro.get("estado_correo") not in (
        "PENDIENTE",
        "ERROR_ENVIO",
    ):
        raise LambdaOperationError(
            "El estado actual no permite realizar el envío."
        )

    # 5. Validar correspondencia entre PDF y JSON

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
            "El PDF no corresponde al registro."
        )

    # 6. Consultar información actualizada en Mecodex

    api = MecodexAPI()

    estado_cuenta = consultar_empresa_autorizada(
        api
    )

    empresa = estado_cuenta["empresa"]

    cliente = api.obtener_cliente(
        id_cliente,
        estado_cuenta,
    )

    if cliente is None:
        raise LambdaOperationError(
            "El cliente no se encuentra en Mecodex."
        )

    # 7. Obtener correo directamente desde Mecodex

    destinatario = (
        cliente.get("correo") or ""
    ).strip()

    if not destinatario:
        raise LambdaOperationError(
            "El cliente no tiene correo registrado."
        )

    destinatario = email_service.resolver_destinatario(
        destinatario
    )

    # 8. Verificar que el correo no haya cambiado
    # desde la generación del documento

    correo_hash = hashlib.sha256(
        destinatario.encode("utf-8")
    ).hexdigest()

    if registro.get("correo_sha256") != correo_hash:
        raise LambdaOperationError(
            "El correo del cliente cambió o el documento "
            "pertenece a una versión anterior. "
            "Genere un nuevo estado de cuenta."
        )

    # 9. Procesar envío real

    resultado = service.enviar_estado_cuenta(
        registro_key=registro_key,
        destinatario=destinatario,
        nombre_cliente=cliente.get("nombre") or "Cliente",
        nombre_empresa=empresa.get("nombre") or "Mecodex",
    )

    # 10. Retornar resultado

    return {
        "documento_id": resultado["documento_id"],
        "id_cliente": resultado["id_cliente"],
        "nombre_cliente": cliente.get("nombre"),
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
    "consultar_clientes_en_mora": (
        consultar_clientes_en_mora
    ),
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
