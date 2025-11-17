from flask import Flask, request, jsonify
import requests
import os
import logging
from datetime import datetime

# --- Inisialisasi Flask ---
app = Flask(__name__)

# --- Logging untuk monitoring & troubleshooting ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler()  # output ke console (Render menangkap ini)
    ]
)
logger = logging.getLogger(__name__)

# --- Ambil token & chat ID dari environment variable ---
TELEGRAM_BOT_TOKEN = os.getenv('7696273057:AAHQuPoHXTDgK8tfZM_XZFDQ2MnuOxbN3Qw')
TELEGRAM_CHAT_ID = os.getenv('1087807405')

if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
    logger.error("❌ Environment variables TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID missing!")
    raise ValueError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set.")

TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

# --- Endpoint Webhook Utama ---
@app.route('/webhook', methods=['POST'])
def tradingview_webhook():
    """
    Menerima POST dari TradingView → parsing payload → kirim ke Telegram
    TradingView mengirim JSON seperti:
    {
      "symbol": "IDX:BBCA",
      "price": 9500.0,
      "time": "2025-11-17T08:30:00Z",
      "message": "Price crossed above EMA50",
      "interval": "15"
    }
    """
    try:
        # Validasi: pastikan request berisi JSON
        if not request.is_json:
            logger.warning("⚠️ Non-JSON request received.")
            return jsonify({"error": "Content-Type must be application/json"}), 400

        payload = request.get_json()
        logger.info(f"📩 Received payload: {payload}")

        # Ekstrak data penting — beri default jika tidak ada
        symbol = payload.get('symbol', 'N/A')
        price = payload.get('price', 'N/A')
        message_custom = payload.get('message', 'No custom message')
        interval = payload.get('interval', 'N/A')
        timestamp = payload.get('time', datetime.utcnow().isoformat())

        # Format pesan Telegram — rapi, informatif, profesional
        telegram_msg = (
            "🔔 *TRADINGVIEW ALERT*\n\n"
            f"🔤 Simbol: `{symbol}`\n"
            f"💰 Harga: {price}\n"
            f"⏱ Interval: {interval}m\n"
            f"📅 Waktu UTC: {timestamp}\n"
            f"💬 Pesan: {message_custom}"
        )

        # Kirim ke Telegram via API
        response = requests.post(
            TELEGRAM_API_URL,
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": telegram_msg,
                "parse_mode": "Markdown",
                "disable_web_page_preview": True
            },
            timeout=10  # batas waktu agar tidak hang
        )

        # Log respons Telegram
        if response.status_code == 200:
            logger.info("✅ Alert delivered to Telegram.")
            return jsonify({"status": "success", "message": "Alert sent"}), 200
        else:
            logger.error(f"❌ Telegram API failed: {response.status_code} - {response.text}")
            return jsonify({
                "error": "Telegram delivery failed",
                "details": response.json()
            }), 500

    except Exception as e:
        logger.exception("🚨 Exception in /webhook:")
        return jsonify({"error": "Internal server error", "details": str(e)}), 500


# --- Health Check Endpoint (opsional tapi disarankan) ---
@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "online",
        "uptime": "active",
        "timestamp": datetime.utcnow().isoformat()
    }), 200


# --- Jalankan server (Render akan memanggil ini via `gunicorn`) ---
if __name__ == '__main__':
    # Hanya untuk testing lokal — di Render, ini diabaikan
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)