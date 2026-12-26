import os

import json

import pytest

from services.lambda_service import LambdaService

import hashlib

from services.storage_service import StorageService

CLIENTE_ID = "2"
CLIENTE_ENVIO_INTEGRAL_ID = "10"

EMPRESA_DOCUMENTO = "1116555111"


@pytest.mark.integration
def test_lambda_remota_consultar_cartera():

    service = LambdaService()

    print("\n=== INVOCACIÓN REMOTA AWS LAMBDA ===")

    print(f"Función: {service.function_name}")

    print(f"Región: {service.region}")

    # 1. Invocar función desplegada en AWS

    resultado = service.consultar_cartera(
        incluir_logs=True
    )

    print("\n=== RESPUESTA DE AWS ===")

    print(
        f"Código HTTP: {resultado['http_status']}"
    )

    print(
        f"Versión: {resultado['version_ejecutada']}"
    )

    respuesta = resultado["respuesta"]

    print(
        json.dumps(
            respuesta,
            indent=4,
            ensure_ascii=False,
        )
    )

    # 2. Mostrar registros de ejecución

    if resultado["logs"]:

        print("\n=== LOGS DE AWS LAMBDA ===")

        print(resultado["logs"])

    # 3. Validar ejecución

    assert resultado["http_status"] == 200

    assert respuesta["status"] is True, respuesta

    assert respuesta["operacion"] == (
        "consultar_cartera"
    )

    assert respuesta["request_id"]

    cartera = respuesta["resultado"]

    # 4. Validar indicadores

    assert (
        cartera["total_clientes_con_saldo"]
        >= cartera["total_clientes_en_mora"]
        >= 0
    )

    assert cartera["total_creditos_en_mora"] >= 0

    assert (
        cartera["clientes_en_mora_con_correo"]
        + cartera["clientes_en_mora_sin_correo"]
        == cartera["total_clientes_en_mora"]
    )

    print("\n=== RESULTADO ===")

    print("Invocación remota exitosa.")

    print("Conexión AWS Lambda - Mecodex validada.")

    print("Indicadores de cartera verificados.")

    print("No se generaron documentos.")

    print("No se enviaron correos electrónicos.")



