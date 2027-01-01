import traceback
from flask import Flask, request
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
bot_error = None

try:
    from app.bot import handle_callback_query, handle_message
except Exception:
    bot_error = traceback.format_exc()

@app.route("/")
def home():
    if bot_error:
        return f"<pre>{bot_error}</pre>", 500
    return "Smart Order Bot Webhook is running on Vercel!"

@app.route("/webhook", methods=["POST"])
def webhook():
    if bot_error:
        return "bot import failed", 500
    update = request.get_json(silent=True) or {}
    update_id = update.get("update_id")
    if update_id is not None:
        try:
            if "callback_query" in update:
                handle_callback_query(update["callback_query"], update_id)
            elif "message" in update:
                handle_message(update["message"], update_id)
        except Exception as e:
            print("Error handling update:", e)
    return "ok", 200