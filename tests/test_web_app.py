
from unittest.mock import Mock

import pytest

from web.app import create_app

from services.lambda_service import (
    LambdaServiceError,
)

CLIENTE_ID = "2"

ORIGEN_AUTORIZADO = "http://127.0.0.1:5000"


@pytest.fixture
def lambda_mock():

    service = Mock()

    service.consultar_cartera.return_value = {
        "http_status": 200,
        "version_ejecutada": "$LATEST",
        "respuesta": {
            "status": True,
            "operacion": "consultar_cartera",
            "request_id": "web-test-001",
            "resultado": {
                "fecha_corte": "2026-12-24 15:00:00",
                "total_clientes_con_saldo": 20,
                "total_clientes_en_mora": 20,
                "total_creditos_en_mora": 166,
                "clientes_en_mora_con_correo": 3,
                "clientes_en_mora_sin_correo": 17,
            },
        },
        "logs": None,
    }

    return service



@pytest.fixture
def client(lambda_mock):

    app = create_app(
        lambda_service=lambda_mock
    )

    app.config.update(
        TESTING=True,
        WEB_ALLOWED_ORIGINS={
            ORIGEN_AUTORIZADO
        },
        WEB_ENABLE_EMAIL_SEND=False,
    )

    with app.test_client() as test_client:

        test_client.environ_base[
            "HTTP_ORIGIN"
        ] = ORIGEN_AUTORIZADO

        yield test_client


def test_dashboard(client):

    response = client.get("/")

    assert response.status_code == 200

    assert b"Mecodex Cloud Automation" in (
        response.data
    )

    print("\nDashboard disponible correctamente.")


def test_health(client):

    response = client.get("/health")

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] is True

    assert data["estado"] == "OPERATIVO"

    print("\nHealth check validado.")


def test_consultar_cartera(
    client,
    lambda_mock,
):

    response = client.get("/api/cartera")

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] is True

    assert data["request_id"] == "web-test-001"

    resultado = data["resultado"]

    assert resultado["total_clientes_en_mora"] == 20

    assert resultado["total_creditos_en_mora"] == 166

    lambda_mock.consultar_cartera.assert_called_once()

    print("\nConsulta de cartera desde Flask validada.")


def test_consultar_cartera_error_lambda(
    client,
    lambda_mock,
):

    lambda_mock.consultar_cartera.side_effect = (
        LambdaServiceError(
            "Error de conexión simulado."
        )
    )

    response = client.get("/api/cartera")

    assert response.status_code == 502

    data = response.get_json()

    assert data["status"] is False

    assert data["error"]["codigo"] == (
        "LAMBDA_NO_DISPONIBLE"
    )

    assert (
        "Error de conexión simulado"
        not in response.get_data(as_text=True)
    )

    print("\nError de comunicación controlado.")


def test_consultar_cartera_error_funcional(
    client,
    lambda_mock,
):

    lambda_mock.consultar_cartera.return_value = {
        "http_status": 200,
        "respuesta": {
            "status": False,
            "error": {
                "codigo": "ERROR_PROCESAMIENTO",
            },
        },
    }

    response = client.get("/api/cartera")

    assert response.status_code == 502

    data = response.get_json()

    assert data["status"] is False

    assert data["error"]["codigo"] == (
        "CONSULTA_NO_COMPLETADA"
    )

    print("\nError funcional de Lambda controlado.")


def test_consultar_cartera_error_interno(
    client,
    lambda_mock,
):

    lambda_mock.consultar_cartera.side_effect = (
        RuntimeError(
            "Error interno simulado."
        )
    )

    response = client.get("/api/cartera")

    assert response.status_code == 500

    data = response.get_json()

    assert data["status"] is False

    assert data["error"]["codigo"] == (
        "ERROR_INTERNO"
    )

    print("\nError interno controlado.")


def test_headers_seguridad(client):

    response = client.get("/api/cartera")

    assert response.headers["Cache-Control"] == (
        "no-store"
    )

    assert response.headers[
        "X-Content-Type-Options"
    ] == "nosniff"

    assert response.headers[
        "X-Frame-Options"
    ] == "DENY"

    print("\nCabeceras de seguridad verificadas.")



