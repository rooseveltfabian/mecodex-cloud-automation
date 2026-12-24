
FROM python:3.12-slim

# Configuración del entorno Python.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Directorio de trabajo.
WORKDIR /app

# Crear usuario sin privilegios de administrador.
RUN groupadd --system mecodex \
    && useradd --system \
       --gid mecodex \
       --create-home \
       mecodex

# Instalar dependencias.
COPY requirements.txt .

RUN python -m pip install --no-cache-dir \
    -r requirements.txt

# Copiar únicamente los componentes requeridos.
COPY --chown=mecodex:mecodex web/ ./web/
COPY --chown=mecodex:mecodex services/ ./services/

# Configuración segura por defecto.
ENV WEB_ENABLE_EMAIL_SEND=false

# Ejecutar con usuario no privilegiado.
USER mecodex

# Puerto interno de Flask.
EXPOSE 5000

# Verificar disponibilidad de la aplicación.
HEALTHCHECK --interval=30s \
    --timeout=5s \
    --start-period=15s \
    --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=3).close()" || exit 1

# Iniciar servidor WSGI.
CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "1", \
     "--threads", "4", \
     "--timeout", "120", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "web.app:app"]
