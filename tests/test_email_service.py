
import os
import hashlib

import pytest

from services.email_service import EmailService
from services.pdf_service import PDFService


@pytest.fixture
def datos_prueba():

    return {
        "empresa": {
            "nombre": "Mecodex Empresa Demo",
            "documento": "DEMO-001",
            "direccion": "Dirección de prueba",
        },
        "cliente": {
            "id_cliente": "DEMO-EMAIL",
            "nombre": "Cliente de prueba",
            "documento": "DEMO-002",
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
                    "dias_atraso": 20,
                    "valor_mora": 200000,
                    "en_mora": True,
                }
            ],
        },
        "fecha_hora": "2026-12-20 18:30:00",
    }


@pytest.fixture
def pdf_prueba(datos_prueba):

    service = PDFService()

    return service.generar_estado_cuenta(
        empresa=datos_prueba["empresa"],
        cliente=datos_prueba["cliente"],
        fecha_hora=datos_prueba["fecha_hora"],
    )


def test_construir_mensaje(
    monkeypatch,
    datos_prueba,
    pdf_prueba,
):

    # Configuración ficticia para prueba local
    monkeypatch.setenv(
        "SMTP_USER", "remitente@example.com"
    )

    monkeypatch.setenv(
        "SMTP_PASSWORD", "password-ficticio"
    )

    monkeypatch.setenv(
        "EMAIL_TEST_MODE", "true"
    )

    monkeypatch.setenv(
        "TEST_RECIPIENT", "pruebas@example.com"
    )

    service = EmailService()

    mensaje = service.construir_mensaje(
        destinatario=datos_prueba["cliente"]["correo"],
        nombre_cliente=datos_prueba["cliente"]["nombre"],
        nombre_empresa=datos_prueba["empresa"]["nombre"],
        fecha_corte=datos_prueba["fecha_hora"],
        pdf_content=pdf_prueba,
        nombre_archivo="estado_cuenta_demo.pdf",
    )

    print("\n=== CONSTRUCCIÓN DEL MENSAJE ===")

    # Verificar redirección del destinatario
    assert str(mensaje["To"]) == "cliente@example.com"

    assert str(mensaje["Subject"]).startswith(
        "[PRUEBA]"
    )

    assert mensaje["Message-ID"]

    print("Modo seguro de pruebas validado.")
    print("Asunto y destinatario verificados.")

    # Verificar archivo adjunto
    adjuntos = list(mensaje.iter_attachments())

    assert len(adjuntos) == 1

    adjunto = adjuntos[0]

    assert adjunto.get_filename() == (
        "estado_cuenta_demo.pdf"
    )

    assert adjunto.get_content_type() == (
        "application/pdf"
    )

    assert adjunto.get_payload(
        decode=True
    ) == pdf_prueba

    print("Archivo PDF adjunto correctamente.")
    print("Integridad del archivo adjunto verificada.")
    print("No se enviaron correos electrónicos.")


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_EMAIL_SEND_TEST") != "true",
    reason="El envío real requiere autorización explícita.",
)
def test_enviar_estado_cuenta(
    datos_prueba,
    pdf_prueba,
):

    service = EmailService()

    assert service.test_mode is True

    assert service.test_recipient

    print("\n=== ENVÍO DE ESTADO DE CUENTA ===")

    print("Modo de pruebas: ACTIVADO")
    print(f"Tamaño PDF: {len(pdf_prueba)} bytes")

    pdf_hash = hashlib.sha256(
        pdf_prueba
    ).hexdigest()

    print(f"SHA-256: {pdf_hash}")

    resultado = service.enviar_estado_cuenta(
        destinatario=datos_prueba["cliente"]["correo"],
        nombre_cliente=datos_prueba["cliente"]["nombre"],
        nombre_empresa=datos_prueba["empresa"]["nombre"],
        fecha_corte=datos_prueba["fecha_hora"],
        pdf_content=pdf_prueba,
        nombre_archivo="estado_cuenta_demo.pdf",
    )

    assert resultado["estado"] == "ENVIADO"

    assert resultado["message_id"]

    assert resultado["modo_prueba"] is True

    print("Correo aceptado correctamente por Gmail SMTP.")

    print(f"Message-ID: {resultado['message_id']}")

    print(f"Estado: {resultado['estado']}")

    print("\nPrueba de envío completada correctamente.")
