
import logging

import pytest

from services.mecodex_api import MecodexAPI


@pytest.mark.integration
def test_consulta_estado_cuenta():

    logging.basicConfig(level=logging.INFO)

    api = MecodexAPI()

    estado_cuenta = api.obtener_estado_cuenta()

    empresa = estado_cuenta["empresa"]
    clientes = estado_cuenta["clientes"]

    clientes_en_mora = api.obtener_clientes_en_mora(
        estado_cuenta
    )

    print("\n=== INTEGRACIÓN CON MECODEX ===")

    print("Consulta exitosa")
    print(f"Fecha y hora: {estado_cuenta['fecha_hora']}")
    print(f"Total de clientes con saldo: {len(clientes)}")
    print(f"Clientes en mora: {len(clientes_en_mora)}")

    clientes_con_correo = sum(
        1
        for cliente in clientes_en_mora
        if (cliente.get("correo") or "").strip()
    )

    print(f"Clientes en mora con correo registrado: {clientes_con_correo}")

    assert estado_cuenta["status"] is True
    assert isinstance(empresa, dict)
    assert isinstance(clientes, list)

    assert all(
        cliente["en_mora"] is True
        for cliente in clientes_en_mora
    )
