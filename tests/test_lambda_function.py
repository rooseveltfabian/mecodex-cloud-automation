
import json
import importlib

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import hashlib

from services.storage_service import StorageService
from services.mecodex_api import MecodexAPI


lambda_module = importlib.import_module(
    "lambda.lambda_function"
)

EMPRESA_DOCUMENTO = "1116555111"
CLIENTE_ID = "2"


@pytest.fixture
def contexto_lambda():

    return SimpleNamespace(
        aws_request_id="lambda-test-001"
    )


@pytest.mark.integration
def test_lambda_consultar_cartera(
    contexto_lambda,
):

    evento = {
        "operacion": "consultar_cartera"
    }

    respuesta = lambda_module.lambda_handler(
        evento,
        contexto_lambda,
    )

    print("\n=== LAMBDA - CONSULTA DE CARTERA ===")

    print(
        json.dumps(
            respuesta,
            indent=4,
            ensure_ascii=False,
        )
    )

    assert respuesta["status"] is True

    assert respuesta["operacion"] == (
        "consultar_cartera"
    )

    assert respuesta["request_id"] == (
        "lambda-test-001"
    )

    resultado = respuesta["resultado"]

    assert (
        resultado["total_clientes_con_saldo"]
        >= resultado["total_clientes_en_mora"]
        >= 0
    )

    assert resultado["total_creditos_en_mora"] >= 0

    assert (
        resultado["clientes_en_mora_con_correo"]
        + resultado["clientes_en_mora_sin_correo"]
        == resultado["total_clientes_en_mora"]
    )

    print("\nConsulta desde lambda_handler exitosa.")


@pytest.mark.parametrize(
    "evento",
    [
        None,
        [],
        {},
        {"operacion": 123},
        {"operacion": []},
        {"operacion": "operacion_inexistente"},
    ],
)
def test_lambda_evento_invalido(
    evento,
    contexto_lambda,
):

    respuesta = lambda_module.lambda_handler(
        evento,
        contexto_lambda,
    )

    assert respuesta["status"] is False

    assert respuesta["error"]["codigo"] == (
        "OPERACION_INVALIDA"
    )

    assert respuesta["request_id"] == (
        "lambda-test-001"
    )


def test_lambda_error_procesamiento(
    contexto_lambda,
    monkeypatch,
):

    consulta_mock = Mock(
        side_effect=RuntimeError(
            "Error de conexión simulado."
        )
    )

    monkeypatch.setitem(
        lambda_module.OPERACIONES,
        "consultar_cartera",
        consulta_mock,
    )

    respuesta = lambda_module.lambda_handler(
        {"operacion": "consultar_cartera"},
        contexto_lambda,
    )

    assert respuesta["status"] is False

    assert respuesta["error"]["codigo"] == (
        "ERROR_PROCESAMIENTO"
    )

    assert respuesta["request_id"] == (
        "lambda-test-001"
    )

    assert "Error de conexión simulado" not in (
        json.dumps(respuesta)
    )

    consulta_mock.assert_called_once()

    print("\nManejo de errores validado.")



@pytest.mark.integration
def test_lambda_generar_estado_cuenta(
    contexto_lambda,
):

    evento = {
        "operacion": "generar_estado_cuenta",
        "id_cliente": CLIENTE_ID,
    }

    respuesta = lambda_module.lambda_handler(
        evento,
        contexto_lambda,
    )

    print("\n=== LAMBDA - GENERACIÓN ESTADO DE CUENTA ===")

    print(
        json.dumps(
            respuesta,
            indent=4,
            ensure_ascii=False,
        )
    )

    assert respuesta["status"] is True, respuesta

    assert respuesta["operacion"] == (
        "generar_estado_cuenta"
    )

    resultado = respuesta["resultado"]

    assert resultado["estado"] == "GENERADO"

    assert resultado["estado_correo"] == "PENDIENTE"

    assert resultado["id_cliente"] == CLIENTE_ID

    assert resultado["documento_id"]

    storage = StorageService()

    # Verificar almacenamiento

    assert storage.file_exists(
        resultado["pdf"]["key"]
    )

    assert storage.file_exists(
        resultado["registro_key"]
    )

    print("PDF y registro JSON almacenados correctamente.")

    # Verificar integridad del PDF

    pdf_content = storage.download_file(
        resultado["pdf"]["key"]
    )

    assert pdf_content.startswith(b"%PDF-")

    assert len(pdf_content) == (
        resultado["pdf"]["size"]
    )

    assert hashlib.sha256(
        pdf_content
    ).hexdigest() == resultado["pdf"]["sha256"]

    print("Integridad del documento validada.")

    # Verificar registro JSON

    registro = json.loads(
        storage.download_file(
            resultado["registro_key"]
        ).decode("utf-8")
    )

    assert registro["documento_id"] == (
        resultado["documento_id"]
    )

    assert registro["estado"] == "GENERADO"

    assert registro["estado_correo"] == "PENDIENTE"

    print("Registro de procesamiento validado.")

    print("\nGeneración desde lambda_handler exitosa.")



