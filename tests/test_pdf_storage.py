
import hashlib
from io import BytesIO
from uuid import uuid4

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from services.storage_service import StorageService


def generate_test_pdf() -> bytes:
    """Genera un estado de cuenta ficticio para las pruebas."""

    buffer = BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=letter)

    pdf.setTitle("Estado de cuenta - Prueba Mecodex")

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, 740, "MECODEX CLOUD AUTOMATION")

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, 700, "Estado de cuenta de prueba")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, 660, "Cliente: Cliente de prueba")
    pdf.drawString(50, 640, "Documento: DEMO-001")
    pdf.drawString(50, 620, "Saldo pendiente: $500.000")
    pdf.drawString(50, 600, "Cuotas vencidas: 2")

    pdf.drawString(
        50, 550,
        "Documento ficticio para pruebas de Amazon S3."
    )

    pdf.showPage()
    pdf.save()

    content = buffer.getvalue()
    buffer.close()

    return content


def test_pdf_storage():
    """Valida el almacenamiento y la integridad de un PDF."""

    storage = StorageService()

    document_id = str(uuid4())

    key = f"tests/statements/{document_id}.pdf"

    # 1. Generar PDF de prueba
    pdf_content = generate_test_pdf()

    assert pdf_content.startswith(b"%PDF-")

    print(f"\nBucket: {storage.bucket_name}")
    print(f"PDF generado: {len(pdf_content)} bytes")

    # 2. Calcular hash SHA-256 del documento original
    original_hash = hashlib.sha256(
        pdf_content
    ).hexdigest()

    print(f"Hash original: {original_hash}")

    # 3. Almacenar PDF
    uploaded_key = storage.upload_pdf(
        key,
        pdf_content,
    )

    assert uploaded_key == key

    print("PDF almacenado correctamente.")

    # 4. Verificar existencia
    assert storage.file_exists(key)

    print("Existencia del PDF verificada.")

    # 5. Listar documentos
    files = storage.list_files(prefix=key)

    assert any(
        file["key"] == key
        and file["size"] == len(pdf_content)
        for file in files
    )

    print("Listado y tamaño del PDF verificados.")

    # 6. Descargar documento
    downloaded_pdf = storage.download_file(key)

    print("PDF descargado correctamente.")

    # 7. Verificar integridad del documento
    downloaded_hash = hashlib.sha256(
        downloaded_pdf
    ).hexdigest()

    assert original_hash == downloaded_hash
    assert pdf_content == downloaded_pdf

    print(f"Hash descargado: {downloaded_hash}")
    print("Integridad del PDF verificada mediante SHA-256.")

    print("\nPrueba de almacenamiento PDF completada.")