def test_generar_estado_cuenta(client, lambda_mock):

    lambda_mock.generar_estado_cuenta.return_value = {
        "http_status": 200,
        "respuesta": {
            "status": True,
            "operacion": "generar_estado_cuenta",
            "request_id": "web-test-002",
            "resultado": {
                "documento_id": "demo-documento-001",
                "id_cliente": CLIENTE_ID,
                "estado": "GENERADO",
                "estado_correo": "PENDIENTE",
            },
        },
    }

    response = client.post(
        "/api/estados-cuenta/generar",
        json={
            "id_cliente": CLIENTE_ID,
        },
    )

    assert response.status_code == 201

    data = response.get_json()

    assert data["status"] is True

    assert data["resultado"]["estado"] == "GENERADO"

    lambda_mock.generar_estado_cuenta.assert_called_once_with(
        id_cliente=CLIENTE_ID
    )


def test_generar_cliente_invalido(
    client,
    lambda_mock,
):

    response = client.post(
        "/api/estados-cuenta/generar",
        json={
            "id_cliente": "CLIENTE-REAL",
        },
    )

    assert response.status_code == 400

    assert response.get_json()["error"]["codigo"] == (
        "CLIENTE_INVALIDO"
    )

    lambda_mock.generar_estado_cuenta.assert_not_called()


def test_generar_formato_invalido(
    client,
    lambda_mock,
):

    response = client.post(
        "/api/estados-cuenta/generar",
        data="solicitud invalida",
        content_type="text/plain",
    )

    assert response.status_code == 415

    lambda_mock.generar_estado_cuenta.assert_not_called()


def test_generar_origen_no_autorizado(
    client,
    lambda_mock,
):

    response = client.post(
        "/api/estados-cuenta/generar",
        json={
            "id_cliente": CLIENTE_ID,
        },
        headers={
            "Origin": "https://origen-no-autorizado.example"
        },
    )

    assert response.status_code == 403

    lambda_mock.generar_estado_cuenta.assert_not_called()


def test_envio_web_deshabilitado(
    client,
    lambda_mock,
):

    client.application.config[
        "WEB_ENABLE_EMAIL_SEND"
    ] = False

    response = client.post(
        "/api/estados-cuenta/generar-y-enviar",
        json={
            "id_cliente": CLIENTE_ID,
            "confirmar_envio": True,
        },
    )

    assert response.status_code == 403

    assert response.get_json()["error"]["codigo"] == (
        "ENVIO_DESHABILITADO"
    )

    lambda_mock.generar_y_enviar.assert_not_called()


def test_envio_sin_confirmacion(
    client,
    lambda_mock,
):

    client.application.config[
        "WEB_ENABLE_EMAIL_SEND"
    ] = True

    response = client.post(
        "/api/estados-cuenta/generar-y-enviar",
        json={
            "id_cliente": CLIENTE_ID,
            "confirmar_envio": False,
        },
    )

    assert response.status_code == 400

    assert response.get_json()["error"]["codigo"] == (
        "CONFIRMACION_REQUERIDA"
    )

    lambda_mock.generar_y_enviar.assert_not_called()


def test_generar_y_enviar(client, lambda_mock):

    client.application.config[
        "WEB_ENABLE_EMAIL_SEND"
    ] = True

    lambda_mock.generar_y_enviar.return_value = {
        "http_status": 200,
        "respuesta": {
            "status": True,
            "operacion": "generar_y_enviar",
            "request_id": "web-test-003",
            "resultado": {
                "procesamiento_completo": True,
                "generacion": {
                    "documento_id": "demo-001",
                    "estado": "GENERADO",
                    "estado_correo": "PENDIENTE",
                },
                "envio": {
                    "documento_id": "demo-001",
                    "estado_correo": "ENVIADO",
                },
            },
        },
    }

    response = client.post(
        "/api/estados-cuenta/generar-y-enviar",
        json={
            "id_cliente": CLIENTE_ID,
            "confirmar_envio": True,
        },
    )

    assert response.status_code == 201

    data = response.get_json()

    assert data["resultado"][
        "procesamiento_completo"
    ] is True

    assert data["resultado"]["envio"][
        "estado_correo"
    ] == "ENVIADO"

    lambda_mock.generar_y_enviar.assert_called_once_with(
        id_cliente=CLIENTE_ID
    )


