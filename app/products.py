import os

IMAGES_DIR = "images"

STORE_BRAND_NAME = "VORTEX | فورتكس"

PRODUCTS = [
    {
        "id": 1,
        "code": "tiger",
        "name": "جاكيت تايجر أوت دور",
        "price": 1999,
        "sizes": ["S", "M", "L", "XL"],
    },
    {
        "id": 2,
        "code": "black",
        "name": "جاكيت بلاك إيديشن (أسود)",
        "price": 2499,
        "sizes": ["S", "M", "L", "XL"],
    },
    {
        "id": 3,
        "code": "white",
        "name": "جاكيت آيس وايت (أبيض)",
        "price": 2499,
        "sizes": ["S", "M", "L", "XL"],
    },
    {
        "id": 4,
        "code": "burgundy",
        "name": "جاكيت رويال نبيتي (VIP)",
        "price": 2700,
        "sizes": ["S", "M", "L", "XL"],
    },
]


def get_product_by_id(product_id: int) -> dict | None:
    for product in PRODUCTS:
        if product["id"] == product_id:
            return product
    return None


def get_products_keyboard() -> dict:
    keyboard = []
    for product in PRODUCTS:
        button_text = f"{product['name']} - {product['price']} ج.م"
        keyboard.append(
            [{"text": button_text, "callback_data": f"order_{product['id']}"}]
        )
    return {"inline_keyboard": keyboard}


def get_sizes_keyboard(product: dict) -> dict:
    """أزرار المقاسات لكل منتج (S, M, L, XL)"""
    sizes = product.get("sizes", [])
    rows = []
    current_row = []
    for size in sizes:
        current_row.append(
            {
                "text": f"مقاس {size}",
                "callback_data": f"size_{product['id']}_{size}",
            }
        )
        if len(current_row) == 2:
            rows.append(current_row)
            current_row = []
    if current_row:
        rows.append(current_row)
    return {"inline_keyboard": rows}


def get_quantity_keyboard(product_id: int, size: str, qty: int) -> dict:
    """مؤشر الكمية: زر -، العدد الحالي، زر +، ثم زر تأكيد"""
    return {
        "inline_keyboard": [
            [
                {"text": "➖", "callback_data": f"qty_dec_{product_id}_{size}_{qty}"},
                {"text": f"{qty}", "callback_data": "qty_noop"},
                {"text": "➕", "callback_data": f"qty_inc_{product_id}_{size}_{qty}"},
            ],
            [
                {
                    "text": "✅ تأكيد الكمية والمتابعة",
                    "callback_data": f"qty_ok_{product_id}_{size}_{qty}",
                }
            ],
        ]
    }


def get_product_images(product: dict, size: str) -> list[str]:
    """يرجع قائمة بمسارات الصور المتاحة (صورة المقاس + صورة 3D إن وجدت)"""
    code = product.get("code", "")
    candidates = [
        f"{code}_{size}",
        f"{code}_3d",
    ]
    found_paths = []
    for base_name in candidates:
        for ext in (".jpeg", ".jpg", ".png"):
            path = os.path.join(IMAGES_DIR, f"{base_name}{ext}")
            if os.path.exists(path):
                found_paths.append(path)
                break
    return found_paths