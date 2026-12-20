import time
import requests
from app.config import TELEGRAM_BOT_TOKEN, ADMIN_CHAT_ID, STORE_ID
from app.products import (
    get_product_by_id,
    get_products_keyboard,
    get_sizes_keyboard,
    get_product_images,
)
from app.orders import (
    save_order,
    format_orders_summary,
    mark_order_done,
    format_stats,
    export_orders_csv,
)

BASE_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

# حفظ حالة الطلب المؤقتة لكل عميل أثناء إدخال الهاتف والعنوان
USER_STATES: dict[int, dict] = {}


def send_message(chat_id: int, text: str, reply_markup: dict | None = None) -> None:
    url = f"{BASE_URL}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        requests.post(url, json=payload, timeout=25)
    except requests.exceptions.RequestException as e:
        print("Error sending message:", e)


def send_photo(chat_id: int, photo_path: str, caption: str = "") -> None:
    url = f"{BASE_URL}/sendPhoto"
    data = {"chat_id": chat_id, "caption": caption}
    try:
        with open(photo_path, "rb") as photo_file:
            files = {"photo": photo_file}
            requests.post(url, data=data, files=files, timeout=30)
    except (OSError, requests.exceptions.RequestException) as e:
        print(f"Error sending photo ({photo_path}):", e)


def send_document(chat_id: int, filename: str, file_bytes: bytes, caption: str = "") -> None:
    url = f"{BASE_URL}/sendDocument"
    data = {"chat_id": chat_id, "caption": caption}
    files = {"document": (filename, file_bytes, "text/csv")}
    try:
        requests.post(url, data=data, files=files, timeout=30)
    except requests.exceptions.RequestException as e:
        print("Error sending document:", e)


def answer_callback_query(callback_query_id: str, text: str = "") -> None:
    url = f"{BASE_URL}/answerCallbackQuery"
    payload = {"callback_query_id": callback_query_id, "text": text}
    try:
        requests.post(url, json=payload, timeout=25)
    except requests.exceptions.RequestException as e:
        print("Error answering callback query:", e)


def ask_for_size(chat_id: int, product_id: int) -> None:
    product = get_product_by_id(product_id)
    if not product:
        send_message(
            chat_id,
            f"عذراً، لا يوجد منتج برقم ({product_id}).\nأرسل /start لعرض المنتجات المتاحة.",
        )
        return

    USER_STATES.pop(chat_id, None)
    text = (
        f"🧥 {product['name']}\n"
        f"💰 السعر: {product['price']} ج.م\n\n"
        "اختر المقاس المناسب لك:"
    )
    send_message(chat_id, text, reply_markup=get_sizes_keyboard(product))


def start_order_after_size(chat_id: int, product_id: int, size: str) -> None:
    product = get_product_by_id(product_id)
    if not product:
        send_message(chat_id, "عذراً، هذا المنتج غير متوفر حالياً. أرسل /start")
        return

    # إرسال صورة المقاس وصورة الـ 3D إن وجدت
    images = get_product_images(product, size)
    for idx, img_path in enumerate(images):
        if "3d" in img_path.lower():
            caption = f"🔄 عرض 3D (4 اتجاهات) - {product['name']}"
        elif idx == 0:
            caption = f"🧥 {product['name']} - مقاس {size} ({product['price']} ج.م)"
        else:
            caption = ""
        send_photo(chat_id, img_path, caption=caption)

    # نحفظ المنتج مع المقاس داخل اسمه ليظهر في الطلب وفي ملف Excel بدون تغيير قاعدة البيانات
    product_with_size = {
        "id": product["id"],
        "name": f"{product['name']} (مقاس {size})",
        "price": product["price"],
    }

    USER_STATES[chat_id] = {
        "step": "awaiting_phone",
        "product": product_with_size,
    }

    send_message(
        chat_id,
        f"👍 اخترت: {product_with_size['name']} ({product_with_size['price']} ج.م)\n\n"
        "من فضلك أرسل **رقم الهاتف** للتواصل:\n"
        "(أو أرسل /cancel لإلغاء الطلب)",
    )


