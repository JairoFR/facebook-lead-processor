# -----------------------------
# Webhook Service (Flask + Pub/Sub Publisher)
# -----------------------------

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PUBSUB_PROJECT_ID=local-project
ENV VERIFY_TOKEN=TU_TOKEN_SECRETO
ENV PUBSUB_EMULATOR_HOST=pubsub-emulator:8085

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia el paquete completo del servicio
COPY webhook_service/ /app/webhook_service/

RUN mkdir -p /app/logs /app/data

EXPOSE 8080

# Ejecuta con Gunicorn en modo producción
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "webhook_service.webhook_service:app"]