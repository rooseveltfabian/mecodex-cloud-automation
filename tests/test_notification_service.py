import os
import hashlib

from unittest.mock import Mock

import pytest

from services.email_service import (
    EmailService,
    EmailDeliveryError,
    EmailDeliveryUncertainError,
)
from services.notification_service import (
    NotificationService,
    NotificationError,
)
from services.account_statement_service import (
    AccountStatementService,
)


@pytest.fixture
def estado_cuenta_prueba():

    return {
        "status": True,
        "fecha_hora": "2026-12-20 18:30:00",
        "empresa": {
            "nombre": "Mecodex Empresa Demo",
            "documento": "DEMO-NOTIFICATION",
        },
        "clientes": [
            {
                "id_cliente": "DEMO-001",
                "nombre": "Cliente de prueba",
                "documento": "DEMO-001",
                "correo": "cliente@example.com",
                "en_mora": True,
                "total_deuda": 500000,
                "total_mora": 200000,
                "total_facturas_pendientes": 1,
                "creditos_mora": 1,
                "creditos": [
                    {
                        "numero_venta": "V-001",
                        "fecha_vencimiento": "2026-11-30",
                        "saldo": 500000,
                        "cuotas_atrasadas": 2,
                        "dias_atraso": 20,
                        "valor_mora": 200000,
                        "en_mora": True,
                    }
                ],
            }
        ],
    }


@pytest.mark.integration
def test_procesar_notificacion(
    estado_cuenta_prueba,
    monkeypatch,
):

    # 1. Generar y almacenar estado de cuenta

    account_service = AccountStatementService()

    resultado = account_service.generar_estado_cuenta(
        id_cliente="DEMO-001",
        estado_cuenta=estado_cuenta_prueba,
    )

    assert resultado["estado_correo"] == "PENDIENTE"

    registro_key = resultado["registro_key"]

    print("\n=== INTEGRACIÓN DE NOTIFICACIONES ===")

    print("Estado de cuenta generado y almacenado.")

    # 2. Simular aceptación por Gmail SMTP

    email_service = EmailService()

    assert email_service.test_mode is True

    enviar_mock = Mock(
        return_value={
            "estado": "ENVIADO",
            "message_id": "<demo@mecodex.example>",
            "modo_prueba": True,
        }
    )

    monkeypatch.setattr(
        email_service,
        "enviar_estado_cuenta",
        enviar_mock,
    )

    # 3. Crear servicio de notificaciones

    notification_service = NotificationService(
        storage_service=account_service.storage,
        email_service=email_service,
    )

    # 4. Procesar notificación

    registro = notification_service.enviar_estado_cuenta(
        registro_key=registro_key,
        destinatario="cliente@example.com",
        nombre_cliente="Cliente de prueba",
        nombre_empresa="Mecodex Empresa Demo",
    )

    assert registro["estado_correo"] == "ENVIADO"

    assert registro["message_id"]

    assert registro["intentos_envio"] == 1

    assert registro["modo_prueba"] is True

    enviar_mock.assert_called_once()

    print("PDF recuperado desde Amazon S3.")

    print("Integridad del documento validada.")

    print("Envío SMTP simulado correctamente.")

    # 5. Verificar actualización del registro JSON

    registro_almacenado = (
        notification_service.obtener_registro(
            registro_key
        )
    )

    assert (
        registro_almacenado["estado_correo"]
        == "ENVIADO"
    )

    assert registro_almacenado == registro

    print("Registro JSON actualizado correctamente.")

    # 6. Intentar realizar un segundo envío

    with pytest.raises(NotificationError):

        notification_service.enviar_estado_cuenta(
            registro_key=registro_key,
            destinatario="cliente@example.com",
            nombre_cliente="Cliente de prueba",
            nombre_empresa="Mecodex Empresa Demo",
        )

    enviar_mock.assert_called_once()

    print("Segundo intento de envío bloqueado.")

    print("Control de duplicados secuenciales validado.")

    print(f"Documento ID: {registro['documento_id']}")

    print(f"Estado: {registro['estado_correo']}")

    print(f"Registro: {registro_key}")

    print("\nPrueba de notificación completada.")



