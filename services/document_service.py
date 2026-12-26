
import json
import hashlib
import re

from uuid import UUID

from services.storage_service import StorageService


class DocumentServiceError(Exception):
    """Error durante la gestión de documentos."""


class DocumentNotFoundError(DocumentServiceError):
    """Documento no encontrado."""


class DocumentIntegrityError(DocumentServiceError):
    """El documento no cumple las validaciones de integridad."""


class DocumentService:


    EMPRESA_DOCUMENTO = "1116555111"

    RECORDS_PREFIX = (
        f"records/{EMPRESA_DOCUMENTO}/"
    )

    STATEMENTS_PREFIX = (
        f"statements/{EMPRESA_DOCUMENTO}/"
    )

    RECORD_PATTERN = re.compile(
        rf"^records/{re.escape(EMPRESA_DOCUMENTO)}/"
        r"([0-9]+)/"
        r"\d{4}/\d{2}/\d{2}/"
        r"([0-9a-f]{8}-"
        r"[0-9a-f]{4}-"
        r"[0-9a-f]{4}-"
        r"[0-9a-f]{4}-"
        r"[0-9a-f]{12})\.json$"
    )


    def __init__(self, storage_service=None):

        self.storage = (
            storage_service
            if storage_service is not None
            else StorageService()
        )

    @staticmethod
    def validar_documento_id(documento_id):

        if not isinstance(documento_id, str):

            raise DocumentServiceError(
                "Identificador de documento inválido."
            )

        try:

            return str(UUID(documento_id))

        except (ValueError, TypeError):

            raise DocumentServiceError(
                "Identificador de documento inválido."
            )

    def _validar_registro(self, registro, registro_key):

        if not isinstance(registro, dict):

            raise DocumentIntegrityError(
                "Registro documental inválido."
            )


        coincidencia = self.RECORD_PATTERN.fullmatch(
            registro_key
        )

        if not coincidencia:
            raise DocumentIntegrityError(
                "Ruta de almacenamiento no autorizada."
            )

        id_cliente_ruta = coincidencia.group(1)
        documento_id_ruta = coincidencia.group(2)


        documento_id = self.validar_documento_id(
            registro.get("documento_id")
        )

        if not registro_key.endswith(
            f"/{documento_id}.json"
        ):

            raise DocumentIntegrityError(
                "Identificador documental inconsistente."
            )


        if str(registro.get("id_cliente")) != id_cliente_ruta:
            raise DocumentIntegrityError(
                "El cliente no corresponde a la ruta del documento."
            )

        if documento_id != documento_id_ruta:
            raise DocumentIntegrityError(
                "El identificador documental no coincide."
            )


        if registro.get("estado") != "GENERADO":

            raise DocumentIntegrityError(
                "Estado documental inválido."
            )

        pdf = registro.get("pdf")

        if not isinstance(pdf, dict):

            raise DocumentIntegrityError(
                "Referencia PDF inválida."
            )

        if pdf.get("bucket") != self.storage.bucket_name:

            raise DocumentIntegrityError(
                "Bucket de almacenamiento no autorizado."
            )

        ruta_relativa = registro_key[
            len(self.RECORDS_PREFIX):
        ]

        pdf_key_esperado = (
            self.STATEMENTS_PREFIX
            + ruta_relativa.removesuffix(".json")
            + ".pdf"
        )

        if pdf.get("key") != pdf_key_esperado:

            raise DocumentIntegrityError(
                "Ruta PDF inconsistente."
            )

        if (
            type(pdf.get("size")) is not int
            or pdf["size"] <= 0
        ):

            raise DocumentIntegrityError(
                "Tamaño PDF inválido."
            )

        if not re.fullmatch(
            r"[0-9a-f]{64}",
            str(pdf.get("sha256", "")),
        ):

            raise DocumentIntegrityError(
                "Hash SHA-256 inválido."
            )

        return registro

    def _leer_registro(self, registro_key):

        if not self.RECORD_PATTERN.fullmatch(registro_key):

            raise DocumentIntegrityError(
                "Ruta de registro no autorizada."
            )

        contenido = self.storage.download_file(
            registro_key
        )

        try:

            registro = json.loads(
                contenido.decode("utf-8")
            )

        except (ValueError, UnicodeDecodeError):

            raise DocumentIntegrityError(
                "El registro JSON no es válido."
            )

        self._validar_registro(
            registro,
            registro_key,
        )

        return registro


    @staticmethod
    def _resumir_documento(registro):

        return {
            "documento_id": registro["documento_id"],
            "id_cliente": registro["id_cliente"],
            "nombre_cliente": registro.get(
                "nombre_cliente"
            ),
            "fecha_corte": registro.get(
                "fecha_corte"
            ),
            "fecha_generacion": registro.get(
                "fecha_generacion"
            ),
            "total_deuda": registro.get(
                "total_deuda"
            ),
            "total_mora": registro.get(
                "total_mora"
            ),
            "correo_disponible": registro.get(
                "correo_disponible", False
            ),
            "estado": registro["estado"],
            "estado_correo": registro.get(
                "estado_correo"
            ),
            "fecha_envio": registro.get(
                "fecha_envio"
            ),
            "intentos_envio": registro.get(
                "intentos_envio", 0
            ),
            "tamano_pdf": registro["pdf"]["size"],
            "sha256": registro["pdf"]["sha256"],
        }


    def listar_documentos(self):

        archivos = self.storage.list_files(
            prefix=self.RECORDS_PREFIX
        )

        documentos = []

        for archivo in archivos:

            registro_key = archivo["key"]

            if not self.RECORD_PATTERN.fullmatch(
                registro_key
            ):

                continue

            registro = self._leer_registro(
                registro_key
            )

            documentos.append(
                self._resumir_documento(registro)
            )

        documentos.sort(
            key=lambda documento: (
                documento.get("fecha_generacion") or ""
            ),
            reverse=True,
        )

        return documentos

    def _buscar_registro(self, documento_id):

        documento_id = self.validar_documento_id(
            documento_id
        )

        archivos = self.storage.list_files(
            prefix=self.RECORDS_PREFIX
        )

        coincidencias = []

        for archivo in archivos:

            key = archivo["key"]

            if (
                self.RECORD_PATTERN.fullmatch(key)
                and key.endswith(
                    f"/{documento_id}.json"
                )
            ):

                coincidencias.append(key)

        if not coincidencias:

            raise DocumentNotFoundError(
                "El documento solicitado no existe."
            )

        if len(coincidencias) != 1:

            raise DocumentIntegrityError(
                "Identificador documental duplicado."
            )

        registro_key = coincidencias[0]

        registro = self._leer_registro(
            registro_key
        )

        return registro_key, registro

    def obtener_documento(self, documento_id):

        _, registro = self._buscar_registro(
            documento_id
        )

        return self._resumir_documento(
            registro
        )

    def descargar_pdf(self, documento_id):

        _, registro = self._buscar_registro(
            documento_id
        )

        pdf = registro["pdf"]

        contenido = self.storage.download_file(
            pdf["key"]
        )

        if not contenido.startswith(b"%PDF-"):

            raise DocumentIntegrityError(
                "El archivo recuperado no es un PDF válido."
            )

        if len(contenido) != pdf["size"]:

            raise DocumentIntegrityError(
                "El tamaño del documento no coincide."
            )

        hash_calculado = hashlib.sha256(
            contenido
        ).hexdigest()

        if hash_calculado != pdf["sha256"]:

            raise DocumentIntegrityError(
                "La integridad del documento no coincide."
            )

        return contenido



    def obtener_referencia_envio(self, documento_id):

        registro_key, registro = self._buscar_registro(
            documento_id
        )

        return {
            "documento_id": registro["documento_id"],
            "registro_key": registro_key,
            "estado_correo": registro.get(
                "estado_correo"
            ),
        }

