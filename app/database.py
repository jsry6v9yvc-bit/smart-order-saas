import os
import sqlite3

if os.path.exists("/data"):
    DB_FILE = "/data/smart_order.db"
elif os.environ.get("VERCEL"):
    DB_FILE = "/tmp/smart_order.db"
else:
    DB_FILE = "smart_order.db"

DB_PATH = DB_FILE


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id TEXT NOT NULL DEFAULT 'demo_store',
            update_id INTEGER UNIQUE NOT NULL,
            chat_id INTEGER NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL DEFAULT '',
            address TEXT NOT NULL DEFAULT '',
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            price INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'new',
            created_at TEXT NOT NULL
        )
    """)

    # ترقية الجدول تلقائياً إذا كان مُنشأً مسبقاً بدون الأعمدة الجديدة
    columns = [
        row["name"]
        for row in cursor.execute("PRAGMA table_info(orders)").fetchall()
    ]
    if "store_id" not in columns:
        cursor.execute(
            "ALTER TABLE orders ADD COLUMN store_id TEXT NOT NULL DEFAULT 'demo_store'"
        )
    if "phone" not in columns:
        cursor.execute(
            "ALTER TABLE orders ADD COLUMN phone TEXT NOT NULL DEFAULT ''"
        )
    if "address" not in columns:
        cursor.execute(
            "ALTER TABLE orders ADD COLUMN address TEXT NOT NULL DEFAULT ''"
        )

    conn.commit()
    conn.close()