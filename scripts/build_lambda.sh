
#!/usr/bin/env bash

set -euo pipefail

# Directorio raíz del proyecto
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$ROOT_DIR"

# Configuración
IMAGE_NAME="mecodex-lambda-build:latest"
BUILD_DIR="$ROOT_DIR/build/lambda"
DIST_DIR="$ROOT_DIR/dist"
ZIP_FILE="$DIST_DIR/mecodex-lambda.zip"

CONTAINER_ID=""

cleanup() {
    if [ -n "$CONTAINER_ID" ]; then
        docker rm "$CONTAINER_ID" >/dev/null 2>&1 || true
    fi
}

trap cleanup EXIT

echo "=== CONSTRUCCIÓN AWS LAMBDA ==="

# 1. Verificar disponibilidad de Docker

if ! docker info >/dev/null 2>&1; then
    echo "Error: Docker no está disponible."
    exit 1
fi

# 2. Preparar directorios

rm -rf "$BUILD_DIR"

mkdir -p "$BUILD_DIR"
mkdir -p "$DIST_DIR"

rm -f "$ZIP_FILE"

# 3. Construir imagen compatible con Lambda

echo ""
echo "Construyendo imagen Linux x86_64..."

docker build \
    --platform linux/amd64 \
    -f Dockerfile.lambda \
    -t "$IMAGE_NAME" \
    .

# 4. Validar importaciones dentro de Linux

echo ""
echo "Validando dependencias y manejador..."

docker run \
    --rm \
    --platform linux/amd64 \
    --entrypoint python \
    "$IMAGE_NAME" \
    -c "
import platform
import boto3
import requests
import reportlab
import PIL
import dotenv

from lambda_function import lambda_handler

assert callable(lambda_handler)
assert platform.machine() == 'x86_64'

print('Arquitectura:', platform.machine())
print('Python:', platform.python_version())
print('Dependencias verificadas.')
print('Lambda handler importado correctamente.')
"

# 5. Extraer código y dependencias

echo ""
echo "Extrayendo archivos de despliegue..."

CONTAINER_ID="$(docker create \
    --platform linux/amd64 \
    "$IMAGE_NAME")"

docker cp \
    "$CONTAINER_ID:/var/task/." \
    "$BUILD_DIR/"

# 6. Generar archivo ZIP

echo ""
echo "Generando paquete ZIP..."

(
    cd "$BUILD_DIR"
    zip -q -r "$ZIP_FILE" .
)

# 7. Verificar archivo ZIP

unzip -tq "$ZIP_FILE"

# 8. Presentar resultados

echo ""
echo "=== RESULTADO ==="

echo "Paquete generado:"
echo "$ZIP_FILE"

echo ""
echo "Tamaño comprimido:"
du -h "$ZIP_FILE"

echo ""
echo "Tamaño descomprimido:"
du -sh "$BUILD_DIR"

echo ""
echo "SHA-256:"
shasum -a 256 "$ZIP_FILE"

echo ""
echo "Construcción completada correctamente."