def finalize_order(
    chat_id: int,
    user_name: str,
    product: dict,
    phone: str,
    address: str,
    update_id: int,
) -> str:
    order = save_order(
        chat_id=chat_id,
        customer_name=user_name,
        product=product,
        update_id=update_id,
        store_id=STORE_ID,
        phone=phone,
        address=address,
    )
    if ADMIN_CHAT_ID:
        admin_alert = (
            f"🔔 طلب جديد مكتمل البيانات!\n\n"
            f"رقم الطلب: #{order['order_id']}\n"
            f"العميل: {order['customer_name']}\n"
            f"📞 الهاتف: {order['phone']}\n"
            f"📍 العنوان: {order['address']}\n"
            f"🛍️ المنتج: {order['product_name']}\n"
            f"💰 السعر: {order['price']} ج.م"
        )
        send_message(int(ADMIN_CHAT_ID), admin_alert)

    return (
        f"✅ تم تسجيل طلبك بنجاح!\n\n"
        f"رقم الطلب: #{order['order_id']}\n"
        f"المنتج: {order['product_name']}\n"
        f"السعر: {order['price']} ج.م\n"
        f"📞 الهاتف: {order['phone']}\n"
        f"📍 العنوان: {order['address']}\n"
        f"الحالة: طلب جديد\n\n"
        "لعرض القائمة مرة أخرى أرسل /start"
    )


def handle_callback_query(callback_query: dict, update_id: int) -> None:
    callback_id = callback_query["id"]
    data = callback_query.get("data", "")
    user = callback_query.get("from", {})
    user_name = user.get("first_name", "عميلنا العزيز")
    chat_id = callback_query["message"]["chat"]["id"]

    print(f"Button clicked by {user_name} ({chat_id}): {data}")

    if data.startswith("order_"):
        product_id_str = data.replace("order_", "")
        if product_id_str.isdigit():
            answer_callback_query(callback_id, "اختر المقاس")
            ask_for_size(chat_id, int(product_id_str))
            return

    if data.startswith("size_"):
        parts = data.split("_", 2)
        if len(parts) == 3 and parts[1].isdigit():
            product_id = int(parts[1])
            size = parts[2]
            answer_callback_query(callback_id, f"تم اختيار مقاس {size}")
            start_order_after_size(chat_id, product_id, size)
            return

    answer_callback_query(callback_id)