@pytest.mark.parametrize(
    "id_cliente",
    [
        None,
        "",
        "   ",
        True,
        [],
        {},
        "CLIENTE-REAL",
    ],
)
def test_lambda_generar_cliente_invalido(
    id_cliente,
    contexto_lambda,
    monkeypatch,
):

    service_mock = Mock()

    monkeypatch.setattr(
        lambda_module,
        "AccountStatementService",
        service_mock,
    )

    evento = {
        "operacion": "generar_estado_cuenta",
        "id_cliente": id_cliente,
    }

    respuesta = lambda_module.lambda_handler(
        evento,
        contexto_lambda,
    )

    assert respuesta["status"] is False

    assert respuesta["error"]["codigo"] == (
        "OPERACION_INVALIDA"
    )

    service_mock.assert_not_called()



@pytest.mark.integration
def test_lambda_enviar_estado_cuenta(
    contexto_lambda,
    monkeypatch,
):

    # 1. Generar documento

    respuesta_generacion = (
        lambda_module.lambda_handler(
            {
                "operacion": "generar_estado_cuenta",
                "id_cliente": CLIENTE_ID,
            },
            contexto_lambda,
        )
    )

    assert respuesta_generacion["status"] is True

    generacion = respuesta_generacion["resultado"]

    # 2. Simular aceptación por SMTP

    envio_mock = Mock(
        return_value={
            "estado": "ENVIADO",
            "message_id": "<lambda-demo@mecodex.example>",
            "modo_prueba": True,
        }
    )

    monkeypatch.setattr(
        lambda_module.EmailService,
        "enviar_estado_cuenta",
        envio_mock,
    )

    # 3. Invocar operación de envío

    evento = {
        "operacion": "enviar_estado_cuenta",
        "registro_key": generacion["registro_key"],
    }

    respuesta = lambda_module.lambda_handler(
        evento,
        contexto_lambda,
    )

    print("\n=== LAMBDA - ENVÍO ESTADO DE CUENTA ===")

    print(
        json.dumps(
            respuesta,
            indent=4,
            ensure_ascii=False,
        )
    )

    assert respuesta["status"] is True, respuesta

    resultado = respuesta["resultado"]

    assert resultado["estado_correo"] == "ENVIADO"

    assert resultado["intentos_envio"] == 1

    assert resultado["modo_prueba"] is True

    assert resultado["documento_id"] == (
        generacion["documento_id"]
    )

    envio_mock.assert_called_once()


    api = MecodexAPI()

    cliente = api.obtener_cliente(CLIENTE_ID)

    assert cliente is not None

    correo_esperado = cliente["correo"].strip()

    argumentos_envio = envio_mock.call_args.kwargs

    assert argumentos_envio["destinatario"] == correo_esperado

    assert argumentos_envio["nombre_cliente"] == (
        cliente["nombre"]
    )

    assert argumentos_envio["pdf_content"].startswith(
        b"%PDF-"
    )


    # 4. Validar registro almacenado

    storage = StorageService()

    registro = json.loads(
        storage.download_file(
            generacion["registro_key"]
        ).decode("utf-8")
    )

    assert registro["estado_correo"] == "ENVIADO"

    assert registro["message_id"] == (
        resultado["message_id"]
    )

    # 5. Intentar envío duplicado

    respuesta_duplicada = (
        lambda_module.lambda_handler(
            evento,
            contexto_lambda,
        )
    )

    assert respuesta_duplicada["status"] is False

    assert (
        respuesta_duplicada["error"]["codigo"]
        == "OPERACION_INVALIDA"
    )

    envio_mock.assert_called_once()

    print("Envío simulado correctamente.")

    print("Registro JSON actualizado.")

    print("Envío duplicado bloqueado.")



@pytest.mark.integration
def test_lambda_generar_y_enviar(
    contexto_lambda,
    monkeypatch,
):

    envio_mock = Mock(
        return_value={
            "estado": "ENVIADO",
            "message_id": "<lambda-e2e@mecodex.example>",
            "modo_prueba": True,
        }
    )

    monkeypatch.setattr(
        lambda_module.EmailService,
        "enviar_estado_cuenta",
        envio_mock,
    )

    evento = {
        "operacion": "generar_y_enviar",
        "id_cliente": CLIENTE_ID,
    }

    respuesta = lambda_module.lambda_handler(
        evento,
        contexto_lambda,
    )

    print("\n=== LAMBDA - GENERACIÓN Y ENVÍO ===")

    print(
        json.dumps(
            respuesta,
            indent=4,
            ensure_ascii=False,
        )
    )

    assert respuesta["status"] is True, respuesta

    resultado = respuesta["resultado"]

    assert resultado["procesamiento_completo"] is True

    generacion = resultado["generacion"]

    envio = resultado["envio"]

    assert generacion["estado"] == "GENERADO"

    assert envio["estado_correo"] == "ENVIADO"

    assert generacion["documento_id"] == (
        envio["documento_id"]
    )

    assert generacion["registro_key"] == (
        envio["registro_key"]
    )

    envio_mock.assert_called_once()

    storage = StorageService()

    registro = json.loads(
        storage.download_file(
            generacion["registro_key"]
        ).decode("utf-8")
    )

    assert registro["estado_correo"] == "ENVIADO"

    assert registro["intentos_envio"] == 1

    print("Generación y envío integral validados.")




