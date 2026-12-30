from app.config import APP_NAME
from app.bot import run_bot


def main():
    print(f"Starting {APP_NAME}...")
    run_bot()


if __name__ == "__main__":
    main()
    import os
import threading
from flask import Flask
from app.bot import run_bot

app = Flask(__name__)


@app.route("/")
def home():
    return "Smart Order Bot is running!"


def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)


if __name__ == "__main__":
    # تشغيل سيرفر الويب الخفيف في الخلفية ليبقي البوت مستيقظاً
    threading.Thread(target=run_web, daemon=True).start()
    # تشغيل بوت تليجرام بشكل طبيعي
    run_bot()