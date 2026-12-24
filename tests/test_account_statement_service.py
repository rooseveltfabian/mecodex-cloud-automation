
import hashlib
import json

import pytest

from services.mecodex_api import MecodexAPI
from services.account_statement_service import (
    AccountStatementService,
)


@pytest.mark.integration
def test_generar_y_almacenar_estado_cuenta():

    estado_cuenta = {
        "status": True,
        "fecha_hora": "2026-12-20 16:00:00",
        "empresa": {
            "nombre": "Empresa de prueba",
            "documento": "DEMO",
        },
        "clientes": [
            {
                "id_cliente": 1,
                "nombre": "Cliente de prueba",
                "documento": "DEMO-001",
                "correo": "",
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

    service = AccountStatementService(
        api=MecodexAPI()
    )

    resultado = service.generar_estado_cuenta(
        id_cliente=1,
        estado_cuenta=estado_cuenta,
    )

    print("\n=== INTEGRACIÓN DE ESTADOS DE CUENTA ===")

    # 1. Validar resultado del procesamiento

    assert resultado["estado"] == "GENERADO"

    assert resultado["documento_id"]

    print("Estado de cuenta generado correctamente.")

    # 2. Verificar existencia del PDF

    pdf_key = resultado["pdf"]["key"]

    assert service.storage.file_exists(pdf_key)

    print("PDF almacenado en Amazon S3.")

    # 3. Verificar integridad del PDF

    pdf_content = service.storage.download_file(pdf_key)

    pdf_hash = hashlib.sha256(
        pdf_content
    ).hexdigest()

    assert pdf_hash == resultado["pdf"]["sha256"]

    assert len(pdf_content) == resultado["pdf"]["size"]

    print("Integridad del PDF verificada.")

    # 4. Verificar registro JSON

    registro_key = resultado["registro_key"]

    assert service.storage.file_exists(registro_key)

    registro = json.loads(
        service.storage.download_file(
            registro_key
        ).decode("utf-8")
    )

    assert (
        registro["documento_id"]
        == resultado["documento_id"]
    )

    assert registro["pdf"]["sha256"] == pdf_hash

    assert registro["total_mora"] == 200000

    assert registro["estado_correo"] == "SIN_CORREO"

    print("Registro JSON almacenado y verificado.")

    # 5. Presentar resultados

    print(f"Documento ID: {resultado['documento_id']}")
    print(f"Bucket: {resultado['pdf']['bucket']}")
    print(f"PDF: {pdf_key}")
    print(f"Registro: {registro_key}")
    print(f"Tamaño PDF: {len(pdf_content)} bytes")
    print(f"SHA-256: {pdf_hash}")
    print(f"Estado: {resultado['estado']}")

    print("\nFlujo integral completado correctamente.")
