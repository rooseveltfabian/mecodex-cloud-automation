
from unittest.mock import Mock

import pytest

from web.app import create_app

from services.document_service import (
    DocumentNotFoundError,
    DocumentIntegrityError,
)


DOCUMENTO_ID = (
    "c862813c-54cd-4fd8-8dea-7594f8d324ce"
)

PDF_CONTENT = b"%PDF-1.4\nDocumento de prueba\n%%EOF"


@pytest.fixture
def document_mock():

    service = Mock()

    documento = {
        "documento_id": DOCUMENTO_ID,
        "id_cliente": "DEMO-LAMBDA",
        "estado": "GENERADO",
        "estado_correo": "ENVIADO",
        "fecha_generacion": (
            "2026-12-24T19:48:22+00:00"
        ),
        "intentos_envio": 1,
        "tamano_pdf": len(PDF_CONTENT),
    }

    service.listar_documentos.return_value = [
        documento
    ]

    service.obtener_documento.return_value = (
        documento
    )

    service.descargar_pdf.return_value = (
        PDF_CONTENT
    )

    return service


@pytest.fixture
def client(document_mock):

    app = create_app(
        lambda_service=Mock(),
        document_service=document_mock,
    )

    app.config["TESTING"] = True

    with app.test_client() as test_client:

        yield test_client


def test_listar_documentos(client, document_mock):

    response = client.get("/api/documentos")

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] is True

    assert data["resultado"]["total"] == 1

    assert data["resultado"]["documentos"][0][
        "documento_id"
    ] == DOCUMENTO_ID

    document_mock.listar_documentos.assert_called_once()


def test_historial_vacio(client, document_mock):

    document_mock.listar_documentos.return_value = []

    response = client.get("/api/documentos")

    assert response.status_code == 200

    assert response.get_json()["resultado"] == {
        "total": 0,
        "documentos": [],
    }


def test_obtener_documento(client, document_mock):

    response = client.get(
        f"/api/documentos/{DOCUMENTO_ID}"
    )

    assert response.status_code == 200

    assert response.get_json()["resultado"][
        "documento_id"
    ] == DOCUMENTO_ID

    document_mock.obtener_documento.assert_called_once_with(
        DOCUMENTO_ID
    )


def test_visualizar_pdf(client, document_mock):

    response = client.get(
        f"/api/documentos/{DOCUMENTO_ID}/pdf"
    )

    assert response.status_code == 200

    assert response.mimetype == "application/pdf"

    assert response.data == PDF_CONTENT

    assert response.headers[
        "Content-Disposition"
    ].startswith("inline")

    assert response.headers[
        "X-Frame-Options"
    ] == "SAMEORIGIN"

    assert response.headers["Cache-Control"] == "no-store"

    document_mock.descargar_pdf.assert_called_once_with(
        DOCUMENTO_ID
    )


def test_descargar_pdf(client):

    response = client.get(
        f"/api/documentos/{DOCUMENTO_ID}/pdf"
        "?descargar=true"
    )

    assert response.status_code == 200

    assert response.mimetype == "application/pdf"

    assert response.data == PDF_CONTENT

    disposition = response.headers[
        "Content-Disposition"
    ]

    assert disposition.startswith("attachment")

    assert (
        f"estado_cuenta_{DOCUMENTO_ID}.pdf"
        in disposition
    )


def test_documento_no_encontrado(
    client,
    document_mock,
):

    document_mock.obtener_documento.side_effect = (
        DocumentNotFoundError(
            "Documento inexistente."
        )
    )

    response = client.get(
        f"/api/documentos/{DOCUMENTO_ID}"
    )

    assert response.status_code == 404

    assert response.get_json()["error"]["codigo"] == (
        "DOCUMENTO_NO_ENCONTRADO"
    )


def test_pdf_integridad_invalida(
    client,
    document_mock,
):

    document_mock.descargar_pdf.side_effect = (
        DocumentIntegrityError(
            "Hash SHA-256 inconsistente."
        )
    )

    response = client.get(
        f"/api/documentos/{DOCUMENTO_ID}/pdf"
    )

    assert response.status_code == 409

    assert response.get_json()["error"]["codigo"] == (
        "INTEGRIDAD_DOCUMENTAL_INVALIDA"
    )


def test_pdf_identificador_invalido(
    client,
    document_mock,
):

    response = client.get(
        "/api/documentos/documento-invalido/pdf"
    )

    assert response.status_code == 400

    assert response.get_json()["error"]["codigo"] == (
        "DOCUMENTO_INVALIDO"
    )

    document_mock.descargar_pdf.assert_not_called()


def test_error_almacenamiento(
    client,
    document_mock,
):

    document_mock.listar_documentos.side_effect = (
        RuntimeError(
            "Error S3 simulado."
        )
    )

    response = client.get("/api/documentos")

    assert response.status_code == 502

    assert response.get_json()["error"]["codigo"] == (
        "ERROR_ALMACENAMIENTO"
    )

    assert (
        "Error S3 simulado"
        not in response.get_data(as_text=True)
    )


def test_dashboard_conserva_proteccion_frames(client):

    response = client.get("/")

    assert response.headers[
        "X-Frame-Options"
    ] == "DENY"
