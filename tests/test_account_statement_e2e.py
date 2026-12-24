
import hashlib
import json

import pytest

from services.mecodex_api import MecodexAPI
from services.account_statement_service import (
    AccountStatementService,
)


@pytest.mark.integration
def test_flujo_integral_estado_cuenta():

    api = MecodexAPI()

    # 1. Consultar información desde Mecodex

    estado_cuenta = api.obtener_estado_cuenta()

    clientes_en_mora = api.obtener_clientes_en_mora(
        estado_cuenta
    )

    assert clientes_en_mora, (
        "No existen clientes en mora para la prueba."
    )

    cliente_original = clientes_en_mora[0]

    print("\n=== FLUJO INTEGRAL MECODEX - AWS ===")

    print("Consulta de Mecodex exitosa.")

    print(
        f"Clientes en mora: {len(clientes_en_mora)}"
    )

    # 2. Construir créditos ficticios conservando
    # la estructura y cantidad de registros

    creditos = []

    for indice, credito in enumerate(
        cliente_original["creditos"],
        start=1,
    ):

        en_mora = credito.get("en_mora") is True

        creditos.append({
            "numero_venta": f"DEMO-{indice:04d}",
            "fecha_vencimiento": (
                "2026-11-30"
                if en_mora
                else "2027-01-31"
            ),
            "saldo": 100000,
            "cuotas_atrasadas": 1 if en_mora else 0,
            "dias_atraso": 20 if en_mora else 0,
            "valor_mora": 50000 if en_mora else 0,
            "en_mora": en_mora,
        })

    # 3. Preparar información anonimizada

    total_creditos_mora = sum(
        1
        for credito in creditos
        if credito["en_mora"]
    )

    cliente_prueba = {
        "id_cliente": "DEMO-E2E",
        "nombre": "Cliente de prueba integral",
        "documento": "DEMO-E2E",
        "correo": "",
        "en_mora": True,
        "creditos": creditos,
        "total_deuda": sum(
            credito["saldo"]
            for credito in creditos
        ),
        "total_mora": sum(
            credito["valor_mora"]
            for credito in creditos
        ),
        "total_facturas_pendientes": len(creditos),
        "creditos_mora": total_creditos_mora,
    }

    estado_cuenta_prueba = {
        "status": True,
        "fecha_hora": "2026-12-20 16:00:00",
        "empresa": {
            "nombre": "Empresa de prueba integral",
            "documento": "DEMO-E2E",
        },
        "clientes": [cliente_prueba],
    }

    print("Información de prueba preparada.")

    print(f"Créditos procesados: {len(creditos)}")

    # 4. Ejecutar el flujo de generación

    service = AccountStatementService(api=api)

    resultado = service.generar_estado_cuenta(
        id_cliente="DEMO-E2E",
        estado_cuenta=estado_cuenta_prueba,
    )

    assert resultado["estado"] == "GENERADO"

    print("Estado de cuenta generado correctamente.")

    # 5. Validar documento PDF

    pdf_content = service.storage.download_file(
        resultado["pdf"]["key"]
    )

    assert pdf_content.startswith(b"%PDF-")

    pdf_hash = hashlib.sha256(
        pdf_content
    ).hexdigest()

    assert pdf_hash == resultado["pdf"]["sha256"]

    print("PDF almacenado e integridad verificada.")

    # 6. Validar registro JSON

    registro = json.loads(
        service.storage.download_file(
            resultado["registro_key"]
        ).decode("utf-8")
    )

    assert registro["estado"] == "GENERADO"

    assert registro["id_cliente"] == "DEMO-E2E"

    assert registro["pdf"]["sha256"] == pdf_hash

    assert (
        registro["total_deuda"]
        == cliente_prueba["total_deuda"]
    )

    assert (
        registro["total_mora"]
        == cliente_prueba["total_mora"]
    )

    print("Registro JSON validado.")

    print(f"Documento ID: {resultado['documento_id']}")

    print(f"Tamaño PDF: {len(pdf_content)} bytes")

    print(f"SHA-256: {pdf_hash}")

    print("\nFlujo integral completado correctamente.")
