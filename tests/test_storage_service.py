
import json
from uuid import uuid4

from services.storage_service import StorageService


def test_storage_service():
    """Valida las operaciones de almacenamiento en Amazon S3."""

    storage = StorageService()

    record_id = str(uuid4())

    key = f"tests/records/{record_id}.json"

    data = {
        "id": record_id,
        "project": "Mecodex Cloud Automation",
        "environment": "AWS Academy",
        "status": "success",
        "message": "Prueba de almacenamiento en S3",
    }

    print(f"\nBucket: {storage.bucket_name}")

    # 1. Almacenar registro JSON
    uploaded_key = storage.upload_json(key, data)

    assert uploaded_key == key

    print("Registro JSON almacenado correctamente.")

    # 2. Verificar existencia
    assert storage.file_exists(key)

    print("Existencia del archivo verificada.")

    # 3. Listar archivos
    files = storage.list_files(prefix=key)

    assert any(
        file["key"] == key for file in files
    )

    print("Listado de archivos validado.")

    # 4. Descargar archivo
    downloaded = storage.download_file(key)

    print("Archivo descargado correctamente.")

    # 5. Verificar integridad
    downloaded_data = json.loads(
        downloaded.decode("utf-8")
    )

    assert downloaded_data == data

    print("Integridad del registro verificada.")

    print("\nPrueba de almacenamiento completada.")
