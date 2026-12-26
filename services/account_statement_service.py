
import hashlib
import logging

from datetime import datetime, timezone
from uuid import uuid4
from urllib.parse import quote

from services.mecodex_api import MecodexAPI
from services.pdf_service import PDFService
from services.storage_service import StorageService


logger = logging.getLogger(__name__)


class AccountStatementError(Exception):
    """Error durante la generación del estado de cuenta."""


class AccountStatementService:
    """Orquesta la generación y almacenamiento de estados de cuenta."""

    def __init__(
        self,
        api=None,
        pdf_service=None,
        storage_service=None,
    ):

        self.api = api if api is not None else MecodexAPI()

        self.pdf_service = (
            pdf_service
            if pdf_service is not None
            else PDFService()
        )

        self.storage = (
            storage_service
            if storage_service is not None
            else StorageService()
        )

    def generar_estado_cuenta(
        self,
        id_cliente,
        estado_cuenta=None,
    ):
        """
        Genera un estado de cuenta PDF y almacena
        el documento y su registro JSON en Amazon S3.
        """

        # 1. Consultar información de Mecodex

        if estado_cuenta is None:
            estado_cuenta = self.api.obtener_estado_cuenta()

        empresa = estado_cuenta["empresa"]

        fecha_hora = estado_cuenta["fecha_hora"]

        cliente = self.api.obtener_cliente(
            id_cliente,
            estado_cuenta,
        )

        if cliente is None:
            raise AccountStatementError(
                "No se encontró el cliente solicitado."
            )

        # 2. Generar identificadores

        documento_id = str(uuid4())

        fecha_generacion = datetime.now(timezone.utc)

        empresa_id = empresa.get("documento")

        if not empresa_id:
            raise AccountStatementError(
                "La empresa no tiene identificación."
            )

        empresa_id = quote(str(empresa_id), safe="")
        cliente_id = quote(str(id_cliente), safe="")

        ruta = (
            f"{empresa_id}/"
            f"{cliente_id}/"
            f"{fecha_generacion:%Y/%m/%d}/"
            f"{documento_id}"
        )

        pdf_key = f"statements/{ruta}.pdf"

        json_key = f"records/{ruta}.json"

        # 3. Generar documento PDF

        pdf_content = self.pdf_service.generar_estado_cuenta(
            empresa=empresa,
            cliente=cliente,
            fecha_hora=fecha_hora,
        )

        if not isinstance(pdf_content, bytes):
            raise AccountStatementError(
                "El contenido del PDF es inválido."
            )

        if not pdf_content.startswith(b"%PDF-"):
            raise AccountStatementError(
                "No se generó un documento PDF válido."
            )

        # 4. Calcular hash de integridad

        pdf_hash = hashlib.sha256(
            pdf_content
        ).hexdigest()

        # 5. Almacenar documento PDF

        self.storage.upload_pdf(
            pdf_key,
            pdf_content,
        )


        correo_cliente = (
            cliente.get("correo") or ""
        ).strip()

        correo_hash = (
            hashlib.sha256(
                correo_cliente.encode("utf-8")
            ).hexdigest()
            if correo_cliente
            else None
        )

        # 6. Construir registro de procesamiento

        registro = {
            "documento_id": documento_id,
            "id_cliente": str(id_cliente),
            "nombre_cliente": cliente.get("nombre"),
            "nombre_empresa": empresa.get("nombre"),
            "fecha_corte": fecha_hora,
            "fecha_generacion": fecha_generacion.isoformat(),
            "en_mora": cliente["en_mora"],
            "correo_disponible": bool(correo_cliente),
            "correo_sha256": correo_hash,
            "total_deuda": cliente.get("total_deuda"),
            "total_mora": cliente.get("total_mora"),
            "pdf": {
                "bucket": self.storage.bucket_name,
                "key": pdf_key,
                "size": len(pdf_content),
                "sha256": pdf_hash,
            },
            "estado": "GENERADO",
            "estado_correo": "PENDIENTE",
        }

        if not registro["correo_disponible"]:
            registro["estado_correo"] = "SIN_CORREO"

        # 7. Almacenar registro JSON

        self.storage.upload_json(
            json_key,
            registro,
        )

        logger.info(
            "Estado de cuenta generado. Documento: %s",
            documento_id,
        )

        # 8. Retornar resultado del procesamiento

        return {
            **registro,
            "registro_key": json_key,
        }
