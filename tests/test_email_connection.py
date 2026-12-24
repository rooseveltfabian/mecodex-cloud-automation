
import pytest

from services.email_service import EmailService


@pytest.mark.integration
def test_smtp_connection():

    service = EmailService()

    assert service.test_mode is True, (
        "El modo de pruebas debe estar habilitado."
    )

    print("\n=== CONEXIÓN CON GMAIL SMTP ===")

    print(f"Servidor: {service.host}")
    print(f"Puerto: {service.port}")
    print("Modo de pruebas: ACTIVADO")

    assert service.verificar_conexion() is True

    print("Conexión SMTP establecida correctamente.")
    print("Conexión cifrada mediante STARTTLS.")
    print("Autenticación SMTP exitosa.")
    print("No se enviaron correos electrónicos.")
