
import json
import hashlib

from unittest.mock import Mock

import pytest

from services.document_service import (
    DocumentService,
    DocumentServiceError,
    DocumentNotFoundError,
    DocumentIntegrityError,
)


DOCUMENTO_ID = (
    "c862813c-54cd-4fd8-8dea-7594f8d324ce"
)

BUCKET = "mecodex-test-bucket"

EMPRESA_DOCUMENTO = "1116555111"
CLIENTE_ID = "2"

PDF_CONTENT = b"%PDF-1.4\nDocumento de prueba\n%%EOF"

RECORD_KEY = (
    f"records/{EMPRESA_DOCUMENTO}/{CLIENTE_ID}/"
    f"2026/12/24/{DOCUMENTO_ID}.json"
)

PDF_KEY = (
    f"statements/{EMPRESA_DOCUMENTO}/{CLIENTE_ID}/"
    f"2026/12/24/{DOCUMENTO_ID}.pdf"
)



@pytest.fixture
def registro():

    return {
        "documento_id": DOCUMENTO_ID,
        "id_cliente": CLIENTE_ID,
        "nombre_cliente": "Cliente de prueba",
        "nombre_empresa": "Tienda",
        "fecha_corte": "2026-12-24 14:48:00",
        "total_deuda": 1310,
        "total_mora": 1310,
        "correo_disponible": True,
        "estado": "GENERADO",
        "estado_correo": "ENVIADO",
        "fecha_generacion": (
            "2026-12-24T19:48:22+00:00"
        ),
        "fecha_envio": (
            "2026-12-24T19:48:23+00:00"
        ),
        "intentos_envio": 1,
        "pdf": {
            "bucket": BUCKET,
            "key": PDF_KEY,
            "size": len(PDF_CONTENT),
            "sha256": hashlib.sha256(
                PDF_CONTENT
            ).hexdigest(),
        },
    }


@pytest.fixture
def storage_mock(registro):

    storage = Mock()

    storage.bucket_name = BUCKET

    storage.list_files.return_value = [
        {
            "key": RECORD_KEY,
            "size": 500,
            "last_modified": (
                "2026-12-24T19:48:23+00:00"
            ),
        }
    ]

    def descargar_archivo(key):

        if key == RECORD_KEY:

            return json.dumps(
                registro
            ).encode("utf-8")

        if key == PDF_KEY:

            return PDF_CONTENT

        raise FileNotFoundError(key)

    storage.download_file.side_effect = (
        descargar_archivo
    )

    return storage


@pytest.fixture
def service(storage_mock):

    return DocumentService(
        storage_service=storage_mock
    )


def test_listar_documentos(
    service,
    storage_mock,
):

    documentos = service.listar_documentos()

    assert len(documentos) == 1

    documento = documentos[0]

    assert documento["documento_id"] == DOCUMENTO_ID

    assert documento["estado_correo"] == "ENVIADO"

    assert documento["tamano_pdf"] == len(PDF_CONTENT)

    storage_mock.list_files.assert_called_once_with(
        prefix=DocumentService.RECORDS_PREFIX
    )

    print("\nHistorial documental validado.")


def test_listar_documentos_vacio(
    service,
    storage_mock,
):

    storage_mock.list_files.return_value = []

    assert service.listar_documentos() == []

    print("\nHistorial vacío controlado.")


def test_obtener_documento(service):

    documento = service.obtener_documento(
        DOCUMENTO_ID
    )

    assert documento["documento_id"] == DOCUMENTO_ID

    assert documento["id_cliente"] == CLIENTE_ID
    assert documento["nombre_cliente"] == "Cliente de prueba"
    assert documento["total_deuda"] == 1310
    assert documento["total_mora"] == 1310
    assert documento["correo_disponible"] is True

    assert documento["estado"] == "GENERADO"

    print("\nConsulta individual validada.")


def test_documento_no_encontrado(
    service,
    storage_mock,
):

    storage_mock.list_files.return_value = []

    with pytest.raises(DocumentNotFoundError):

        service.obtener_documento(
            DOCUMENTO_ID
        )

    print("\nDocumento inexistente controlado.")


@pytest.mark.parametrize(
    "documento_id",
    [
        None,
        "",
        "../archivo",
        "documento-invalido",
        True,
    ],
)
def test_documento_id_invalido(
    service,
    storage_mock,
    documento_id,
):

    with pytest.raises(DocumentServiceError):

        service.obtener_documento(
            documento_id
        )

    storage_mock.list_files.assert_not_called()


def test_descargar_pdf(service):

    contenido = service.descargar_pdf(
        DOCUMENTO_ID
    )

    assert contenido == PDF_CONTENT

    assert contenido.startswith(b"%PDF-")

    print("\nDescarga PDF e integridad validadas.")


def test_pdf_integridad_invalida(
    service,
    registro,
):

    registro["pdf"]["sha256"] = "0" * 64

    with pytest.raises(DocumentIntegrityError):

        service.descargar_pdf(
            DOCUMENTO_ID
        )

    print("\nPDF con hash inconsistente bloqueado.")


def test_pdf_tamano_invalido(
    service,
    registro,
):

    registro["pdf"]["size"] += 1

    with pytest.raises(DocumentIntegrityError):

        service.descargar_pdf(
            DOCUMENTO_ID
        )


def test_bucket_no_autorizado(
    service,
    registro,
):

    registro["pdf"]["bucket"] = (
        "bucket-no-autorizado"
    )

    with pytest.raises(DocumentIntegrityError):

        service.descargar_pdf(
            DOCUMENTO_ID
        )


def test_ruta_pdf_no_autorizada(
    service,
    registro,
    storage_mock,
):

    registro["pdf"]["key"] = (
        "statements/EMPRESA-REAL/CLIENTE-REAL/documento.pdf"
    )

    with pytest.raises(DocumentIntegrityError):

        service.descargar_pdf(
            DOCUMENTO_ID
        )

    storage_mock.download_file.assert_called_once_with(
        RECORD_KEY
    )

    print("\nAcceso a documento no autorizado bloqueado.")


def test_cliente_no_autorizado(
    service,
    registro,
):

    registro["id_cliente"] = "999"

    with pytest.raises(DocumentIntegrityError):

        service.obtener_documento(
            DOCUMENTO_ID
        )


def test_obtener_referencia_envio(service):

    referencia = service.obtener_referencia_envio(
        DOCUMENTO_ID
    )

    assert referencia["documento_id"] == DOCUMENTO_ID

    assert referencia["registro_key"] == RECORD_KEY

    assert referencia["estado_correo"] == "ENVIADO"

    print("\nReferencia documental de envío validada.")





def test_listar_documentos_otra_empresa(
    service,
    storage_mock,
):

    storage_mock.list_files.return_value = [
        {
            "key": (
                "records/9999999999/2/"
                f"2026/12/24/{DOCUMENTO_ID}.json"
            )
        }
    ]

    assert service.listar_documentos() == []

    storage_mock.download_file.assert_not_called()


def test_excluir_documentos_demo(
    service,
    storage_mock,
):

    storage_mock.list_files.return_value = [
        {
            "key": (
                "records/DEMO-LAMBDA/DEMO-LAMBDA/"
                f"2026/12/24/{DOCUMENTO_ID}.json"
            )
        }
    ]

    assert service.listar_documentos() == []

    storage_mock.download_file.assert_not_called()
