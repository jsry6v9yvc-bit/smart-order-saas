from datetime import datetime
from app.database import get_connection, init_db

# التأكد من إنشاء الجدول وتحديث الأعمدة عند استيراد الملف
init_db()

DEFAULT_STORE_ID = "demo_store"


def _row_to_dict(row) -> dict:
    return {
        "order_id": row["id"],
        "store_id": row["store_id"],
        "update_id": row["update_id"],
        "chat_id": row["chat_id"],
        "customer_name": row["customer_name"],
        "phone": row["phone"],
        "address": row["address"],
        "product_id": row["product_id"],
        "product_name": row["product_name"],
        "price": row["price"],
        "status": row["status"],
        "created_at": row["created_at"],
    }


def load_orders(store_id: str = DEFAULT_STORE_ID) -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM orders WHERE store_id = ? ORDER BY id ASC",
        (store_id,),
    ).fetchall()
    conn.close()
    return [_row_to_dict(row) for row in rows]


def save_order(
    chat_id: int,
    customer_name: str,
    product: dict,
    update_id: int,
    store_id: str = DEFAULT_STORE_ID,
    phone: str = "",
    address: str = "",
) -> dict:
    conn = get_connection()
    cursor = conn.cursor()

    # منع تكرار الطلب لنفس الرسالة (Idempotency)
    existing = cursor.execute(
        "SELECT * FROM orders WHERE update_id = ?", (update_id,)
    ).fetchone()
    if existing:
        conn.close()
        return _row_to_dict(existing)

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        """
        INSERT INTO orders (store_id, update_id, chat_id, customer_name, phone, address, product_id, product_name, price, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?)
        """,
        (
            store_id,
            update_id,
            chat_id,
            customer_name,
            phone,
            address,
            product["id"],
            product["name"],
            product["price"],
            created_at,
        ),
    )
    conn.commit()
    new_id = cursor.lastrowid
    row = cursor.execute("SELECT * FROM orders WHERE id = ?", (new_id,)).fetchone()
    conn.close()
    return _row_to_dict(row)


def mark_order_done(
    order_id: int, store_id: str = DEFAULT_STORE_ID
) -> dict | None:
    conn = get_connection()
    cursor = conn.cursor()
    row = cursor.execute(
        "SELECT * FROM orders WHERE id = ? AND store_id = ?",
        (order_id, store_id),
    ).fetchone()
    if not row:
        conn.close()
        return None

    cursor.execute(
        "UPDATE orders SET status = 'done' WHERE id = ? AND store_id = ?",
        (order_id, store_id),
    )
    conn.commit()
    updated_row = cursor.execute(
        "SELECT * FROM orders WHERE id = ? AND store_id = ?",
        (order_id, store_id),
    ).fetchone()
    conn.close()
    return _row_to_dict(updated_row)


def format_orders_summary(store_id: str = DEFAULT_STORE_ID) -> str:
    orders = load_orders(store_id=store_id)
    if not orders:
        return "لا توجد طلبات مسجلة حتى الآن."

    lines = [f"📦 ملخص الطلبات المسجلة ({len(orders)} طلب):"]
    for order in orders:
        contact_info = ""
        if order.get("phone") or order.get("address"):
            contact_info = f"\n   📞 {order.get('phone') or '-'} | 📍 {order.get('address') or '-'}"
        lines.append(
            f"#{order['order_id']} | {order['customer_name']} | "
            f"{order['product_name']} ({order['price']} ج.م) | {order['status']}{contact_info}"
        )
    return "\n".join(lines)


def format_stats(store_id: str = DEFAULT_STORE_ID) -> str:
    orders = load_orders(store_id=store_id)
    if not orders:
        return "لا توجد بيانات مبيعات حتى الآن."

    total_orders = len(orders)
    new_orders = sum(1 for o in orders if o.get("status") == "new")
    done_orders = sum(1 for o in orders if o.get("status") == "done")
    total_revenue = sum(o.get("price", 0) for o in orders)

    return (
        "📊 إحصائيات المتجر:\n\n"
        f"إجمالي الطلبات: {total_orders}\n"
        f"طلبات جديدة (new): {new_orders}\n"
        f"طلبات مكتملة (done): {done_orders}\n"
        f"إجمالي المبيعات: {total_revenue} ج.م"
    )
import csv
import io


def export_orders_csv(store_id: str = DEFAULT_STORE_ID) -> bytes:
    orders = load_orders(store_id=store_id)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Order ID",
            "Customer Name",
            "Phone",
            "Address",
            "Product",
            "Price (EGP)",
            "Status",
            "Created At",
        ]
    )
    for o in orders:
        writer.writerow(
            [
                o["order_id"],
                o["customer_name"],
                o.get("phone", ""),
                o.get("address", ""),
                o["product_name"],
                o["price"],
                o["status"],
                o["created_at"],
            ]
        )
    # utf-8-sig ليفتح الملف باللغة العربية بشكل سليم تماماً داخل Microsoft Excel
    return output.getvalue().encode("utf-8-sig")