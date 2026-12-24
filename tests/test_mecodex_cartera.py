
import pytest

from services.mecodex_api import MecodexAPI


@pytest.mark.integration
def test_procesamiento_cartera():

    api = MecodexAPI()

    # 1. Consultar el estado de cuenta una sola vez
    estado_cuenta = api.obtener_estado_cuenta()

    clientes = estado_cuenta["clientes"]

    # 2. Obtener clientes en mora
    clientes_en_mora = api.obtener_clientes_en_mora(
        estado_cuenta
    )

    print("\n=== PROCESAMIENTO DE CARTERA ===")

    print(f"Total clientes con saldo: {len(clientes)}")
    print(f"Total clientes en mora: {len(clientes_en_mora)}")

    total_creditos_en_mora = 0
    clientes_con_correo = 0
    clientes_sin_correo = 0

    # 3. Procesar clientes en mora
    for cliente in clientes_en_mora:

        id_cliente = cliente["id_cliente"]

        # Verificar consulta individual
        cliente_recuperado = api.obtener_cliente(
            id_cliente,
            estado_cuenta
        )

        assert cliente_recuperado is not None
        assert cliente_recuperado == cliente

        # Obtener créditos vencidos
        creditos_en_mora = api.obtener_creditos_en_mora(
            cliente
        )

        assert all(
            credito["en_mora"] is True
            for credito in creditos_en_mora
        )

        total_creditos_en_mora += len(creditos_en_mora)

        # Identificar disponibilidad de correo
        correo = (cliente.get("correo") or "").strip()

        if correo:
            clientes_con_correo += 1
        else:
            clientes_sin_correo += 1

    # 4. Validar consistencia de resultados
    assert len(clientes_en_mora) <= len(clientes)

    assert (
        clientes_con_correo + clientes_sin_correo
        == len(clientes_en_mora)
    )

    # 5. Presentar resultados
    print(f"Total créditos en mora: {total_creditos_en_mora}")
    print(f"Clientes con correo: {clientes_con_correo}")
    print(f"Clientes sin correo: {clientes_sin_correo}")

    print("Consulta individual de clientes validada.")
    print("Filtrado de créditos en mora validado.")

    print("\nProcesamiento de cartera completado.")