def test_generar_y_enviar_fallo_parcial(
    client,
    lambda_mock,
):

    client.application.config[
        "WEB_ENABLE_EMAIL_SEND"
    ] = True

    lambda_mock.generar_y_enviar.return_value = {
        "http_status": 200,
        "respuesta": {
            "status": False,
            "request_id": "web-test-004",
            "resultado": {
                "procesamiento_completo": False,
                "generacion": {
                    "documento_id": "demo-parcial-001",
                    "estado": "GENERADO",
                    "estado_correo": "PENDIENTE",
                },
                "envio": None,
            },
        },
    }

    response = client.post(
        "/api/estados-cuenta/generar-y-enviar",
        json={
            "id_cliente": CLIENTE_ID,
            "confirmar_envio": True,
        },
    )

    assert response.status_code == 502

    data = response.get_json()

    assert data["status"] is False

    assert data["error"]["codigo"] == (
        "ENVIO_NO_COMPLETADO"
    )

    assert data["resultado"]["generacion"][
        "documento_id"
    ] == "demo-parcial-001"


def test_generar_error_comunicacion(
    client,
    lambda_mock,
):

    lambda_mock.generar_estado_cuenta.side_effect = (
        LambdaServiceError(
            "Error de comunicación simulado."
        )
    )

    response = client.post(
        "/api/estados-cuenta/generar",
        json={
            "id_cliente": CLIENTE_ID,
        },
    )

    assert response.status_code == 502

    assert response.get_json()["error"]["codigo"] == (
        "EJECUCION_NO_CONFIRMADA"
    )





def test_consultar_clientes_en_mora(
    client,
    lambda_mock,
):

    lambda_mock.consultar_clientes_en_mora.return_value = {
        "http_status": 200,
        "respuesta": {
            "status": True,
            "operacion": "consultar_clientes_en_mora",
            "request_id": "web-clientes-001",
            "resultado": {
                "fecha_corte": "2026-12-25 15:00:00",
                "total_clientes": 1,
                "clientes_con_correo": 1,
                "clientes": [
                    {
                        "id_cliente": CLIENTE_ID,
                        "nombre": "Cliente de prueba",
                        "total_deuda": 1310,
                        "total_mora": 1310,
                        "creditos_mora": 2,
                        "correo_disponible": True,
                    }
                ],
            },
        },
    }

    response = client.get(
        "/api/clientes/en-mora"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] is True

    assert data["request_id"] == "web-clientes-001"

    assert data["resultado"]["total_clientes"] == 1

    cliente = data["resultado"]["clientes"][0]

    assert cliente["id_cliente"] == CLIENTE_ID

    assert cliente["correo_disponible"] is True

    assert "correo" not in cliente

    lambda_mock.consultar_clientes_en_mora.assert_called_once()




def test_consultar_clientes_error_lambda(
    client,
    lambda_mock,
):

    lambda_mock.consultar_clientes_en_mora.side_effect = (
        LambdaServiceError(
            "Error de conexión simulado."
        )
    )

    response = client.get(
        "/api/clientes/en-mora"
    )

    assert response.status_code == 502

    data = response.get_json()

    assert data["status"] is False

    assert data["error"]["codigo"] == (
        "LAMBDA_NO_DISPONIBLE"
    )




def test_generar_sin_origen(
    client,
    lambda_mock,
):

    client.environ_base.pop(
        "HTTP_ORIGIN",
        None,
    )

    response = client.post(
        "/api/estados-cuenta/generar",
        json={
            "id_cliente": CLIENTE_ID
        },
    )

    assert response.status_code == 403

    assert response.get_json()["error"]["codigo"] == (
        "ORIGEN_NO_AUTORIZADO"
    )

    lambda_mock.generar_estado_cuenta.assert_not_called()
