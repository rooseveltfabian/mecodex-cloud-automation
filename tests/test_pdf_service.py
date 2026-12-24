
from pathlib import Path

import pytest

from services.mecodex_api import MecodexAPI
from services.pdf_service import PDFService


@pytest.mark.integration
def test_generar_estado_cuenta_pdf():

    api = MecodexAPI()

    estado_cuenta = api.obtener_estado_cuenta()

    clientes_en_mora = api.obtener_clientes_en_mora(
        estado_cuenta
    )

    assert clientes_en_mora, (
        "No existen clientes en mora para la prueba."
    )

    cliente = clientes_en_mora[0]

    empresa = estado_cuenta["empresa"]

    fecha_hora = estado_cuenta["fecha_hora"]

    pdf_service = PDFService()

    pdf = pdf_service.generar_estado_cuenta(
        empresa=empresa,
        cliente=cliente,
        fecha_hora=fecha_hora
    )

    assert isinstance(pdf, bytes)

    assert pdf.startswith(b"%PDF-")

    assert len(pdf) > 0

    directorio = Path("generated")

    directorio.mkdir(
        parents=True,
        exist_ok=True
    )

    archivo = directorio / "estado_cuenta_prueba.pdf"

    archivo.write_bytes(pdf)

    print("\n=== GENERACION DE ESTADO DE CUENTA ===")

    print("PDF generado correctamente.")

    print(f"Cantidad de créditos: {len(cliente['creditos'])}")

    print(f"Tamaño del PDF: {len(pdf)} bytes")

    print(f"Archivo generado: {archivo}")