@pytest.mark.integration
def test_lambda_remota_generar_estado_cuenta():

    service = LambdaService()

    print("\n=== GENERACIÓN REMOTA DE ESTADO DE CUENTA ===")

    print(f"Función: {service.function_name}")
    print(f"Región: {service.region}")

    # 1. Solicitar generación del documento desde AWS Lambda

    resultado = service.generar_estado_cuenta(
        id_cliente=CLIENTE_ID,
        incluir_logs=True,
    )

    respuesta = resultado["respuesta"]

    print("\n=== RESPUESTA DE AWS LAMBDA ===")

    print(
        json.dumps(
            respuesta,
            indent=4,
            ensure_ascii=False,
        )
    )

    if resultado["logs"]:

        print("\n=== LOGS DE EJECUCIÓN ===")
        print(resultado["logs"])

    # 2. Validar respuesta

    assert resultado["http_status"] == 200

    assert respuesta["status"] is True, respuesta

    assert respuesta["operacion"] == (
        "generar_estado_cuenta"
    )

    assert respuesta["request_id"]

    documento = respuesta["resultado"]

    assert documento["estado"] == "GENERADO"

    assert documento["estado_correo"] == "PENDIENTE"

    assert documento["id_cliente"] == CLIENTE_ID

    assert documento["documento_id"]

    print("\nDocumento generado desde AWS Lambda.")

    # 3. Validar almacenamiento en Amazon S3

    storage = StorageService()

    assert documento["pdf"]["bucket"] == (
        storage.bucket_name
    )

    pdf_key = documento["pdf"]["key"]

    registro_key = documento["registro_key"]

    assert storage.file_exists(pdf_key)

    assert storage.file_exists(registro_key)

    print("PDF almacenado correctamente en Amazon S3.")

    print("Registro JSON almacenado correctamente.")

    # 4. Recuperar documento PDF

    pdf_content = storage.download_file(
        pdf_key
    )

    assert pdf_content.startswith(b"%PDF-")

    assert len(pdf_content) == (
        documento["pdf"]["size"]
    )

    # 5. Validar integridad del documento

    pdf_hash = hashlib.sha256(
        pdf_content
    ).hexdigest()

    assert pdf_hash == (
        documento["pdf"]["sha256"]
    )

    print("Integridad SHA-256 validada.")

    # 6. Validar registro JSON

    registro_content = storage.download_file(
        registro_key
    )

    registro = json.loads(
        registro_content.decode("utf-8")
    )

    assert registro["documento_id"] == (
        documento["documento_id"]
    )

    assert registro["id_cliente"] == CLIENTE_ID

    assert registro["estado"] == "GENERADO"

    assert registro["estado_correo"] == "PENDIENTE"

    assert registro["pdf"] == documento["pdf"]

    print("Registro JSON validado correctamente.")

    # 7. Presentar resultados

    print("\n=== RESULTADO DEL PROCESAMIENTO ===")

    print(f"Request ID: {respuesta['request_id']}")

    print(f"Documento ID: {documento['documento_id']}")

    print(f"Bucket: {storage.bucket_name}")

    print(f"PDF: {pdf_key}")

    print(f"Registro: {registro_key}")

    print(f"Tamaño PDF: {len(pdf_content)} bytes")

    print(f"SHA-256: {pdf_hash}")

    print(f"Estado: {registro['estado']}")

    print(f"Estado correo: {registro['estado_correo']}")

    print(
        "\nGeneración remota del estado "
        "de cuenta completada."
    )

    print("No se enviaron correos electrónicos.")




@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_EMAIL_SEND_TEST") != "true",
    reason="El envío real requiere autorización explícita.",
)
def test_lambda_remota_enviar_estado_cuenta():

    service = LambdaService()
    storage = StorageService()

    print("\n=== ENVÍO REMOTO DESDE AWS LAMBDA ===")

    print(f"Función: {service.function_name}")
    print(f"Región: {service.region}")

    # 1. Generar documento ficticio desde Lambda

    generacion = service.generar_estado_cuenta(
        id_cliente=CLIENTE_ID,
        incluir_logs=True,
    )

    assert generacion["http_status"] == 200

    respuesta_generacion = generacion["respuesta"]

    assert respuesta_generacion["status"] is True, (
        respuesta_generacion
    )

    documento = respuesta_generacion["resultado"]

    assert documento["estado"] == "GENERADO"

    assert documento["estado_correo"] == "PENDIENTE"

    registro_key = documento["registro_key"]

    print("Documento ficticio generado desde Lambda.")

    # 2. Verificar existencia del documento

    assert storage.file_exists(
        documento["pdf"]["key"]
    )

    assert storage.file_exists(registro_key)

    print("PDF y registro JSON disponibles en S3.")

    # 3. Solicitar envío mediante AWS Lambda

    resultado = service.enviar_estado_cuenta(
        registro_key=registro_key,
        incluir_logs=True,
    )

    respuesta = resultado["respuesta"]

    print("\n=== RESPUESTA DE AWS LAMBDA ===")

    print(
        json.dumps(
            respuesta,
            indent=4,
            ensure_ascii=False,
        )
    )

    if resultado["logs"]:

        print("\n=== LOGS DE EJECUCIÓN ===")
        print(resultado["logs"])

    # 4. Validar resultado del envío

    assert resultado["http_status"] == 200

    assert respuesta["status"] is True, respuesta

    assert respuesta["operacion"] == (
        "enviar_estado_cuenta"
    )

    envio = respuesta["resultado"]

    assert envio["estado_correo"] == "ENVIADO"

    assert envio["modo_prueba"] is True

    assert envio["intentos_envio"] == 1

    assert envio["message_id"]

    assert envio["fecha_envio"]

    assert envio["documento_id"] == (
        documento["documento_id"]
    )

    print("Correo aceptado por Gmail SMTP desde AWS Lambda.")

    # 5. Verificar registro actualizado en S3

    registro = json.loads(
        storage.download_file(
            registro_key
        ).decode("utf-8")
    )

    assert registro["estado_correo"] == "ENVIADO"

    assert registro["message_id"] == (
        envio["message_id"]
    )

    assert registro["intentos_envio"] == 1

    assert registro["modo_prueba"] is True

    print("Registro JSON actualizado correctamente.")

    # 6. Verificar integridad del PDF

    pdf_content = storage.download_file(
        documento["pdf"]["key"]
    )

    assert hashlib.sha256(
        pdf_content
    ).hexdigest() == documento["pdf"]["sha256"]

    print("Integridad SHA-256 verificada.")

    # 7. Intentar enviar nuevamente el documento

    duplicado = service.enviar_estado_cuenta(
        registro_key=registro_key,
        incluir_logs=True,
    )

    respuesta_duplicada = duplicado["respuesta"]

    assert respuesta_duplicada["status"] is False

    assert (
        respuesta_duplicada["error"]["codigo"]
        == "OPERACION_INVALIDA"
    )

    registro_final = json.loads(
        storage.download_file(
            registro_key
        ).decode("utf-8")
    )

    assert registro_final == registro

    assert registro_final["intentos_envio"] == 1

    print("Segundo intento de envío bloqueado.")

    # 8. Presentar resultados

    print("\n=== RESULTADO DEL ENVÍO REMOTO ===")

    print(f"Request ID: {respuesta['request_id']}")

    print(f"Documento ID: {envio['documento_id']}")

    print(f"Registro: {registro_key}")

    print(f"Message-ID: {envio['message_id']}")

    print(f"Fecha de envío: {envio['fecha_envio']}")

    print(f"Intentos: {envio['intentos_envio']}")

    print(f"Estado: {envio['estado_correo']}")

    print("\nEnvío remoto completado correctamente.")



