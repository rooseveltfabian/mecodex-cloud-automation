
import os
import logging

import requests
from dotenv import load_dotenv
from urllib.parse import urlparse


load_dotenv()

logger = logging.getLogger(__name__)


class MecodexAPIError(Exception):
    """Error general de integración con Mecodex."""


class MecodexAuthenticationError(MecodexAPIError):
    """Token ausente, inválido o vencido."""


class MecodexTenantError(MecodexAPIError):
    """Tenant no disponible o inexistente."""


class MecodexAPI:

    def __init__(self, token=None):

        self.base_url = os.getenv(
            "MECODEX_API_URL", ""
        ).rstrip("/")

        self.token = token or os.getenv(
            "MECODEX_SERVICE_TOKEN"
        )

        self.timeout = int(
            os.getenv("MECODEX_API_TIMEOUT", "30")
        )

        self.endpoint = os.getenv(
            "MECODEX_ACCOUNT_STATEMENT_ENDPOINT",
            "/api/reporte/recover/estado-cuenta"
        )

        if not self.base_url:
            raise MecodexAPIError(
                "La URL de Mecodex no está configurada."
            )

        url = urlparse(self.base_url)

        es_entorno_local = (
            os.getenv("APP_ENV") == "development"
            and url.hostname in ("localhost", "127.0.0.1", "::1")
            and url.scheme == "http"
        )

        if url.scheme != "https" and not es_entorno_local:
            raise MecodexAPIError(
                "La conexión con Mecodex debe utilizar HTTPS, "
                "excepto en el entorno de desarrollo local."
            )


        if not self.token:
            raise MecodexAuthenticationError(
                "El token de Mecodex no está configurado."
            )

    def obtener_estado_cuenta(self):
        """
        Consulta el estado de cuentas por cobrar
        del tenant autorizado.
        """

        url = f"{self.base_url}{self.endpoint}"

        headers = {
            "token": self.token,
            "Accept": "application/json"
        }

        try:

            response = requests.get(
                url,
                headers=headers,
                timeout=self.timeout,
                allow_redirects=False
            )

        except requests.exceptions.Timeout as exc:

            raise MecodexAPIError(
                "Tiempo de espera agotado al consultar Mecodex."
            ) from exc

        except requests.exceptions.RequestException as exc:

            raise MecodexAPIError(
                "No fue posible establecer conexión con Mecodex."
            ) from exc

        if response.status_code == 401:

            raise MecodexAuthenticationError(
                "Token inválido, ausente o vencido."
            )

        if response.status_code == 400:

            raise MecodexTenantError(
                "No se encontró la información del tenant."
            )

        if response.status_code != 200:

            raise MecodexAPIError(
                f"Error de Mecodex: HTTP {response.status_code}"
            )

        try:

            data = response.json()

        except ValueError as exc:

            raise MecodexAPIError(
                "Mecodex devolvió una respuesta JSON inválida."
            ) from exc

        if not isinstance(data, dict):
            raise MecodexAPIError(
                "Formato de respuesta inesperado."
            )

        if data.get("status") is not True:

            raise MecodexAPIError(
                "La consulta no fue procesada correctamente."
            )

        campos_requeridos = {
            "fecha_hora",
            "empresa",
            "clientes"
        }

        if not campos_requeridos.issubset(data):

            raise MecodexAPIError(
                "La respuesta no cumple el contrato esperado."
            )

        if not isinstance(data["empresa"], dict):
            raise MecodexAPIError(
                "Formato de empresa inválido."
            )

        if not isinstance(data["clientes"], list):
            raise MecodexAPIError(
                "Formato de clientes inválido."
            )

        if not all(
            isinstance(cliente, dict)
            and "id_cliente" in cliente
            and isinstance(cliente.get("en_mora"), bool)
            and isinstance(cliente.get("creditos"), list)
            for cliente in data["clientes"]
        ):
            raise MecodexAPIError(
                "La información de clientes no cumple el contrato."
            )

        logger.info(
            "Consulta de Mecodex exitosa. Clientes recuperados: %s",
            len(data["clientes"])
        )

        return data

    def obtener_clientes_en_mora(self, estado_cuenta=None):
        """
        Filtra los clientes que presentan mora
        según las reglas de negocio de Mecodex.
        """

        if estado_cuenta is None:
            estado_cuenta = self.obtener_estado_cuenta()

        return [
            cliente
            for cliente in estado_cuenta["clientes"]
            if cliente["en_mora"] is True
        ]

    def obtener_cliente(self, id_cliente, estado_cuenta=None):
        """
        Obtiene la información de un cliente específico
        dentro del estado de cuentas por cobrar.
        """

        if estado_cuenta is None:
            estado_cuenta = self.obtener_estado_cuenta()

        for cliente in estado_cuenta["clientes"]:

            if str(cliente["id_cliente"]) == str(id_cliente):

                return cliente

        return None

    def obtener_creditos_en_mora(self, cliente):
        """
        Obtiene los créditos en mora de un cliente.
        """

        return [
            credito
            for credito in cliente.get("creditos", [])
            if credito.get("en_mora") is True
        ]