@pytest.mark.integration
@pytest.mark.parametrize(
    "error_simulado, estado_esperado",
    [
        (
            EmailDeliveryError(
                "Rechazo SMTP simulado."
            ),
            "ERROR_ENVIO",
        ),
        (
            EmailDeliveryUncertainError(
                "Conexión interrumpida durante el envío."
            ),
            "ENVIO_INCIERTO",
        ),
    ],
)
def test_manejo_errores_notificacion(
    estado_cuenta_prueba,
    monkeypatch,
    error_simulado,
    estado_esperado,
):

    account_service = AccountStatementService()

    resultado = account_service.generar_estado_cuenta(
        id_cliente="DEMO-001",
        estado_cuenta=estado_cuenta_prueba,
    )

    registro_key = resultado["registro_key"]

    email_service = EmailService()

    assert email_service.test_mode is True

    enviar_mock = Mock(
        side_effect=error_simulado
    )

    monkeypatch.setattr(
        email_service,
        "enviar_estado_cuenta",
        enviar_mock,
    )

    notification_service = NotificationService(
        storage_service=account_service.storage,
        email_service=email_service,
    )

    parametros = {
        "registro_key": registro_key,
        "destinatario": "cliente@example.com",
        "nombre_cliente": "Cliente de prueba",
        "nombre_empresa": "Mecodex Empresa Demo",
    }

    print("\n=== MANEJO DE ERRORES SMTP ===")

    # Simular el error durante el envío

    with pytest.raises(type(error_simulado)):

        notification_service.enviar_estado_cuenta(
            **parametros
        )

    registro = notification_service.obtener_registro(
        registro_key
    )

    assert registro["estado_correo"] == estado_esperado

    assert registro["intentos_envio"] == 1

    enviar_mock.assert_called_once()

    print(f"Estado registrado: {estado_esperado}")

    # Verificar comportamiento de los reintentos

    if estado_esperado == "ENVIO_INCIERTO":

        with pytest.raises(NotificationError):

            notification_service.enviar_estado_cuenta(
                **parametros
            )

        enviar_mock.assert_called_once()

        print("Reintento de envío incierto bloqueado.")

    else:

        enviar_mock.side_effect = None

        enviar_mock.return_value = {
            "estado": "ENVIADO",
            "message_id": "<reintento@mecodex.example>",
            "modo_prueba": True,
        }

        registro = notification_service.enviar_estado_cuenta(
            **parametros
        )

        assert registro["estado_correo"] == "ENVIADO"

        assert registro["intentos_envio"] == 2

        assert enviar_mock.call_count == 2

        assert (
            notification_service.obtener_registro(
                registro_key
            ) == registro
        )

        print("Reintento después de error confirmado exitoso.")

    print("Manejo de errores validado correctamente.")



@pytest.mark.integration
def test_notificacion_sin_correo(
    estado_cuenta_prueba,
    monkeypatch,
):

    estado_cuenta_prueba["clientes"][0]["correo"] = ""

    account_service = AccountStatementService()

    resultado = account_service.generar_estado_cuenta(
        id_cliente="DEMO-001",
        estado_cuenta=estado_cuenta_prueba,
    )

    assert resultado["estado_correo"] == "SIN_CORREO"

    email_service = EmailService()

    enviar_mock = Mock()

    monkeypatch.setattr(
        email_service,
        "enviar_estado_cuenta",
        enviar_mock,
    )

    notification_service = NotificationService(
        storage_service=account_service.storage,
        email_service=email_service,
    )

    with pytest.raises(NotificationError):

        notification_service.enviar_estado_cuenta(
            registro_key=resultado["registro_key"],
            destinatario="",
            nombre_cliente="Cliente de prueba",
            nombre_empresa="Mecodex Empresa Demo",
        )

    enviar_mock.assert_not_called()

    registro = notification_service.obtener_registro(
        resultado["registro_key"]
    )

    assert registro["estado_correo"] == "SIN_CORREO"

    print("\n=== CLIENTE SIN CORREO ===")

    print("Envío bloqueado correctamente.")

    print("Estado SIN_CORREO conservado.")



