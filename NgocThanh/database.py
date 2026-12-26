"""
=====================================================================
 DATABASE.PY - LÀM VIỆC VỚI CƠ SỞ DỮ LIỆU (SQLite)
=====================================================================
 Mục lục file này:
   1. Cài đặt chung (đường dẫn file CSDL, ngưỡng "sắp hết hàng")
   2. Mã hóa / kiểm tra mật khẩu
   3. Tạo bảng (users, products, customers, orders, order_items)
   4. Dữ liệu mẫu  <-- TÀI KHOẢN + MẬT KHẨU CỐ ĐỊNH NẰM Ở ĐÂY
   5. Đăng nhập (authenticate_user)
   6. Số liệu trang Tổng quan (Dashboard)
   7. Sản phẩm: xem / thêm / sửa / nhập kho / xóa
   8. Khách hàng: xem / thêm / sửa / xóa
   9. Bán hàng (tạo hóa đơn), lịch sử hóa đơn, đổi trả

 LƯU Ý: dữ liệu mẫu chỉ được thêm khi CSDL còn TRỐNG.
 Nếu sửa dữ liệu mẫu (vd: đổi mật khẩu) mà không thấy thay đổi,
 hãy xóa file "ngocthanh.db" rồi chạy lại chương trình.
=====================================================================
"""

from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterator


# =====================================================================
# 1. CÀI ĐẶT CHUNG
# =====================================================================
BASE_DIR = Path(__file__).resolve().parent      # thư mục chứa chương trình
DEFAULT_DB_PATH = BASE_DIR / "ngocthanh.db"     # file CSDL (tự tạo nếu chưa có)

# Sản phẩm còn <= số này thì bị báo "Sắp hết" (đổi số ở đây nếu muốn)
LOW_STOCK_THRESHOLD = 5


