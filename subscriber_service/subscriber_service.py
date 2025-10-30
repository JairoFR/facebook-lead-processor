import os
import json
import time
import logging
from datetime import datetime
from google.cloud import pubsub_v1
from google.api_core.exceptions import AlreadyExists, GoogleAPICallError, RetryError
from google.api_core.exceptions import NotFound

# --- CONFIGURACIÓN ---
# Si usas el emulador local, descomenta la siguiente línea:
os.environ["PUBSUB_EMULATOR_HOST"] = "pubsub-emulator:8085"
os.environ["PUBSUB_PROJECT_ID"] = "local-project"

PROJECT_ID = os.environ["PUBSUB_PROJECT_ID"]
TOPIC_ID = "leads-topic"
SUBSCRIPTION_ID = "lead-processor-sub"

# --- LOGGING ---
log_filename = f"logs_{datetime.now().strftime('%Y-%m-%d')}.log"
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logging.info("📁 Iniciando subscriber y verificación de log file...")
# --- CLIENTES PUB/SUB ---
publisher = pubsub_v1.PublisherClient()
subscriber = pubsub_v1.SubscriberClient()

topic_path = publisher.topic_path(PROJECT_ID, TOPIC_ID)
subscription_path = subscriber.subscription_path(PROJECT_ID, SUBSCRIPTION_ID)

# --- CREAR TOPIC Y SUSCRIPCIÓN ---
try:
    publisher.create_topic(name=topic_path)
    logging.info(f"✅ Topic creado: {TOPIC_ID}")
except AlreadyExists:
    logging.info(f"⚠️ Topic ya existe: {TOPIC_ID}")

try:
    subscriber.create_subscription(name=subscription_path, topic=topic_path)
    logging.info(f"✅ Suscripción creada: {SUBSCRIPTION_ID}")
except AlreadyExists:
    logging.info(f"⚠️ Suscripción ya existe: {SUBSCRIPTION_ID}")

# --- CALLBACK ---
def callback(message: pubsub_v1.subscriber.message.Message):
    try:
        data = json.loads(message.data.decode("utf-8"))
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                if change.get("field") == "leadgen":
                    leadgen_id = change["value"].get("leadgen_id")
                    form_id = change["value"].get("form_id")

                    with open("leads.txt", "a") as f:
                        f.write(f"{datetime.now().isoformat()} | Lead ID={leadgen_id} | Form ID={form_id}\n")

                    logging.info(f"✅ Lead procesado y guardado: Lead ID={leadgen_id}, Form ID={form_id}")

        # ACK con reintento
        ack_success = False
        for attempt in range(3):
            try:
                message.ack()
                ack_success = True
                logging.info("🟢 ACK enviado.")
                break
            except Exception as e:
                logging.warning(f"⚠️ Error enviando ACK (intento {attempt+1}): {e}")
                time.sleep(1)

        if not ack_success:
            logging.error("❌ No se pudo enviar ACK después de 3 intentos.")
    except Exception as e:
        logging.error(f"❌ Error procesando mensaje: {e}")

# --- RECONEXIÓN AUTOMÁTICA ---
def start_subscriber():
    while True:
        try:
            logging.info(f"📡 Escuchando mensajes en: {subscription_path}...")

            subscriber = pubsub_v1.SubscriberClient()
            streaming_pull_future = subscriber.subscribe(subscription_path, callback=callback)
            streaming_pull_future.result()

        except NotFound as e:
            # Detecta si el emulador se reinició y faltan recursos
            logging.warning(f"⚠️ {e}. Recreando topic y suscripción...")

            try:
                publisher.create_topic(name=topic_path)
                logging.info(f"✅ Topic recreado: {TOPIC_ID}")
            except Exception:
                logging.info("ℹ️ Topic ya existe.")

            try:
                subscriber.create_subscription(name=subscription_path, topic=topic_path)
                logging.info(f"✅ Suscripción recreada: {SUBSCRIPTION_ID}")
            except Exception:
                logging.info("ℹ️ Suscripción ya existe.")

            time.sleep(3)  # espera un poco antes de reintentar

        except GoogleAPICallError as e:
            logging.warning(f"⚠️ Error de conexión: {e}. Reintentando en 5s...")
            time.sleep(5)

        except Exception as e:
            logging.error(f"❌ Error inesperado: {e}")
            time.sleep(5)

        finally:
            try:
                streaming_pull_future.cancel()
                streaming_pull_future.result(timeout=5)
            except Exception:
                pass

if __name__ == "__main__":
    start_subscriber()