@pytest.mark.integration
def test_notificacion_pdf_integridad_invalida(
    estado_cuenta_prueba,
    monkeypatch,
):

    account_service = AccountStatementService()

    resultado = account_service.generar_estado_cuenta(
        id_cliente="DEMO-001",
        estado_cuenta=estado_cuenta_prueba,
    )

    registro_key = resultado["registro_key"]

    email_service = EmailService()

    enviar_mock = Mock()

    monkeypatch.setattr(
        email_service,
        "enviar_estado_cuenta",
        enviar_mock,
    )

    notification_service = NotificationService(
        storage_service=account_service.storage,
        email_service=email_service,
    )

    registro = notification_service.obtener_registro(
        registro_key
    )

    # Simular inconsistencia en los metadatos

    registro["pdf"]["sha256"] = "0" * 64

    notification_service.actualizar_registro(
        registro_key,
        registro,
    )

    with pytest.raises(
        NotificationError,
        match="integridad del PDF",
    ):

        notification_service.enviar_estado_cuenta(
            registro_key=registro_key,
            destinatario="cliente@example.com",
            nombre_cliente="Cliente de prueba",
            nombre_empresa="Mecodex Empresa Demo",
        )

    enviar_mock.assert_not_called()

    registro_final = notification_service.obtener_registro(
        registro_key
    )

    assert registro_final["estado_correo"] == "PENDIENTE"

    print("\n=== INTEGRIDAD DEL DOCUMENTO ===")

    print("Inconsistencia SHA-256 detectada.")

    print("Envío bloqueado correctamente.")

    print("No se enviaron correos electrónicos.")



@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_EMAIL_SEND_TEST") != "true",
    reason="El envío real requiere autorización explícita.",
)
def test_notificacion_e2e_smtp_real(
    estado_cuenta_prueba,
):

    print("\n=== FLUJO INTEGRAL S3 - GMAIL SMTP ===")

    # 1. Validar configuración segura de envío

    email_service = EmailService()

    assert email_service.test_mode is True

    assert email_service.test_recipient

    print("Modo seguro de pruebas: ACTIVADO")

    # 2. Generar estado de cuenta

    account_service = AccountStatementService()

    resultado = account_service.generar_estado_cuenta(
        id_cliente="DEMO-001",
        estado_cuenta=estado_cuenta_prueba,
    )

    assert resultado["estado"] == "GENERADO"

    assert resultado["estado_correo"] == "PENDIENTE"

    registro_key = resultado["registro_key"]

    print("Estado de cuenta generado correctamente.")

    print("PDF y registro JSON almacenados en S3.")

    # 3. Crear servicio de notificaciones

    notification_service = NotificationService(
        storage_service=account_service.storage,
        email_service=email_service,
    )

    cliente = estado_cuenta_prueba["clientes"][0]

    empresa = estado_cuenta_prueba["empresa"]

    parametros = {
        "registro_key": registro_key,
        "destinatario": cliente["correo"],
        "nombre_cliente": cliente["nombre"],
        "nombre_empresa": empresa["nombre"],
    }

    # 4. Ejecutar envío real mediante Gmail SMTP

    registro = notification_service.enviar_estado_cuenta(
        **parametros
    )

    assert registro["estado_correo"] == "ENVIADO"

    assert registro["message_id"]

    assert registro["modo_prueba"] is True

    assert registro["intentos_envio"] == 1

    assert registro["fecha_envio"]

    print("Correo aceptado correctamente por Gmail SMTP.")

    # 5. Verificar actualización del registro en S3

    registro_almacenado = (
        notification_service.obtener_registro(
            registro_key
        )
    )

    assert registro_almacenado == registro

    print("Registro JSON actualizado correctamente.")

    # 6. Verificar integridad del documento

    pdf_content = account_service.storage.download_file(
        registro["pdf"]["key"]
    )

    pdf_hash = hashlib.sha256(
        pdf_content
    ).hexdigest()

    assert pdf_hash == registro["pdf"]["sha256"]

    assert len(pdf_content) == registro["pdf"]["size"]

    print("Integridad del documento verificada.")

    # 7. Validar bloqueo de envío duplicado

    with pytest.raises(
        NotificationError,
        match="No se permite el envío",
    ):

        notification_service.enviar_estado_cuenta(
            **parametros
        )

    registro_final = (
        notification_service.obtener_registro(
            registro_key
        )
    )

    assert registro_final == registro

    assert registro_final["intentos_envio"] == 1

    print("Segundo intento de envío bloqueado.")

    # 8. Presentar resultados

    print("\n=== RESULTADO DEL PROCESAMIENTO ===")

    print(f"Documento ID: {registro['documento_id']}")

    print(f"Bucket: {registro['pdf']['bucket']}")

    print(f"PDF: {registro['pdf']['key']}")

    print(f"Registro: {registro_key}")

    print(f"Tamaño PDF: {len(pdf_content)} bytes")

    print(f"SHA-256: {pdf_hash}")

    print(f"Message-ID: {registro['message_id']}")

    print(f"Fecha de envío: {registro['fecha_envio']}")

    print(f"Intentos: {registro['intentos_envio']}")

    print(f"Estado: {registro['estado_correo']}")

    print("\nFlujo integral completado correctamente.")
