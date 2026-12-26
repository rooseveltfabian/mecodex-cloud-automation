
import json
import hashlib
import logging

from datetime import datetime, timezone

from services.storage_service import StorageService
from services.email_service import (
    EmailService,
    EmailDeliveryError,
    EmailDeliveryUncertainError,
)


logger = logging.getLogger(__name__)


class NotificationError(Exception):
    """Error durante el procesamiento de una notificación."""


class NotificationService:
    """Coordina el envío de estados de cuenta almacenados en S3."""

    def __init__(
        self,
        storage_service=None,
        email_service=None,
    ):

        self.storage = (
            storage_service
            if storage_service is not None
            else StorageService()
        )

        self.email = (
            email_service
            if email_service is not None
            else EmailService()
        )

    def obtener_registro(self, registro_key):

        contenido = self.storage.download_file(
            registro_key
        )

        registro = json.loads(
            contenido.decode("utf-8")
        )

        if not isinstance(registro, dict):
            raise NotificationError(
                "El registro de procesamiento es inválido."
            )

        return registro

    def actualizar_registro(
        self,
        registro_key,
        registro,
    ):

        self.storage.upload_json(
            registro_key,
            registro,
        )

    def enviar_estado_cuenta(
        self,
        registro_key,
        destinatario,
        nombre_cliente,
        nombre_empresa,
    ):

        # 1. Recuperar registro JSON

        registro = self.obtener_registro(
            registro_key
        )

        if registro.get("estado") != "GENERADO":
            raise NotificationError(
                "El estado de cuenta no está disponible."
            )

        # 2. Validar estado del envío

        estado_correo = registro.get(
            "estado_correo"
        )

        if estado_correo not in (
            "PENDIENTE",
            "ERROR_ENVIO",
        ):
            raise NotificationError(
                f"No se permite el envío desde el "
                f"estado {estado_correo}."
            )

        # 3. Validar disponibilidad de correo

        if not registro.get("correo_disponible"):
            raise NotificationError(
                "El cliente no tiene correo registrado."
            )

        if not destinatario or not destinatario.strip():
            raise NotificationError(
                "El destinatario no está disponible."
            )

        # Alcance académico: mantener identificados
        # los mensajes como pruebas, utilizando el
        # correo registrado en Mecodex.

        if not self.email.test_mode:
            raise NotificationError(
                "Solo se permiten envíos en modo de prueba."
            )

        self.email.resolver_destinatario(
            destinatario
        )

        # 4. Recuperar PDF

        datos_pdf = registro["pdf"]

        if datos_pdf["bucket"] != self.storage.bucket_name:
            raise NotificationError(
                "El documento pertenece a otro bucket."
            )

        pdf_content = self.storage.download_file(
            datos_pdf["key"]
        )

        # 5. Verificar integridad del documento

        pdf_hash = hashlib.sha256(
            pdf_content
        ).hexdigest()

        if pdf_hash != datos_pdf["sha256"]:
            raise NotificationError(
                "La integridad del PDF no es válida."
            )

        if len(pdf_content) != datos_pdf["size"]:
            raise NotificationError(
                "El tamaño del PDF no coincide."
            )

        if not pdf_content.startswith(b"%PDF-"):
            raise NotificationError(
                "El documento no es un PDF válido."
            )

        # 6. Registrar inicio del envío

        registro["estado_correo"] = "ENVIANDO"

        registro["fecha_intento_envio"] = (
            datetime.now(timezone.utc).isoformat()
        )

        registro["intentos_envio"] = (
            registro.get("intentos_envio", 0) + 1
        )

        self.actualizar_registro(
            registro_key,
            registro,
        )

        # 7. Enviar correo electrónico

        try:

            resultado = self.email.enviar_estado_cuenta(
                destinatario=destinatario,
                nombre_cliente=nombre_cliente,
                nombre_empresa=nombre_empresa,
                fecha_corte=registro["fecha_corte"],
                pdf_content=pdf_content,
                nombre_archivo="estado_cuenta.pdf",
            )

        except EmailDeliveryError:

            registro["estado_correo"] = "ERROR_ENVIO"

            self.actualizar_registro(
                registro_key,
                registro,
            )

            raise

        except EmailDeliveryUncertainError:

            registro["estado_correo"] = "ENVIO_INCIERTO"

            self.actualizar_registro(
                registro_key,
                registro,
            )

            raise

        except Exception:

            registro["estado_correo"] = "ENVIO_INCIERTO"

            self.actualizar_registro(
                registro_key,
                registro,
            )

            raise

        # 8. Registrar aceptación por SMTP

        registro["estado_correo"] = "ENVIADO"

        registro["fecha_envio"] = (
            datetime.now(timezone.utc).isoformat()
        )

        registro["message_id"] = resultado[
            "message_id"
        ]

        registro["modo_prueba"] = resultado[
            "modo_prueba"
        ]

        self.actualizar_registro(
            registro_key,
            registro,
        )

        logger.info(
            "Notificación procesada. Documento: %s",
            registro["documento_id"],
        )

        return registro