# =====================================================================
# 2. MÃ HÓA MẬT KHẨU
#    Mật khẩu KHÔNG lưu dạng chữ thường mà lưu dạng đã mã hóa,
#    nên mở file .db ra cũng không đọc được mật khẩu thật.
# =====================================================================
def _hash_password(password: str, salt: bytes | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt."""
    if salt is None:
        salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"{salt.hex()}:{digest.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    try:
        salt_hex, digest_hex = stored_hash.split(":", 1)
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        return False
    expected = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000).hex()
    return hmac.compare_digest(expected, digest_hex)


# ---------- Hàm tiện ích ----------
def format_vnd(amount: int | float) -> str:
    """Format an integer VND amount with dot thousand separators."""
    return f"{int(round(amount)):,}".replace(",", ".") + "đ"


def resolve_asset_path(image_path: str) -> str:
    """Resolve relative asset paths against BASE_DIR."""
    if not image_path:
        return ""
    p = Path(image_path)
    if not p.is_absolute():
        p = BASE_DIR / p
    return str(p) if p.is_file() else ""


class Database:
    """Lớp quản lý toàn bộ dữ liệu: bảng, dữ liệu mẫu và các thao tác thêm/sửa/xóa."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self._init_schema()          # bước 1: tạo các bảng nếu chưa có
        self._seed_initial_data()    # bước 2: thêm dữ liệu mẫu nếu bảng còn trống

    # Mở kết nối tới CSDL. Dùng "with self._connect() as conn:" ở các hàm bên dưới.
    # Nếu mọi lệnh chạy tốt -> tự lưu (commit); nếu có lỗi -> hủy hết (rollback).
    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # =================================================================
    # 3. TẠO BẢNG
    #    users       : tài khoản nhân viên (đăng nhập)
    #    products    : sản phẩm trong kho
    #    customers   : khách hàng thành viên
    #    orders      : hóa đơn bán hàng
    #    order_items : từng món hàng trong mỗi hóa đơn
    # =================================================================
    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    shift TEXT NOT NULL DEFAULT 'Ca sáng'
                );

                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sku TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    brand TEXT NOT NULL,
                    size_variant TEXT NOT NULL,
                    color TEXT NOT NULL DEFAULT '',
                    cost_price INTEGER NOT NULL DEFAULT 0,
                    sell_price INTEGER NOT NULL DEFAULT 0,
                    stock INTEGER NOT NULL DEFAULT 0,
                    image_path TEXT NOT NULL DEFAULT '',
                    description TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS customers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    full_name TEXT NOT NULL,
                    phone TEXT UNIQUE NOT NULL,
                    tier TEXT NOT NULL DEFAULT 'Thành viên',
                    points INTEGER NOT NULL DEFAULT 0,
                    total_spent INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_code TEXT UNIQUE NOT NULL,
                    created_at TEXT NOT NULL,
                    cashier_name TEXT NOT NULL,
                    customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
                    customer_name TEXT NOT NULL,
                    customer_phone TEXT NOT NULL DEFAULT '',
                    subtotal INTEGER NOT NULL,
                    discount_percent INTEGER NOT NULL DEFAULT 0,
                    discount_amount INTEGER NOT NULL DEFAULT 0,
                    total_amount INTEGER NOT NULL,
                    payment_method TEXT NOT NULL,
                    status TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                    product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
                    sku TEXT NOT NULL,
                    product_name TEXT NOT NULL,
                    size_variant TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    unit_price INTEGER NOT NULL,
                    line_total INTEGER NOT NULL
                );
                """
            )

    # =================================================================
    # 4. DỮ LIỆU MẪU (chỉ thêm khi bảng còn trống)
    # =================================================================
    def _seed_initial_data(self) -> None:
        with self._connect() as conn:
            # ---------------------------------------------------------
            # >>> TÀI KHOẢN + MẬT KHẨU CỐ ĐỊNH CỦA NHÂN VIÊN <<<
            # Mỗi dòng: (tên đăng nhập, mật khẩu, họ tên, vai trò, ca làm)
            #   - Muốn đổi tên đăng nhập / mật khẩu: sửa chữ trong dấu ngoặc kép.
            #   - Muốn thêm nhân viên: thêm 1 dòng giống hệt bên dưới.
            #   - Vai trò phải ghi ĐÚNG 1 trong 2 chữ:
            #       "Quản lý cửa hàng"  hoặc  "Nhân viên bán hàng / Thu ngân"
            #     (giống chữ trong ô "Vai trò truy cập" ở màn hình đăng nhập)
            # SAU KHI SỬA: xóa file ngocthanh.db rồi chạy lại thì mới có hiệu lực.
            # (Nhớ sửa cả dòng gợi ý mật khẩu trong controllers.py, mục LoginWindow)
            # ---------------------------------------------------------
            user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if user_count == 0:
                conn.executemany(
                    "INSERT INTO users (username, password_hash, full_name, role, shift) VALUES (?, ?, ?, ?, ?)",
                    [
                        ("admin", _hash_password("123456"), "Nguyễn Văn A", "Quản lý cửa hàng", "Ca sáng"),
                        ("thungan", _hash_password("123456"), "Trần Bảo Ngọc", "Nhân viên bán hàng / Thu ngân", "Ca chiều"),
                    ],
                )

            # ---------- Sản phẩm mẫu (kèm ảnh trong thư mục assets/products) ----------
            product_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            seed_images = {
                "SG-NK-042": "assets/products/shoe_running.png",
                "SG-YN-077": "assets/products/racket_badminton.png",
                "SG-AD-109": "assets/products/jersey_sport.png",
                "SG-LN-214": "assets/products/shoe_court.png",
                "SG-DC-305": "assets/products/resistance_band.png",
                "SG-NK-118": "assets/products/shorts_sport.png",
                "SG-AD-401": "assets/products/football_pro.png",
                "SG-DC-512": "assets/products/gym_gloves.png",
                "SG-NK-205": "assets/products/water_bottle.png",
            }
            if product_count == 0:
                # Mỗi dòng: (SKU, tên, danh mục, hãng, size, màu, giá nhập, giá bán, tồn kho, ảnh, mô tả)
                seed_products = [
                    ("SG-NK-042", "Giày chạy bộ Nike Pegasus 40", "Giày thể thao", "Nike", "Size 42", "Đen", 1850000, 2400000, 2, seed_images["SG-NK-042"], "Đệm ReactX êm ái, hỗ trợ chạy đường dài."),
                    ("SG-YN-077", "Vợt cầu lông Yonex Astrox 77", "Vợt & Bóng", "Yonex", "4U / G5", "Xanh dương", 2150000, 2700000, 1, seed_images["SG-YN-077"], "Thân vợt cân bằng hơi nặng đầu, công thủ toàn diện."),
                    ("SG-AD-109", "Áo thi đấu Adidas Aeroready", "Quần áo tập", "Adidas", "Size L", "Xanh navy", 290000, 450000, 28, seed_images["SG-AD-109"], "Vải thấm hút mồ hôi nhanh, thoáng khí."),
                    ("SG-LN-214", "Giày cầu lông Lining Saga Pro", "Giày thể thao", "Lining", "Size 41", "Trắng", 1200000, 1650000, 16, seed_images["SG-LN-214"], "Đế cao su chống trượt chuyên sân thảm."),
                    ("SG-DC-305", "Dây kháng lực Domyos 35kg", "Phụ kiện Gym", "Decathlon", "35kg / Đỏ", "Đỏ", 145000, 240000, 34, seed_images["SG-DC-305"], "Cao su đàn hồi cao tập xà đơn và phục hồi."),
                    ("SG-NK-118", "Quần short tập Nike Dri-FIT", "Quần áo tập", "Nike", "Size M", "Xám", 390000, 620000, 19, seed_images["SG-NK-118"], "Co giãn 4 chiều, phù hợp gym và chạy bộ."),
                    ("SG-AD-401", "Bóng đá Adidas UCL League", "Vợt & Bóng", "Adidas", "Size 5", "Trắng / Xanh", 620000, 890000, 3, seed_images["SG-AD-401"], "Chuẩn FIFA Quality, giữ hơi ổn định."),
                    ("SG-DC-512", "Găng tay tập tạ Nyamba 500", "Phụ kiện Gym", "Decathlon", "Size M", "Đen", 180000, 310000, 24, seed_images["SG-DC-512"], "Đệm lòng bàn tay chống chai, bảo vệ cổ tay."),
                    ("SG-NK-205", "Bình nước thể thao Nike Hyperfuel 1L", "Phụ kiện Gym", "Nike", "1000ml", "Đen", 160000, 280000, 4, seed_images["SG-NK-205"], "Nhựa không BPA, van chống rỉ nước."),
                ]
                conn.executemany(
                    """
                    INSERT INTO products (
                        sku, name, category, brand, size_variant, color,
                        cost_price, sell_price, stock, image_path, description, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [(*row, now_str) for row in seed_products],
                )
            else:
                # CSDL cũ chưa có ảnh -> gắn ảnh mẫu cho các sản phẩm mẫu
                for sku, rel_img in seed_images.items():
                    conn.execute(
                        "UPDATE products SET image_path = ? WHERE sku = ? AND (image_path IS NULL OR image_path = '')",
                        (rel_img, sku),
                    )

            # ---------- Khách hàng mẫu ----------
            customer_count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
            if customer_count == 0:
                today_dt = datetime.now()
                # Mỗi dòng: (mã KH, họ tên, SĐT, hạng, điểm, tổng chi tiêu, ngày tạo)
                seed_customers = [
                    ("KH001", "Nguyễn Minh Tuấn", "0912345678", "Vàng", 145, 14500000, today_dt.strftime("%Y-%m-%d %H:%M:%S")),
                    ("KH002", "Trần Thị Hương", "0987654321", "Bạc", 62, 6200000, today_dt.strftime("%Y-%m-%d %H:%M:%S")),
                    ("KH003", "Lê Hoàng Nam", "0905112233", "Thành viên", 18, 1800000, (today_dt - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")),
                    ("KH004", "Phạm Quang Huy", "0938445566", "VIP", 260, 26000000, (today_dt - timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S")),
                ]
                conn.executemany(
                    "INSERT INTO customers (code, full_name, phone, tier, points, total_spent, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    seed_customers,
                )

            # ---------- Hóa đơn mẫu ----------
            order_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            if order_count == 0:
                self._seed_orders(conn)

    # Tạo 5 hóa đơn mẫu (hôm nay, hôm qua, 2 ngày trước) để trang Tổng quan có số liệu
    def _seed_orders(self, conn: sqlite3.Connection) -> None:
        now = datetime.now()
        products_by_sku = {
            row["sku"]: dict(row)
            for row in conn.execute("SELECT * FROM products").fetchall()
        }
        customers_by_phone = {
            row["phone"]: dict(row)
            for row in conn.execute("SELECT * FROM customers").fetchall()
        }

        sample_orders = [
            (
                "#HD2026091",
                now.replace(hour=9, minute=15, second=0).strftime("%Y-%m-%d %H:%M:%S"),
                "Nguyễn Văn A",
                "0912345678",
                "Nguyễn Minh Tuấn",
                0,
                "Chuyển khoản QR",
                "Đã thanh toán",
                [("SG-NK-042", 1), ("SG-AD-109", 1)],
            ),
            (
                "#HD2026090",
                now.replace(hour=8, minute=42, second=0).strftime("%Y-%m-%d %H:%M:%S"),
                "Nguyễn Văn A",
                "0987654321",
                "Trần Thị Hương",
                0,
                "Thẻ POS",
                "Đã thanh toán",
                [("SG-YN-077", 1)],
            ),
            (
                "#HD2026089",
                (now - timedelta(days=1)).replace(hour=19, minute=20, second=0).strftime("%Y-%m-%d %H:%M:%S"),
                "Trần Bảo Ngọc",
                "0905112233",
                "Lê Hoàng Nam",
                0,
                "Tiền mặt",
                "Đã đổi trả",
                [("SG-AD-109", 2)],
            ),
            (
                "#HD2026088",
                (now - timedelta(days=1)).replace(hour=16, minute=5, second=0).strftime("%Y-%m-%d %H:%M:%S"),
                "Nguyễn Văn A",
                "0938445566",
                "Phạm Quang Huy",
                0,
                "Tiền mặt",
                "Đã thanh toán",
                [("SG-LN-214", 1), ("SG-DC-305", 2)],
            ),
            (
                "#HD2026087",
                (now - timedelta(days=2)).replace(hour=11, minute=30, second=0).strftime("%Y-%m-%d %H:%M:%S"),
                "Trần Bảo Ngọc",
                "",
                "Khách lẻ",
                0,
                "Tiền mặt",
                "Đã hủy",
                [("SG-NK-118", 1)],
            ),
        ]

        for order_code, created_at, cashier, phone, cname, disc_pct, method, status, items in sample_orders:
            subtotal = sum(products_by_sku[sku]["sell_price"] * qty for sku, qty in items)
            disc_amt = int(subtotal * disc_pct / 100)
            total = subtotal - disc_amt
            cust_id = customers_by_phone[phone]["id"] if phone in customers_by_phone else None
            cur = conn.execute(
                """
                INSERT INTO orders (
                    order_code, created_at, cashier_name, customer_id, customer_name,
                    customer_phone, subtotal, discount_percent, discount_amount,
                    total_amount, payment_method, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (order_code, created_at, cashier, cust_id, cname, phone, subtotal, disc_pct, disc_amt, total, method, status),
            )
            order_id = cur.lastrowid
            for sku, qty in items:
                p = products_by_sku[sku]
                conn.execute(
                    """
                    INSERT INTO order_items (
                        order_id, product_id, sku, product_name, size_variant,
                        quantity, unit_price, line_total
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (order_id, p["id"], sku, p["name"], p["size_variant"], qty, p["sell_price"], p["sell_price"] * qty),
                )

    # =================================================================
    # 5. ĐĂNG NHẬP
    #    Trả về thông tin nhân viên nếu đúng tên + mật khẩu + vai trò,
    #    sai bất kỳ thứ gì thì trả về None.
    # =================================================================
    def authenticate_user(self, username: str, password: str, role: str | None = None) -> dict[str, Any] | None:
        # Bước 1: tìm nhân viên theo tên đăng nhập
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?",
                (username.strip(),),
            ).fetchone()
        # Bước 2: không có tài khoản hoặc sai mật khẩu -> thất bại
        if not row or not _verify_password(password, row["password_hash"]):
            return None
        # Bước 3: chọn sai vai trò (vd: thu ngân chọn "Quản lý") -> thất bại
        if role and row["role"] != role:
            return None
        return dict(row)

    # =================================================================
    # 6. SỐ LIỆU TRANG TỔNG QUAN (doanh thu, số đơn, hàng sắp hết, khách mới)
    #    period: "Hôm nay" / "7 ngày qua" / "Tháng này"
    # =================================================================
    def get_dashboard_metrics(self, period: str = "Hôm nay") -> dict[str, Any]:
        # Tính mốc thời gian bắt đầu theo lựa chọn
        now = datetime.now()
        if period == "7 ngày qua":
            start_dt = (now - timedelta(days=6)).replace(hour=0, minute=0, second=0)
        elif period == "Tháng này":
            start_dt = now.replace(day=1, hour=0, minute=0, second=0)
        else:
            start_dt = now.replace(hour=0, minute=0, second=0)
        start_str = start_dt.strftime("%Y-%m-%d %H:%M:%S")

        with self._connect() as conn:
            # Tổng doanh thu + số đơn (chỉ tính đơn "Đã thanh toán")
            sales_row = conn.execute(
                """
                SELECT COALESCE(SUM(total_amount), 0) AS revenue,
                       COUNT(*) AS order_count
                FROM orders
                WHERE status = 'Đã thanh toán' AND created_at >= ?
                """,
                (start_str,),
            ).fetchone()

            # Danh sách sản phẩm sắp hết hàng
            low_stock_rows = conn.execute(
                """
                SELECT id, sku, name, size_variant, stock
                FROM products
                WHERE stock <= ?
                ORDER BY stock ASC, name ASC
                """,
                (LOW_STOCK_THRESHOLD,),
            ).fetchall()

            # Số khách hàng mới
            new_customers = conn.execute(
                "SELECT COUNT(*) FROM customers WHERE created_at >= ?",
                (start_str,),
            ).fetchone()[0]

            # Top 8 sản phẩm bán chạy (xếp theo doanh thu)
            top_products = conn.execute(
                """
                SELECT oi.sku,
                       oi.product_name,
                       COALESCE(p.category, 'Khác') AS category,
                       SUM(oi.quantity) AS sold_qty,
                       SUM(oi.line_total) AS revenue
                FROM order_items oi
                JOIN orders o ON o.id = oi.order_id
                LEFT JOIN products p ON p.id = oi.product_id
                WHERE o.status = 'Đã thanh toán' AND o.created_at >= ?
                GROUP BY oi.sku, oi.product_name, category
                ORDER BY revenue DESC, sold_qty DESC
                LIMIT 8
                """,
                (start_str,),
            ).fetchall()

        return {
            "revenue": int(sales_row["revenue"]),
            "order_count": int(sales_row["order_count"]),
            "low_stock_count": len(low_stock_rows),
            "new_customers": int(new_customers),
            "top_products": [dict(r) for r in top_products],
            "low_stock_items": [dict(r) for r in low_stock_rows],
        }

    # =================================================================
    # 7. SẢN PHẨM
    # =================================================================
    # Lấy danh sách sản phẩm, có lọc theo ô tìm kiếm / danh mục / hãng
    def list_products(
        self,
        search: str = "",
        category: str = "Tất cả danh mục",
        brand: str = "Tất cả hãng",
    ) -> list[dict[str, Any]]:
        clauses = ["1=1"]
        params: list[Any] = []
        if search.strip():
            like = f"%{search.strip()}%"
            clauses.append("(sku LIKE ? OR name LIKE ? OR brand LIKE ?)")
            params.extend([like, like, like])
        if category and not category.startswith("Tất cả"):
            clauses.append("category = ?")
            params.append(category)
        if brand and not brand.startswith("Tất cả"):
            clauses.append("brand = ?")
            params.append(brand)

        sql = f"SELECT * FROM products WHERE {' AND '.join(clauses)} ORDER BY id DESC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    # Lấy 1 sản phẩm theo id
    def get_product(self, product_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        return dict(row) if row else None

    # Lưu sản phẩm: product_id = None -> THÊM MỚI, có product_id -> SỬA
    def save_product(self, data: dict[str, Any], product_id: int | None = None) -> int:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            # ----- Thêm sản phẩm mới -----
            if product_id is None:
                cur = conn.execute(
                    """
                    INSERT INTO products (
                        sku, name, category, brand, size_variant, color,
                        cost_price, sell_price, stock, image_path, description, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        data["sku"].strip(),
                        data["name"].strip(),
                        data["category"],
                        data["brand"],
                        data["size_variant"].strip(),
                        data.get("color", "").strip(),
                        int(data.get("cost_price", 0)),
                        int(data["sell_price"]),
                        int(data["stock"]),
                        data.get("image_path", ""),
                        data.get("description", "").strip(),
                        now_str,
                    ),
                )
                return int(cur.lastrowid)

            # ----- Sửa sản phẩm đã có -----
            conn.execute(
                """
                UPDATE products
                SET sku = ?, name = ?, category = ?, brand = ?, size_variant = ?,
                    color = ?, cost_price = ?, sell_price = ?, stock = ?,
                    image_path = ?, description = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    data["sku"].strip(),
                    data["name"].strip(),
                    data["category"],
                    data["brand"],
                    data["size_variant"].strip(),
                    data.get("color", "").strip(),
                    int(data.get("cost_price", 0)),
                    int(data["sell_price"]),
                    int(data["stock"]),
                    data.get("image_path", ""),
                    data.get("description", "").strip(),
                    now_str,
                    product_id,
                ),
            )
            return product_id

    # Nhập kho nhanh: cộng thêm "delta" vào tồn kho (không cho xuống dưới 0)
    def adjust_product_stock(self, product_id: int, delta: int) -> None:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            conn.execute(
                "UPDATE products SET stock = MAX(0, stock + ?), updated_at = ? WHERE id = ?",
                (int(delta), now_str, product_id),
            )

    # Xóa sản phẩm (hóa đơn cũ vẫn giữ tên/giá món hàng)
    def delete_product(self, product_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM products WHERE id = ?", (product_id,))

    # =================================================================
    # 8. KHÁCH HÀNG
    # =================================================================
    # Lấy danh sách khách hàng, có lọc theo ô tìm kiếm / hạng thành viên
    def list_customers(self, search: str = "", tier: str = "Tất cả hạng") -> list[dict[str, Any]]:
        clauses = ["1=1"]
        params: list[Any] = []
        if search.strip():
            like = f"%{search.strip()}%"
            clauses.append("(code LIKE ? OR full_name LIKE ? OR phone LIKE ?)")
            params.extend([like, like, like])
        if tier and not tier.startswith("Tất cả"):
            clauses.append("tier = ?")
            params.append(tier)
        sql = f"SELECT * FROM customers WHERE {' AND '.join(clauses)} ORDER BY id DESC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    # Tìm khách hàng theo số điện thoại
    def find_customer_by_phone(self, phone: str) -> dict[str, Any] | None:
        cleaned = phone.strip()
        if not cleaned:
            return None
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM customers WHERE phone = ?", (cleaned,)).fetchone()
        return dict(row) if row else None

    # Lưu khách hàng: customer_id = None -> THÊM MỚI, có customer_id -> SỬA
    def save_customer(self, full_name: str, phone: str, tier: str = "Thành viên", customer_id: int | None = None) -> int:
        with self._connect() as conn:
            # ----- Thêm khách mới, mã KH tự tăng: KH001, KH002, ... -----
            if customer_id is None:
                next_num = (conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM customers").fetchone()[0])
                code = f"KH{next_num:03d}"
                cur = conn.execute(
                    "INSERT INTO customers (code, full_name, phone, tier, points, total_spent, created_at) VALUES (?, ?, ?, ?, 0, 0, ?)",
                    (code, full_name.strip(), phone.strip(), tier, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                )
                return int(cur.lastrowid)

            # ----- Sửa thông tin khách đã có -----
            conn.execute(
                "UPDATE customers SET full_name = ?, phone = ?, tier = ? WHERE id = ?",
                (full_name.strip(), phone.strip(), tier, customer_id),
            )
            return customer_id

    # Xóa khách hàng
    def delete_customer(self, customer_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM customers WHERE id = ?", (customer_id,))

    # =================================================================
    # 9. BÁN HÀNG - TẠO HÓA ĐƠN (khi bấm "Thanh Toán & In Hóa Đơn")
    #    Các bước: kiểm tra giỏ hàng -> tính tiền -> tìm/tạo khách hàng
    #    -> lưu hóa đơn -> trừ tồn kho -> cộng điểm & xếp hạng khách.
    # =================================================================
    def create_order(
        self,
        cashier_name: str,
        cart_items: list[dict[str, Any]],
        discount_percent: int,
        payment_method: str,
        customer_phone: str = "",
    ) -> dict[str, Any]:
        if not cart_items:
            raise ValueError("Giỏ hàng đang trống.")

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            # ----- Bước 1: kiểm tra từng món (còn tồn tại? đủ hàng?) và cộng tiền -----
            subtotal = 0
            verified_items: list[dict[str, Any]] = []
            for item in cart_items:
                p = conn.execute("SELECT * FROM products WHERE id = ?", (item["product_id"],)).fetchone()
                if not p:
                    raise ValueError(f"Không tìm thấy sản phẩm ID {item['product_id']}.")
                qty = int(item["quantity"])
                if qty <= 0:
                    raise ValueError("Số lượng sản phẩm phải lớn hơn 0.")
                if p["stock"] < qty:
                    raise ValueError(f"Sản phẩm '{p['name']}' chỉ còn {p['stock']} trong kho.")
                line_total = int(p["sell_price"]) * qty
                subtotal += line_total
                verified_items.append({"product": dict(p), "quantity": qty, "line_total": line_total})

            # ----- Bước 2: tính giảm giá và tổng tiền phải trả -----
            discount_percent = max(0, min(100, int(discount_percent)))
            discount_amount = int(subtotal * discount_percent / 100)
            total_amount = subtotal - discount_amount

            # ----- Bước 3: tìm khách theo SĐT; chưa có thì tự tạo khách mới -----
            #       (không nhập SĐT -> "Khách lẻ", không tích điểm)
            customer_id = None
            customer_name = "Khách lẻ"
            cleaned_phone = customer_phone.strip()
            if cleaned_phone:
                cust = conn.execute("SELECT * FROM customers WHERE phone = ?", (cleaned_phone,)).fetchone()
                if cust:
                    customer_id = cust["id"]
                    customer_name = cust["full_name"]
                else:
                    next_num = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM customers").fetchone()[0]
                    code = f"KH{next_num:03d}"
                    customer_name = f"Khách {cleaned_phone}"
                    cur_cust = conn.execute(
                        "INSERT INTO customers (code, full_name, phone, tier, points, total_spent, created_at) VALUES (?, ?, ?, 'Thành viên', 0, 0, ?)",
                        (code, customer_name, cleaned_phone, now_str),
                    )
                    customer_id = cur_cust.lastrowid

            # ----- Bước 4: tạo mã hóa đơn dạng #HD2026092 (không trùng mã cũ) -----
            next_seq = conn.execute("SELECT COALESCE(MAX(id), 0) + 2026087 FROM orders").fetchone()[0]
            order_code = f"#HD{next_seq}"
            while conn.execute("SELECT 1 FROM orders WHERE order_code = ?", (order_code,)).fetchone():
                next_seq += 1
                order_code = f"#HD{next_seq}"

            # ----- Bước 5: lưu hóa đơn -----
            cur = conn.execute(
                """
                INSERT INTO orders (
                    order_code, created_at, cashier_name, customer_id, customer_name,
                    customer_phone, subtotal, discount_percent, discount_amount,
                    total_amount, payment_method, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Đã thanh toán')
                """,
                (
                    order_code,
                    now_str,
                    cashier_name,
                    customer_id,
                    customer_name,
                    cleaned_phone,
                    subtotal,
                    discount_percent,
                    discount_amount,
                    total_amount,
                    payment_method,
                ),
            )
            order_id = int(cur.lastrowid)

            # ----- Bước 6: lưu từng món vào hóa đơn và TRỪ TỒN KHO -----
            for entry in verified_items:
                p = entry["product"]
                qty = entry["quantity"]
                conn.execute(
                    """
                    INSERT INTO order_items (
                        order_id, product_id, sku, product_name, size_variant,
                        quantity, unit_price, line_total
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (order_id, p["id"], p["sku"], p["name"], p["size_variant"], qty, p["sell_price"], entry["line_total"]),
                )
                conn.execute(
                    "UPDATE products SET stock = stock - ?, updated_at = ? WHERE id = ?",
                    (qty, now_str, p["id"]),
                )

            # ----- Bước 7: cộng điểm và xếp hạng thành viên -----
            #   Điểm: cứ 100.000đ được 1 điểm
            #   Hạng theo tổng chi tiêu: >= 20 triệu VIP, >= 10 triệu Vàng, >= 3 triệu Bạc
            #   (muốn đổi quy định thì sửa các con số bên dưới)
            if customer_id is not None:
                earned_points = total_amount // 100_000
                conn.execute(
                    "UPDATE customers SET points = points + ?, total_spent = total_spent + ? WHERE id = ?",
                    (earned_points, total_amount, customer_id),
                )
                new_spent = conn.execute("SELECT total_spent FROM customers WHERE id = ?", (customer_id,)).fetchone()[0]
                if new_spent >= 20_000_000:
                    tier = "VIP"
                elif new_spent >= 10_000_000:
                    tier = "Vàng"
                elif new_spent >= 3_000_000:
                    tier = "Bạc"
                else:
                    tier = "Thành viên"
                conn.execute("UPDATE customers SET tier = ? WHERE id = ?", (tier, customer_id))

        return self.get_order_detail(order_id)  # type: ignore[return-value]

    # ---------- Lịch sử hóa đơn: lọc theo từ khóa, trạng thái, khoảng ngày ----------
    def list_orders(
        self,
        search: str = "",
        status: str = "Tất cả",
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses = ["1=1"]
        params: list[Any] = []
        if search.strip():
            like = f"%{search.strip()}%"
            clauses.append("(order_code LIKE ? OR customer_phone LIKE ? OR customer_name LIKE ?)")
            params.extend([like, like, like])
        if status and status != "Tất cả":
            clauses.append("status = ?")
            params.append(status)
        if date_from:
            clauses.append("created_at >= ?")
            params.append(f"{date_from} 00:00:00")
        if date_to:
            clauses.append("created_at <= ?")
            params.append(f"{date_to} 23:59:59")

        sql = f"SELECT * FROM orders WHERE {' AND '.join(clauses)} ORDER BY created_at DESC, id DESC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    # ---------- Chi tiết 1 hóa đơn (kèm danh sách món hàng) ----------
    def get_order_detail(self, order_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            if not order:
                return None
            items = conn.execute("SELECT * FROM order_items WHERE order_id = ? ORDER BY id ASC", (order_id,)).fetchall()
        result = dict(order)
        result["items"] = [dict(i) for i in items]
        return result

    # ---------- Đổi / trả hàng: trả số lượng về kho, đổi trạng thái hóa đơn ----------
    def refund_order(self, order_id: int) -> dict[str, Any]:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            if not order:
                raise ValueError("Không tìm thấy hóa đơn.")
            if order["status"] != "Đã thanh toán":
                raise ValueError(f"Hóa đơn đang ở trạng thái '{order['status']}', không thể đổi trả.")
            items = conn.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
            for item in items:
                if item["product_id"] is not None:
                    conn.execute(
                        "UPDATE products SET stock = stock + ?, updated_at = ? WHERE id = ?",
                        (item["quantity"], now_str, item["product_id"]),
                    )
            conn.execute("UPDATE orders SET status = 'Đã đổi trả' WHERE id = ?", (order_id,))
        return self.get_order_detail(order_id)  # type: ignore[return-value]
