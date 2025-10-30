from flask import Flask, request
import logging
import os
from .publisher_service import publish_message
import sys
print(">>> Iniciando webhook_service.py...", flush=True)

VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "TU_TOKEN_SECRETO")

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(levelname)s] %(message)s')


@app.route('/webhook', methods=['GET', 'POST'])
def webhook_handler():
    if request.method == 'GET':
        mode = request.args.get('hub.mode')
        token = request.args.get('hub.verify_token')
        challenge = request.args.get('hub.challenge')

        if mode == 'subscribe' and token == VERIFY_TOKEN:
            logging.info("✅ Webhook verificado con éxito")
            return challenge, 200, {'Content-Type': 'text/plain'}
        else:
            logging.warning("❌ Verificación fallida: token incorrecto o modo inválido")
            return "Forbidden", 403

    elif request.method == 'POST':
        data = request.get_json(silent=True)
        if not data or 'entry' not in data:
            logging.warning("⚠️ JSON inválido o sin 'entry'")
            return "Bad Request", 400

        logging.info(f"📩 Recibido lead, publicando en Pub/Sub... {data}")
        publish_message(data)
        return 'EVENT_RECEIVED', 200

    return 'Method Not Allowed', 405


if __name__ == '__main__':
    logging.info("🚀 Iniciando Flask en modo standalone")
    app.run(host='0.0.0.0', port=8080, debug=True)
