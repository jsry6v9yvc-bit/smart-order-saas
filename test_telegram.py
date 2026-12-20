import requests
from app.config import TELEGRAM_BOT_TOKEN

url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

payload = {
    "chat_id": 8859731853,
    "text": "أهلاً بك يا عبدو! 👋\nأنا Smart Order Bot، ومستعد الآن لاستقبال طلبات متجرك."
}

try:
    response = requests.post(url, json=payload, timeout=25)
    print("Status Code:", response.status_code)
    print("Response:", response.json())
except requests.exceptions.RequestException as e:
    print("Connection Error:", e)