@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_EMAIL_SEND_TEST") != "true",
    reason="El envío real requiere autorización explícita.",
)
def test_lambda_remota_generar_y_enviar():

    service = LambdaService()
    storage = StorageService()

    print("\n=== FLUJO INTEGRAL REMOTO AWS LAMBDA ===")

    print(f"Función: {service.function_name}")
    print(f"Región: {service.region}")

    # 1. Ejecutar generación y envío
    # mediante una única invocación

    resultado = service.generar_y_enviar(
        id_cliente=CLIENTE_ENVIO_INTEGRAL_ID,
        incluir_logs=True,
    )

    respuesta = resultado["respuesta"]

    print("\n=== RESPUESTA DE AWS LAMBDA ===")

    print(
        json.dumps(
            respuesta,
            indent=4,
            ensure_ascii=False,
        )
    )

    if resultado["logs"]:

        print("\n=== LOGS DE EJECUCIÓN ===")
        print(resultado["logs"])

    # 2. Validar resultado general

    assert resultado["http_status"] == 200

    assert respuesta["status"] is True, respuesta

    assert respuesta["operacion"] == (
        "generar_y_enviar"
    )

    assert respuesta["request_id"]

    procesamiento = respuesta["resultado"]

    assert procesamiento["procesamiento_completo"] is True

    generacion = procesamiento["generacion"]

    envio = procesamiento["envio"]

    print("\nProcesamiento integral completado.")

    # 3. Validar generación del documento

    assert generacion["estado"] == "GENERADO"

    assert generacion["id_cliente"] == CLIENTE_ENVIO_INTEGRAL_ID

    assert generacion["estado_correo"] == "PENDIENTE"

    assert generacion["documento_id"]

    # 4. Validar resultado del envío

    assert envio["estado_correo"] == "ENVIADO"

    assert envio["modo_prueba"] is True

    assert envio["intentos_envio"] == 1

    assert envio["message_id"]

    assert envio["fecha_envio"]

    # 5. Verificar consistencia entre operaciones

    assert generacion["documento_id"] == (
        envio["documento_id"]
    )

    assert generacion["registro_key"] == (
        envio["registro_key"]
    )

    assert generacion["pdf"] == envio["pdf"]

    print("Generación y envío corresponden al mismo documento.")

    # 6. Verificar almacenamiento en S3

    pdf_key = generacion["pdf"]["key"]

    registro_key = generacion["registro_key"]

    assert storage.file_exists(pdf_key)

    assert storage.file_exists(registro_key)

    assert generacion["pdf"]["bucket"] == (
        storage.bucket_name
    )

    print("Documentos almacenados correctamente en S3.")

    # 7. Validar integridad del PDF

    pdf_content = storage.download_file(pdf_key)

    assert pdf_content.startswith(b"%PDF-")

    assert len(pdf_content) == (
        generacion["pdf"]["size"]
    )

    pdf_hash = hashlib.sha256(
        pdf_content
    ).hexdigest()

    assert pdf_hash == (
        generacion["pdf"]["sha256"]
    )

    print("Integridad SHA-256 validada.")

    # 8. Verificar registro final

    registro = json.loads(
        storage.download_file(
            registro_key
        ).decode("utf-8")
    )

    assert registro["estado"] == "GENERADO"

    assert registro["estado_correo"] == "ENVIADO"

    assert registro["documento_id"] == (
        generacion["documento_id"]
    )

    assert registro["message_id"] == (
        envio["message_id"]
    )

    assert registro["fecha_envio"] == (
        envio["fecha_envio"]
    )

    assert registro["intentos_envio"] == 1

    assert registro["modo_prueba"] is True

    print("Registro final de procesamiento validado.")

    # 9. Presentar resultados

    print("\n=== RESULTADO FINAL ===")

    print(f"Request ID: {respuesta['request_id']}")

    print(f"Documento ID: {registro['documento_id']}")

    print(f"Bucket: {storage.bucket_name}")

    print(f"PDF: {pdf_key}")

    print(f"Registro: {registro_key}")

    print(f"Tamaño PDF: {len(pdf_content)} bytes")

    print(f"SHA-256: {pdf_hash}")

    print(f"Message-ID: {registro['message_id']}")

    print(f"Fecha de envío: {registro['fecha_envio']}")

    print(f"Intentos: {registro['intentos_envio']}")

    print(f"Estado: {registro['estado_correo']}")

    print("Invocaciones Lambda realizadas: 1")

    print("\nFlujo integral remoto validado correctamente.")




@pytest.mark.integration
def test_lambda_remota_consultar_clientes_en_mora():

    service = LambdaService()

    resultado = service.consultar_clientes_en_mora(
        incluir_logs=True
    )

    respuesta = resultado["respuesta"]

    print("\n=== CONSULTA REMOTA DE CLIENTES ===")

    print(json.dumps(
        respuesta,
        indent=4,
        ensure_ascii=False,
    ))

    if resultado["logs"]:
        print(resultado["logs"])

    assert resultado["http_status"] == 200

    assert respuesta["status"] is True, respuesta

    assert respuesta["operacion"] == (
        "consultar_clientes_en_mora"
    )

    assert respuesta["request_id"]

    datos = respuesta["resultado"]

    clientes = datos["clientes"]

    assert datos["total_clientes"] == len(
        clientes
    )

    assert datos["clientes_con_correo"] == sum(
        1
        for cliente in clientes
        if cliente["correo_disponible"]
    )

    assert all(
        "correo" not in cliente
        for cliente in clientes
    )

    print("\nClientes recuperados:", len(clientes))

    print(
        "Clientes con correo:",
        datos["clientes_con_correo"]
    )

    print("Consulta remota validada correctamente.")
