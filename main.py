import traceback
import requests
from flask import Flask, request
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
bot_error = None
debug_info = "No webhook received yet."

try:
    from app.bot import handle_callback_query, handle_message
    from app.config import TELEGRAM_BOT_TOKEN
except Exception:
    bot_error = traceback.format_exc()

@app.route("/")
def home():
    if bot_error:
        return f"<pre>{bot_error}</pre>", 500
    token_preview = (TELEGRAM_BOT_TOKEN[:8] + "...") if TELEGRAM_BOT_TOKEN else "EMPTY!"
    return f"<pre>Status: Running\nToken loaded: {token_preview}\nDebug: {debug_info}</pre>", 200

@app.route("/webhook", methods=["POST"])
def webhook():
    global debug_info
    if bot_error:
        return "bot import failed", 500
    update = request.get_json(silent=True) or {}
    debug_info = f"Received update: {update.get('update_id')} | text: {update.get('message', {}).get('text')}"
    update_id = update.get("update_id")
    if update_id is not None:
        try:
            if "callback_query" in update:
                handle_callback_query(update["callback_query"], update_id)
            elif "message" in update:
                handle_message(update["message"], update_id)
        except Exception:
            debug_info += f"\nERROR: {traceback.format_exc()}"
    return "ok", 200