def handle_message(message: dict, update_id: int) -> None:
    chat_id = message["chat"]["id"]
    text = message.get("text", "").strip()
    user_name = message.get("from", {}).get("first_name", "عميلنا العزيز")

    print(f"Received from {user_name} ({chat_id}): {text}")

    # إلغاء خطوات الطلب الحالية إذا طلب العميل ذلك
    if text in ("/cancel", "إلغاء", "الغاء"):
        USER_STATES.pop(chat_id, None)
        send_message(chat_id, "تم إلغاء الطلب الحالي. لعرض المنتجات أرسل /start")
        return

    # الأوامر الأساسية تعمل في أي وقت
    if text == "/start" or text in ("منتجات", "المنتجات", "products"):
        USER_STATES.pop(chat_id, None)
        reply = (
            f"أهلاً بك يا {user_name}! 👋\n"
            "مرحباً بك في Smart Order Bot.\n\n"
            "اختر الجاكيت الذي تريد طلبه بالضغط على الزر بالأسفل:"
        )
        send_message(chat_id, reply, reply_markup=get_products_keyboard())
        return
    elif text == "/orders" or text in ("الطلبات", "orders"):
        if str(chat_id) == str(ADMIN_CHAT_ID):
            reply = format_orders_summary(store_id=STORE_ID)
        else:
            reply = "عذراً، هذا الأمر مخصص لإدارة المتجر فقط."
        send_message(chat_id, reply)
        return
    elif text == "/export" or text in ("تصدير", "export"):
        if str(chat_id) == str(ADMIN_CHAT_ID):
            csv_bytes = export_orders_csv(store_id=STORE_ID)
            send_document(
                chat_id=chat_id,
                filename=f"orders_{STORE_ID}.csv",
                file_bytes=csv_bytes,
                caption=f"📊 ملف الطلبات الخاص بمتجر ({STORE_ID}) — جاهز للفتح على Excel.",
            )
        else:
            send_message(chat_id, "عذراً، هذا الأمر مخصص لإدارة المتجر فقط.")
        return
    elif text == "/stats" or text in ("احصائيات", "إحصائيات", "stats"):
        if str(chat_id) == str(ADMIN_CHAT_ID):
            reply = format_stats(store_id=STORE_ID)
        else:
            reply = "عذراً، هذا الأمر مخصص لإدارة المتجر فقط."
        send_message(chat_id, reply)
        return
    elif text.startswith("/done"):
        if str(chat_id) != str(ADMIN_CHAT_ID):
            reply = "عذراً، هذا الأمر مخصص لإدارة المتجر فقط."
        else:
            parts = text.split()
            if len(parts) == 2 and parts[1].isdigit():
                order_id = int(parts[1])
                updated_order = mark_order_done(order_id, store_id=STORE_ID)
                if updated_order:
                    reply = (
                        f"✅ تم إغلاق الطلب #{order_id} بنجاح!\n"
                        f"الحالة الجديدة: done"
                    )
                else:
                    reply = f"عذراً، لا يوجد طلب برقم (#{order_id})."
            else:
                reply = "الاستخدام الصحيح للأمر:\n/done رقم_الطلب\nمثال: /done 2"
        send_message(chat_id, reply)
        return

    # متابعة خطوات إدخال الهاتف والعنوان إذا كان العميل داخل طلب
    if chat_id in USER_STATES:
        state = USER_STATES[chat_id]
        if state["step"] == "awaiting_phone":
            state["phone"] = text
            state["step"] = "awaiting_address"
            send_message(
                chat_id,
                "ممتاز! الآن من فضلك أرسل **عنوان التوصيل** بالتفصيل:\n"
                "(أو أرسل /cancel لإلغاء الطلب)",
            )
            return
        elif state["step"] == "awaiting_address":
            product = state["product"]
            phone = state["phone"]
            address = text
            USER_STATES.pop(chat_id, None)
            reply = finalize_order(
                chat_id=chat_id,
                user_name=user_name,
                product=product,
                phone=phone,
                address=address,
                update_id=update_id,
            )
            send_message(chat_id, reply)
            return

    # اختيار المنتج بكتابة رقمه مباشرةً
    if text.isdigit():
        ask_for_size(chat_id, int(text))
    else:
        send_message(
            chat_id,
            f"تم استلام رسالتك: ({text})\nلعرض المنتجات المتاحة أرسل /start",
        )


def run_bot() -> None:
    print("Smart Order Bot is running... Press Ctrl+C to stop.")
    offset = None

    while True:
        try:
            url = f"{BASE_URL}/getUpdates"
            params = {"timeout": 20}
            if offset is not None:
                params["offset"] = offset

            response = requests.get(url, params=params, timeout=30)
            data = response.json()

            for update in data.get("result", []):
                update_id = update["update_id"]
                offset = update_id + 1
                if "callback_query" in update:
                    handle_callback_query(update["callback_query"], update_id)
                elif "message" in update:
                    handle_message(update["message"], update_id)

        except requests.exceptions.RequestException as e:
            print("Connection error, retrying in 5 seconds...", e)
            time.sleep(5)
        except KeyboardInterrupt:
            print("\nBot stopped by user.")
            break