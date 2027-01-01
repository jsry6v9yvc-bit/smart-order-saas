from flask import Flask, request
from dotenv import load_dotenv

load_dotenv()

from app.bot import handle_callback_query, handle_message

app = Flask(__name__)

@app.route("/")
def home():
    return "Smart Order Bot Webhook is running on Vercel!"

@app.route("/webhook", methods=["POST"])
def webhook():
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