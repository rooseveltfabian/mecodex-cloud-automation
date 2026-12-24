
from unittest.mock import Mock

import pytest

from web.app import create_app

from services.document_service import (
    DocumentNotFoundError,
)

from services.lambda_service import (
    LambdaServiceError,
)


DOCUMENTO_ID = (
    "c862813c-54cd-4fd8-8dea-7594f8d324ce"
)

REGISTRO_KEY = (
    "records/DEMO-LAMBDA/DEMO-LAMBDA/"
    f"2026/12/24/{DOCUMENTO_ID}.json"
)

ENDPOINT = "/api/estados-cuenta/enviar"

ORIGIN = {
    "Origin": "http://127.0.0.1:5000"
}


@pytest.fixture
def lambda_mock():

    service = Mock()

    service.enviar_estado_cuenta.return_value = {
        "http_status": 200,
        "respuesta": {
            "status": True,
            "request_id": "web-email-001",
            "resultado": {
                "documento_id": DOCUMENTO_ID,
                "estado": "GENERADO",
                "estado_correo": "ENVIADO",
                "modo_prueba": True,
                "intentos_envio": 1,
            },
        },
    }

    return service


@pytest.fixture
def document_mock():

    service = Mock()

    service.obtener_referencia_envio.return_value = {
        "documento_id": DOCUMENTO_ID,
        "registro_key": REGISTRO_KEY,
        "estado_correo": "PENDIENTE",
    }

    return service


@pytest.fixture
def client(lambda_mock, document_mock):

    app = create_app(
        lambda_service=lambda_mock,
        document_service=document_mock,
    )

    app.config.update(
        TESTING=True,
        WEB_ENABLE_EMAIL_SEND=True,
    )

    with app.test_client() as test_client:

        yield test_client


def solicitar_envio(client, confirmar=True):

    return client.post(
        ENDPOINT,
        json={
            "documento_id": DOCUMENTO_ID,
            "confirmar_envio": confirmar,
        },
        headers=ORIGIN,
    )


@pytest.mark.parametrize(
    "estado",
    [
        "PENDIENTE",
        "ERROR_ENVIO",
    ],
)
def test_enviar_documento(
    client,
    lambda_mock,
    document_mock,
    estado,
):

    document_mock.obtener_referencia_envio.return_value[
        "estado_correo"
    ] = estado

    response = solicitar_envio(client)

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] is True

    assert data["resultado"]["estado_correo"] == (
        "ENVIADO"
    )

    lambda_mock.enviar_estado_cuenta.assert_called_once_with(
        registro_key=REGISTRO_KEY
    )

    lambda_mock.generar_estado_cuenta.assert_not_called()

    print("\nEnvío de documento existente validado.")


@pytest.mark.parametrize(
    "estado",
    [
        "ENVIADO",
        "ENVIANDO",
        "ENVIO_INCIERTO",
        "SIN_CORREO",
    ],
)
def test_envio_estado_no_permitido(
    client,
    lambda_mock,
    document_mock,
    estado,
):

    document_mock.obtener_referencia_envio.return_value[
        "estado_correo"
    ] = estado

    response = solicitar_envio(client)

    assert response.status_code == 409

    assert response.get_json()["error"]["codigo"] == (
        "ENVIO_NO_PERMITIDO"
    )

    lambda_mock.enviar_estado_cuenta.assert_not_called()


def test_envio_deshabilitado(
    client,
    lambda_mock,
):

    client.application.config[
        "WEB_ENABLE_EMAIL_SEND"
    ] = False

    response = solicitar_envio(client)

    assert response.status_code == 403

    assert response.get_json()["error"]["codigo"] == (
        "ENVIO_DESHABILITADO"
    )

    lambda_mock.enviar_estado_cuenta.assert_not_called()


def test_envio_sin_confirmacion(
    client,
    lambda_mock,
):

    response = solicitar_envio(
        client,
        confirmar=False,
    )

    assert response.status_code == 400

    assert response.get_json()["error"]["codigo"] == (
        "CONFIRMACION_REQUERIDA"
    )

    lambda_mock.enviar_estado_cuenta.assert_not_called()


def test_enviar_documento_inexistente(
    client,
    lambda_mock,
    document_mock,
):

    document_mock.obtener_referencia_envio.side_effect = (
        DocumentNotFoundError(
            "Documento inexistente."
        )
    )

    response = solicitar_envio(client)

    assert response.status_code == 404

    lambda_mock.enviar_estado_cuenta.assert_not_called()


def test_enviar_documento_invalido(
    client,
    lambda_mock,
):

    response = client.post(
        ENDPOINT,
        json={
            "documento_id": "../documento",
            "confirmar_envio": True,
        },
        headers=ORIGIN,
    )

    assert response.status_code == 400

    lambda_mock.enviar_estado_cuenta.assert_not_called()


def test_enviar_origen_no_autorizado(
    client,
    lambda_mock,
):

    response = client.post(
        ENDPOINT,
        json={
            "documento_id": DOCUMENTO_ID,
            "confirmar_envio": True,
        },
        headers={
            "Origin": "https://origen-no-autorizado.example"
        },
    )

    assert response.status_code == 403

    lambda_mock.enviar_estado_cuenta.assert_not_called()


def test_enviar_sin_origen(
    client,
    lambda_mock,
):

    response = client.post(
        ENDPOINT,
        json={
            "documento_id": DOCUMENTO_ID,
            "confirmar_envio": True,
        },
    )

    assert response.status_code == 403

    lambda_mock.enviar_estado_cuenta.assert_not_called()


def test_enviar_error_comunicacion(
    client,
    lambda_mock,
):

    lambda_mock.enviar_estado_cuenta.side_effect = (
        LambdaServiceError(
            "Error de comunicación simulado."
        )
    )

    response = solicitar_envio(client)

    assert response.status_code == 502

    assert response.get_json()["error"]["codigo"] == (
        "EJECUCION_NO_CONFIRMADA"
    )


def test_enviar_error_funcional(
    client,
    lambda_mock,
):

    lambda_mock.enviar_estado_cuenta.return_value = {
        "http_status": 200,
        "respuesta": {
            "status": False,
            "error": {
                "codigo": "NOTIFICACION_RECHAZADA",
            },
        },
    }

    response = solicitar_envio(client)

    assert response.status_code == 502

    assert response.get_json()["error"]["codigo"] == (
        "ENVIO_NO_COMPLETADO"
    )