@pytest.mark.integration
def test_lambda_generar_y_enviar_fallo_parcial(
    contexto_lambda,
    monkeypatch,
):

    from services.email_service import (
        EmailDeliveryError,
    )

    envio_mock = Mock(
        side_effect=EmailDeliveryError(
            "Error SMTP simulado."
        )
    )

    monkeypatch.setattr(
        lambda_module.EmailService,
        "enviar_estado_cuenta",
        envio_mock,
    )

    respuesta = lambda_module.lambda_handler(
        {
            "operacion": "generar_y_enviar",
            "id_cliente": CLIENTE_ID,
        },
        contexto_lambda,
    )

    assert respuesta["status"] is False

    resultado = respuesta["resultado"]

    assert resultado["procesamiento_completo"] is False

    assert resultado["envio"] is None

    generacion = resultado["generacion"]

    assert generacion["estado"] == "GENERADO"

    storage = StorageService()

    assert storage.file_exists(
        generacion["pdf"]["key"]
    )

    registro = json.loads(
        storage.download_file(
            generacion["registro_key"]
        ).decode("utf-8")
    )

    assert registro["estado_correo"] == "ERROR_ENVIO"

    assert registro["intentos_envio"] == 1

    envio_mock.assert_called_once()

    print("\n=== LAMBDA - FALLO PARCIAL ===")

    print("Documento PDF conservado.")

    print("Error de envío registrado.")

    print("Referencia del documento recuperable.")




@pytest.mark.parametrize(
    "registro_key",
    [
        None,
        "",
        True,
        [],
        "records/EMPRESA-REAL/CLIENTE-REAL/documento.json",
        "records/DEMO-LAMBDA/../../documento.json",
        "statements/DEMO-LAMBDA/documento.pdf",
    ],
)
def test_lambda_enviar_registro_invalido(
    registro_key,
    contexto_lambda,
    monkeypatch,
):

    service_mock = Mock()

    monkeypatch.setattr(
        lambda_module,
        "NotificationService",
        service_mock,
    )

    respuesta = lambda_module.lambda_handler(
        {
            "operacion": "enviar_estado_cuenta",
            "registro_key": registro_key,
        },
        contexto_lambda,
    )

    assert respuesta["status"] is False

    assert respuesta["error"]["codigo"] == (
        "OPERACION_INVALIDA"
    )

    service_mock.assert_not_called()




@pytest.mark.integration
def test_lambda_consultar_clientes_en_mora(
    contexto_lambda,
):

    respuesta = lambda_module.lambda_handler(
        {
            "operacion": "consultar_clientes_en_mora"
        },
        contexto_lambda,
    )

    assert respuesta["status"] is True

    resultado = respuesta["resultado"]

    clientes = resultado["clientes"]

    assert resultado["total_clientes"] == len(
        clientes
    )

    assert resultado["clientes_con_correo"] == sum(
        1
        for cliente in clientes
        if cliente["correo_disponible"]
    )

    assert all(
        cliente["id_cliente"]
        for cliente in clientes
    )

    assert all(
        "correo" not in cliente
        for cliente in clientes
    )

    print("\nConsulta de clientes validada.")




def test_lambda_empresa_no_autorizada(
    contexto_lambda,
    monkeypatch,
):

    api_mock = Mock()

    api_mock.obtener_estado_cuenta.return_value = {
        "status": True,
        "fecha_hora": "2026-12-25 15:00:00",
        "empresa": {
            "documento": "9999999999",
            "nombre": "Empresa no autorizada",
        },
        "clientes": [],
    }

    monkeypatch.setattr(
        lambda_module,
        "MecodexAPI",
        Mock(return_value=api_mock),
    )

    respuesta = lambda_module.lambda_handler(
        {
            "operacion": "consultar_clientes_en_mora"
        },
        contexto_lambda,
    )

    assert respuesta["status"] is False

    assert respuesta["error"]["codigo"] == (
        "OPERACION_INVALIDA"
    )

    api_mock.obtener_clientes_en_mora.assert_not_called()



@pytest.mark.integration
def test_lambda_generar_cliente_sin_correo(
    contexto_lambda,
):

    respuesta = lambda_module.lambda_handler(
        {
            "operacion": "generar_estado_cuenta",
            "id_cliente": "12",
        },
        contexto_lambda,
    )

    assert respuesta["status"] is True

    resultado = respuesta["resultado"]

    assert resultado["id_cliente"] == "12"

    assert resultado["estado"] == "GENERADO"

    assert resultado["correo_disponible"] is False

    assert resultado["estado_correo"] == "SIN_CORREO"
