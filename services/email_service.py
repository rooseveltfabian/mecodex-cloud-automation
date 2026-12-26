
import os
import ssl
import logging
import smtplib

from email.message import EmailMessage
from email.utils import make_msgid

from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)


class EmailServiceError(Exception):
    """Error general del servicio de correo."""


class EmailConfigurationError(EmailServiceError):
    """Configuración SMTP inválida o incompleta."""


class EmailDeliveryError(EmailServiceError):
    """Error confirmado durante el envío."""


class EmailDeliveryUncertainError(EmailServiceError):
    """No fue posible confirmar el resultado del envío."""


class EmailService:

    def __init__(self):

        self.host = os.getenv(
            "SMTP_HOST", "smtp.gmail.com"
        )

        self.port = int(
            os.getenv("SMTP_PORT", "587")
        )

        self.user = os.getenv("SMTP_USER", "")

        self.password = os.getenv(
            "SMTP_PASSWORD", ""
        )

        self.timeout = int(
            os.getenv("SMTP_TIMEOUT", "30")
        )

        test_mode = os.getenv(
            "EMAIL_TEST_MODE", "true"
        ).strip().lower()

        if test_mode not in ("true", "false"):
            raise EmailConfigurationError(
                "EMAIL_TEST_MODE debe ser true o false."
            )

        self.test_mode = test_mode == "true"


        if not self.user or not self.password:
            raise EmailConfigurationError(
                "Las credenciales SMTP no están configuradas."
            )



    def resolver_destinatario(self, destinatario):
        """
        Valida y conserva el correo electrónico recibido
        desde Mecodex, sin redireccionarlo.
        """

        if not isinstance(destinatario, str):
            raise EmailServiceError(
                "El destinatario no es válido."
            )

        destinatario = destinatario.strip()

        if (
            destinatario.count("@") != 1
            or any(
                caracter.isspace()
                for caracter in destinatario
            )
            or any(
                caracter in destinatario
                for caracter in ",;<>"
            )
        ):
            raise EmailServiceError(
                "El destinatario no es válido."
            )

        usuario, dominio = destinatario.split("@")

        if (
            not usuario
            or not dominio
            or "." not in dominio
            or dominio.startswith(".")
            or dominio.endswith(".")
        ):
            raise EmailServiceError(
                "El destinatario no es válido."
            )

        return destinatario


    def construir_mensaje(
        self,
        destinatario,
        nombre_cliente,
        nombre_empresa,
        fecha_corte,
        pdf_content,
        nombre_archivo="estado_cuenta.pdf",
    ):

        destinatario_final = self.resolver_destinatario(
            destinatario
        )

        if (
            not isinstance(pdf_content, bytes)
            or not pdf_content.startswith(b"%PDF-")
        ):
            raise EmailServiceError(
                "El archivo adjunto no es un PDF válido."
            )

        mensaje = EmailMessage()

        mensaje["From"] = self.user
        mensaje["To"] = destinatario_final
        mensaje["Message-ID"] = make_msgid()

        asunto = f"Estado de cuenta - {nombre_empresa}"

        if self.test_mode:
            asunto = f"[PRUEBA] {asunto}"

        mensaje["Subject"] = asunto

        cuerpo = (
            f"Apreciado(a) {nombre_cliente}:\n\n"
            "Cordial saludo.\n\n"
            f"Adjuntamos su estado de cuenta con corte al "
            f"{fecha_corte}, en el cual podrá consultar "
            "el detalle de sus obligaciones pendientes.\n\n"
            "Agradecemos revisar la información y gestionar "
            "oportunamente el pago de las cuotas vencidas.\n\n"
            "En caso de haber realizado algún pago "
            "recientemente, agradecemos comunicarse con "
            "nosotros para realizar la validación "
            "correspondiente.\n\n"
            "Cordialmente,\n\n"
            f"{nombre_empresa}\n\n"
            "Este mensaje ha sido generado "
            "automáticamente mediante Mecodex."
        )

        if self.test_mode:
            cuerpo = (
                "MENSAJE DE PRUEBA - MECODEX\n\n"
                + cuerpo
            )

        mensaje.set_content(cuerpo)

        mensaje.add_attachment(
            pdf_content,
            maintype="application",
            subtype="pdf",
            filename=nombre_archivo,
        )

        return mensaje

    def _conectar(self):

        contexto_ssl = ssl.create_default_context()

        servidor = smtplib.SMTP(
            self.host,
            self.port,
            timeout=self.timeout,
        )

        try:
            servidor.ehlo()

            servidor.starttls(
                context=contexto_ssl
            )

            servidor.ehlo()

            servidor.login(
                self.user,
                self.password,
            )

            return servidor

        except Exception:
            servidor.close()
            raise

    def verificar_conexion(self):

        servidor = None

        try:
            servidor = self._conectar()

            codigo, _ = servidor.noop()

            if codigo != 250:
                raise EmailServiceError(
                    "El servidor SMTP no respondió correctamente."
                )

            logger.info(
                "Conexión SMTP verificada correctamente."
            )

            return True

        except (smtplib.SMTPException, OSError) as exc:
            raise EmailDeliveryError(
                "No fue posible establecer la conexión SMTP."
            ) from exc

        finally:
            if servidor is not None:
                servidor.close()

    def enviar_estado_cuenta(
        self,
        destinatario,
        nombre_cliente,
        nombre_empresa,
        fecha_corte,
        pdf_content,
        nombre_archivo="estado_cuenta.pdf",
    ):

        mensaje = self.construir_mensaje(
            destinatario=destinatario,
            nombre_cliente=nombre_cliente,
            nombre_empresa=nombre_empresa,
            fecha_corte=fecha_corte,
            pdf_content=pdf_content,
            nombre_archivo=nombre_archivo,
        )

        servidor = None

        try:
            servidor = self._conectar()

        except (smtplib.SMTPException, OSError) as exc:
            raise EmailDeliveryError(
                "Error de conexión o autenticación SMTP."
            ) from exc

        try:
            rechazados = servidor.send_message(
                mensaje,
                from_addr=self.user,
                to_addrs=[mensaje["To"]],
            )

            if rechazados:
                raise EmailDeliveryError(
                    "El destinatario fue rechazado."
                )

        except (
            smtplib.SMTPRecipientsRefused,
            smtplib.SMTPSenderRefused,
            smtplib.SMTPDataError,
        ) as exc:
            raise EmailDeliveryError(
                "El servidor SMTP rechazó el envío."
            ) from exc

        except (smtplib.SMTPException, OSError) as exc:
            raise EmailDeliveryUncertainError(
                "No fue posible confirmar el resultado "
                "del envío. No reintentar automáticamente."
            ) from exc

        finally:
            servidor.close()

        logger.info(
            "Mensaje aceptado por SMTP. Message-ID: %s",
            mensaje["Message-ID"],
        )

        return {
            "estado": "ENVIADO",
            "message_id": mensaje["Message-ID"],
            "modo_prueba": self.test_mode,
        }
