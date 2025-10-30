 # -----------------------------
# Subscriber Service (Python Worker)
# -----------------------------

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PUBSUB_PROJECT_ID=local-project
ENV PUBSUB_EMULATOR_HOST=pubsub-emulator:8085

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY subscriber_service/subscriber_service.py .

RUN mkdir -p /app/logs /app/data

CMD ["python", "subscriber_service.py"]