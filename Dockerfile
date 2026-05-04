# --- ETAPA 1: Builder ---
FROM python:3.12-slim AS builder

WORKDIR /app

# Dependencias para compilar psycopg2 y otros paquetes
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements /app/requirements/
# Instalamos requirements incluyendo uvicorn
RUN pip install --no-cache-dir -r /app/requirements/base.txt

# --- ETAPA 2: Runtime ---
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Solo librerías necesarias para ejecutar
RUN apt-get update && apt-get install -y \
    libpq5 \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Creamos usuario no-root por seguridad (DevSecOps)
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

# Traemos el entorno virtual de la etapa anterior
COPY --from=builder --chown=appuser:appgroup /opt/venv /opt/venv
# Copiamos el código del proyecto
COPY --chown=appuser:appgroup . /app/

# Carpetas necesarias para archivos estáticos
# RUN mkdir -p /app/staticfiles && \
#     chown -R appuser:appgroup /app/staticfiles
# Carpetas necesarias para archivos estáticos, celery y logs
RUN mkdir -p /app/staticfiles /app/celery_data /app/logs && \
    chown -R appuser:appgroup /app/staticfiles /app/celery_data /app/logs /app

USER appuser

EXPOSE 8000
# El comando final lo maneja el docker-compose.yml