"""
=====================================================================
 FILE database.py  —  LÀM VIỆC VỚI CƠ SỞ DỮ LIỆU (SQLite)
=====================================================================
Cơ sở dữ liệu giống như một cuốn sổ có nhiều BẢNG (giống bảng Excel).
App dùng SQLite: toàn bộ dữ liệu nằm trong 1 file tên là sontung.db.

Có 5 bảng:
  • users      : tài khoản người dùng (tên, SĐT, mật khẩu đã mã hoá, điểm thưởng)
  • addresses  : địa chỉ giao hàng của từng người
  • products   : các món ăn vặt đang bán
  • vouchers   : các mã giảm giá
  • orders     : các đơn hàng đã đặt

MỤC LỤC CÁC KHỐI TRONG FILE NÀY:
  - format_vnd()                  : đổi số thành tiền, vd 85000 → "85.000đ"
  - _hash_password / _verify_password : MÃ HOÁ và KIỂM TRA MẬT KHẨU
  - SnackItem, VoucherItem        : "khuôn" chứa thông tin 1 món / 1 voucher
  - _init_schema()                : TẠO CÁC BẢNG
  - _seed_initial_data()          : THÊM DỮ LIỆU MẪU lần đầu
  - authenticate()                : KIỂM TRA ĐĂNG NHẬP
  - register_user()               : TẠO TÀI KHOẢN MỚI (ĐĂNG KÝ)
  - get_addresses / add_address   : ĐỊA CHỈ
  - list_products()               : LẤY DANH SÁCH MÓN (có lọc & tìm kiếm)
  - list_vouchers / calculate_discount : MÃ GIẢM GIÁ & TÍNH TIỀN GIẢM
  - create_order / list_orders    : ĐƠN HÀNG

Các câu lệnh viết HOA như SELECT, INSERT, UPDATE là ngôn ngữ SQL:
  SELECT = lấy dữ liệu ra     INSERT = thêm dòng mới
  UPDATE = sửa dữ liệu        WHERE  = điều kiện lọc
Dấu "?" trong câu SQL là chỗ trống, giá trị thật được truyền vào sau.
Cách này giúp an toàn, tránh bị kẻ xấu chèn lệnh SQL (lỗi "SQL injection").
=====================================================================
"""

from __future__ import annotations

import hashlib                       # Dùng để mã hoá (băm) mật khẩu
import json                          # Đổi danh sách món ↔ chuỗi chữ để lưu vào database
import secrets                       # Tạo chuỗi ngẫu nhiên an toàn (salt)
import sqlite3                       # Thư viện làm việc với SQLite
from dataclasses import dataclass    # Cách viết nhanh một lớp chỉ để chứa dữ liệu
from datetime import datetime        # Lấy ngày giờ hiện tại
from pathlib import Path
from typing import Any


# =====================================================================
#   HÀM ĐỊNH DẠNG TIỀN VIỆT NAM
# =====================================================================
def format_vnd(amount: int) -> str:
    """Đổi số thành chuỗi tiền. Ví dụ: 85000 → '85.000đ'."""
    # f"{amount:,}" cho ra "85,000" → đổi dấu phẩy thành dấu chấm → thêm chữ "đ"
    return f"{amount:,}".replace(",", ".") + "đ"


# =====================================================================
#   KHỐI MÃ HOÁ MẬT KHẨU
# =====================================================================
# Không bao giờ lưu mật khẩu thật vào database! Nếu file bị lộ, ai cũng đọc được.
# Thay vào đó ta "băm" (hash) mật khẩu: biến "123456" thành một chuỗi dài lộn xộn
# mà không thể đổi ngược lại. Khi đăng nhập, ta băm mật khẩu vừa gõ rồi so sánh.
# "salt" (muối) là chuỗi ngẫu nhiên trộn thêm vào, để 2 người cùng mật khẩu
# vẫn có chuỗi băm khác nhau.
def _hash_password(password: str, salt: str | None = None) -> str:
    """Mã hoá mật khẩu, trả về dạng 'salt:chuỗi_băm'."""
    used_salt = salt or secrets.token_hex(8)   # Chưa có salt thì tạo salt ngẫu nhiên mới
    digest = hashlib.sha256(f"{used_salt}:{password}".encode("utf-8")).hexdigest()
    return f"{used_salt}:{digest}"   # Trả về dạng 'salt:chuỗi_băm' để lưu vào database


def _verify_password(password: str, stored: str) -> bool:
    """Kiểm tra mật khẩu người dùng gõ có khớp với chuỗi đã lưu không."""
    if ":" not in stored:   # NẾU chuỗi đã lưu không đúng dạng 'salt:băm'...
        return False   # ...thì coi như sai mật khẩu
    salt, _ = stored.split(":", 1)   # Lấy lại đúng salt đã dùng lúc đăng ký
    # Băm mật khẩu vừa gõ với salt đó rồi so sánh với chuỗi đã lưu
    return secrets.compare_digest(_hash_password(password, salt), stored)


# =====================================================================
#   "KHUÔN" DỮ LIỆU CHO 1 MÓN ĂN VÀ 1 VOUCHER
# =====================================================================
# @dataclass giúp tạo nhanh một lớp chỉ dùng để chứa thông tin.
# Ví dụ dùng: item.name, item.base_price...
@dataclass
class SnackItem:
    """Thông tin 1 món ăn vặt."""
    id: int              # Mã số món
    name: str            # Tên món
    category: str        # Danh mục (Trà sữa, Gà rán...)
    emoji: str           # Hình minh hoạ bằng emoji
    rating: str          # Điểm đánh giá, vd "4.9 ★"
    sold_count: int      # Số lượng đã bán
    spice_label: str     # Nhãn độ cay / vị
    description: str     # Mô tả món
    base_price: int      # Giá gốc (size nhỏ)


@dataclass
class VoucherItem:
    """Thông tin 1 mã giảm giá."""
    id: int
    code: str            # Mã để nhập, vd "GIAM30K"
    badge_text: str      # Chữ hiện trên nhãn, vd "GIẢM 30K"
    title: str           # Tiêu đề voucher
    category: str  # 'food' | 'freeship' | 'new_user'      (loại voucher)
    discount_type: str  # 'fixed' | 'percent' | 'freeship'  (giảm số tiền cố định / giảm % / miễn ship)
    discount_value: int  # Giá trị giảm (số tiền, hoặc số % nếu là 'percent')
    max_discount: int    # Giảm tối đa bao nhiêu tiền
    min_order: int       # Đơn tối thiểu bao nhiêu tiền mới được dùng
    expiry: str          # Hạn sử dụng
    is_saved: bool       # Đã lưu vào kho voucher chưa


# #####################################################################
#   LỚP CHÍNH QUẢN LÝ CƠ SỞ DỮ LIỆU
# #####################################################################
class SnackVibeDB:
    """Quản lý mọi việc liên quan tới database: tạo bảng, dữ liệu mẫu,
    đăng nhập, voucher, đơn hàng, hồ sơ người dùng."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        """Mở kết nối tới file database (nếu chưa có file thì SQLite tự tạo)."""
        base_dir = Path(__file__).resolve().parent
        # Không truyền đường dẫn thì dùng file sontung.db nằm cạnh file code
        self.db_path = Path(db_path) if db_path else base_dir / "sontung.db"
        self.conn = sqlite3.connect(str(self.db_path))   # Mở kết nối
        # row_factory = sqlite3.Row giúp đọc dữ liệu theo tên cột: row["fullname"]
        self.conn.row_factory = sqlite3.Row
        self._init_schema()          # Tạo các bảng (nếu chưa có)
        self._seed_initial_data()    # Thêm dữ liệu mẫu (nếu bảng đang trống)

    def close(self) -> None:
        """Đóng kết nối database."""
        self.conn.close()

    # =================================================================
    #   KHỐI TẠO CÁC BẢNG
    # =================================================================
    # "CREATE TABLE IF NOT EXISTS" = tạo bảng nếu chưa có, có rồi thì bỏ qua.
    # Mỗi dòng trong ngoặc là 1 cột: tên cột + kiểu dữ liệu
    #   INTEGER = số nguyên, TEXT = chữ
    #   PRIMARY KEY AUTOINCREMENT = mã số tự tăng 1, 2, 3... không trùng
    #   NOT NULL = bắt buộc phải có giá trị
    #   UNIQUE   = không được trùng với dòng khác (vd 2 người không cùng SĐT)
    #   DEFAULT  = giá trị mặc định nếu không điền
    #   FOREIGN KEY = cột này trỏ tới bảng khác (vd địa chỉ thuộc về user nào)
    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fullname TEXT NOT NULL,
                phone TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE,
                dob TEXT DEFAULT '15/08/2003',
                password_hash TEXT NOT NULL,
                tier TEXT DEFAULT 'Thành viên Vàng 👑',
                points INTEGER DEFAULT 1250
            );

            CREATE TABLE IF NOT EXISTS addresses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                label TEXT NOT NULL,
                is_default INTEGER DEFAULT 0,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                emoji TEXT NOT NULL,
                rating TEXT NOT NULL,
                sold_count INTEGER NOT NULL,
                spice_label TEXT NOT NULL,
                description TEXT NOT NULL,
                base_price INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS vouchers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                badge_text TEXT NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                discount_type TEXT NOT NULL,
                discount_value INTEGER NOT NULL,
                max_discount INTEGER NOT NULL,
                min_order INTEGER NOT NULL,
                expiry TEXT NOT NULL,
                is_saved INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_code TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL,
                items_summary TEXT NOT NULL,
                items_json TEXT NOT NULL,
                store_name TEXT NOT NULL,
                address_text TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                subtotal INTEGER NOT NULL,
                discount INTEGER NOT NULL,
                total INTEGER NOT NULL,
                thumb_emoji TEXT NOT NULL,
                user_rating INTEGER DEFAULT 0,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
            """
        )
        self.conn.commit()   # commit = "lưu lại" các thay đổi vào file

    # =================================================================
    #   KHỐI THÊM DỮ LIỆU MẪU (chỉ chạy khi bảng còn trống)
    # =================================================================
    def _seed_initial_data(self) -> None:
        cur = self.conn.cursor()

        # ----- 1) Tài khoản demo: SĐT 0912345678, mật khẩu 123456 -----
        # "SELECT COUNT(*)" = đếm số dòng. Bằng 0 nghĩa là bảng còn trống.
        if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            cur.execute(
                """
                INSERT INTO users (fullname, phone, email, dob, password_hash, tier, points)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Sơn Tùng",
                    "0912345678",
                    "sontung",
                    "15/08/2003",
                    _hash_password("123456"),   # Lưu mật khẩu ĐÃ MÃ HOÁ
                    "Thành viên Vàng 👑",
                    1250,
                ),
            )
            user_id = cur.lastrowid   # Lấy id của người vừa thêm
            # Thêm 2 địa chỉ cho người dùng demo (số 1 ở cuối = địa chỉ mặc định)
            cur.executemany(
                "INSERT INTO addresses (user_id, label, is_default) VALUES (?, ?, ?)",
                [
                    (user_id, "Nhà riêng: 123 Lê Duẩn, TP. Vinh", 1),
                    (user_id, "Trường học: Đại học Vinh", 0),
                ],
            )

        # ----- 2) Thực đơn món ăn -----
        # Mỗi món theo thứ tự: tên, danh mục, emoji, đánh giá, đã bán, nhãn vị, mô tả, giá
        if cur.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            products = [
                (
                    "Bánh Tráng Trộn Đặc Biệt",
                    "Bánh tráng",
                    "🥙",
                    "4.9 ★",
                    312,
                    "Cay vừa 🌶️",
                    "Bánh tráng dẻo trộn bò khô, trứng cút, xoài bào sợi và sốt me tắc đậm đà.",
                    35000,
                ),
                (
                    "Trà Sữa Đường Đen",
                    "Trà sữa",
                    "🧋",
                    "4.9 ★",
                    420,
                    "Ngọt thanh 🍯",
                    "Sữa tươi thanh trùng kết hợp trân châu đường đen nấu ấm mềm dẻo.",
                    32000,
                ),
                (
                    "Gà Rán Sốt Cay Phô Mai",
                    "Gà rán",
                    "🍗",
                    "4.9 ★",
                    230,
                    "Cay nồng 🌶️",
                    "Gà rán giòn rụm phủ sốt cay Hàn Quốc đậm đà cùng phô mai kéo sợi béo ngậy.",
                    35000,
                ),
                (
                    "Xiên Que Thập Cẩm",
                    "Xiên que",
                    "🍢",
                    "4.7 ★",
                    185,
                    "Cay nhẹ 🌶️",
                    "Combo cá viên, bò viên, xúc xích phô mai chiên giòn chấm sốt me cay.",
                    28000,
                ),
                (
                    "Donut Socola Hạnh Nhân",
                    "Đồ ngọt",
                    "🍩",
                    "4.9 ★",
                    164,
                    "Ngọt dịu 🍫",
                    "Bánh donut nướng mềm phủ socola đen Bỉ và hạnh nhân rang giòn thơm.",
                    25000,
                ),
                (
                    "Khoai Tây Lắc Phô Mai",
                    "Đồ ngọt",
                    "🍟",
                    "4.8 ★",
                    276,
                    "Béo giòn 🧀",
                    "Khoai tây cọng lớn chiên vàng giòn, lắc đều bột phô mai mặn ngọt.",
                    30000,
                ),
                (
                    "Trà Đào Cam Sả",
                    "Trà sữa",
                    "🍑",
                    "4.8 ★",
                    290,
                    "Thanh mát 🧊",
                    "Trà đen ủ lạnh thơm hương sả, cam vàng tươi và đào miếng giòn ngọt.",
                    25000,
                ),
                (
                    "Bánh Tráng Cuộn Bơ",
                    "Bánh tráng",
                    "🌯",
                    "4.8 ★",
                    198,
                    "Béo cay 🌶️",
                    "Bánh tráng cuốn hành phi, trứng cút và sốt bơ trứng gà béo ngậy.",
                    30000,
                ),
                (
                    "Cánh Gà Chiên Nước Mắm",
                    "Gà rán",
                    "🍖",
                    "4.9 ★",
                    245,
                    "Đậm đà 🔥",
                    "Cánh gà chiên giòn rưới nước mắm tỏi ớt sánh kẹo thơm nức mũi.",
                    42000,
                ),
            ]
            # executemany = chạy câu INSERT cho TỪNG món trong danh sách
            cur.executemany(
                """
                INSERT INTO products
                (name, category, emoji, rating, sold_count, spice_label, description, base_price)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                products,
            )

        # ----- 3) Mã giảm giá mẫu -----
        # Thứ tự: mã, nhãn, tiêu đề, loại, kiểu giảm, giá trị, giảm tối đa, đơn tối thiểu, hạn dùng, đã lưu
        if cur.execute("SELECT COUNT(*) FROM vouchers").fetchone()[0] == 0:
            vouchers = [
                ("GIAM30K", "GIẢM 30K", "Đại Tiệc Bữa Xế Chiều", "food", "fixed", 30000, 30000, 80000, "30/12/2026", 1),
                ("FREESHIP15", "FREESHIP 15K", "Miễn Phí Vận Chuyển Vinh", "freeship", "freeship", 15000, 15000, 50000, "30/12/2026", 1),
                ("SNACK50", "GIẢM 50%", "Chào Bạn Mới SnackVibe", "new_user", "percent", 50, 40000, 60000, "31/12/2026", 1),
                ("COMBO20K", "GIẢM 20K", "Combo Trà Sữa & Gà Rán", "food", "fixed", 20000, 20000, 70000, "28/12/2026", 1),
                ("FREESHIP20", "FREESHIP 20K", "Freeship Khung Giờ Vàng", "freeship", "freeship", 20000, 20000, 60000, "30/12/2026", 0),
                ("XIENQUE15", "GIẢM 15K", "Bánh Tráng & Xiên Que", "food", "fixed", 15000, 15000, 45000, "29/12/2026", 1),
            ]
            cur.executemany(
                """
                INSERT INTO vouchers
                (code, badge_text, title, category, discount_type, discount_value, max_discount, min_order, expiry, is_saved)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                vouchers,
            )

        # ----- 4) Một vài đơn hàng cũ mẫu (để trang Lịch sử có dữ liệu) -----
        if cur.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
            uid = cur.execute("SELECT id FROM users LIMIT 1").fetchone()[0]
            orders = [
                (
                    "#SV202645",
                    uid,
                    "14/12/2026 15:30",
                    "Hoàn thành",
                    "2x Bánh tráng trộn đặc biệt, 1x Trà sữa matcha",
                    # json.dumps: đổi danh sách món thành 1 chuỗi chữ để lưu được vào cột TEXT
                    json.dumps(
                        [
                            {"product_id": 1, "name": "Bánh Tráng Trộn Đặc Biệt", "emoji": "🥙", "note": "Size Vừa • Cay vừa", "unit_price": 35000, "qty": 1},
                            {"product_id": 2, "name": "Trà Sữa Đường Đen", "emoji": "🧋", "note": "50% đường • Trân châu", "unit_price": 32000, "qty": 1},
                        ],
                        ensure_ascii=False,
                    ),
                    "Quán Cô Ba",
                    "123 Lê Duẩn, TP. Vinh",
                    "Ví MoMo",
                    85000,
                    0,
                    85000,
                    "🥙",
                ),
                (
                    "#SV202612",
                    uid,
                    "12/12/2026 19:45",
                    "Hoàn thành",
                    "1x Gà rán sốt cay phô mai, 1x Khoai tây lắc",
                    json.dumps(
                        [
                            {"product_id": 3, "name": "Gà Rán Sốt Cay Phô Mai", "emoji": "🍗", "note": "Size Vừa • Cay vừa", "unit_price": 45000, "qty": 1},
                            {"product_id": 6, "name": "Khoai Tây Lắc Phô Mai", "emoji": "🍟", "note": "Phô mai lắc thêm", "unit_price": 30000, "qty": 1},
                        ],
                        ensure_ascii=False,
                    ),
                    "Crispy Vibe",
                    "123 Lê Duẩn, TP. Vinh",
                    "Tiền mặt khi nhận hàng",
                    75000,
                    0,
                    75000,
                    "🍗",
                ),
                (
                    "#SV202598",
                    uid,
                    "10/12/2026 14:10",
                    "Đã hủy",
                    "2x Trà đào cam sả, 1x Xiên que thập cẩm",
                    json.dumps(
                        [
                            {"product_id": 7, "name": "Trà Đào Cam Sả", "emoji": "🍑", "note": "Ít đá", "unit_price": 25000, "qty": 1},
                            {"product_id": 4, "name": "Xiên Que Thập Cẩm", "emoji": "🍢", "note": "Sốt me cay", "unit_price": 28000, "qty": 1},
                        ],
                        ensure_ascii=False,
                    ),
                    "Mochi House",
                    "Đại học Vinh",
                    "Ví MoMo",
                    58000,
                    0,
                    58000,
                    "🧋",
                ),
            ]
            cur.executemany(
                """
                INSERT INTO orders
                (order_code, user_id, created_at, status, items_summary, items_json,
                 store_name, address_text, payment_method, subtotal, discount, total, thumb_emoji)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                orders,
            )

        self.conn.commit()   # Lưu tất cả dữ liệu mẫu vào file

    # ------------------------------------------------------------------
    # Authentication & Profile  (ĐĂNG NHẬP, ĐĂNG KÝ, HỒ SƠ)
    # ------------------------------------------------------------------

    # =================================================================
    #   KHỐI KIỂM TRA ĐĂNG NHẬP
    # =================================================================
    def authenticate(self, identifier: str, password: str) -> dict[str, Any] | None:
        """Kiểm tra tài khoản. 'identifier' có thể là SĐT hoặc email.

        Đúng → trả về thông tin người dùng (dạng dict). Sai → trả về None.
        """
        ident = identifier.strip()   # strip() = bỏ dấu cách thừa ở 2 đầu
        # Tìm người dùng có SĐT khớp, HOẶC email khớp (không phân biệt hoa/thường)
        row = self.conn.execute(
            "SELECT * FROM users WHERE phone = ? OR LOWER(email) = LOWER(?)",
            (ident, ident),
        ).fetchone()
        # Có người dùng đó VÀ mật khẩu đúng → đăng nhập thành công
        if row and _verify_password(password, row["password_hash"]):
            return dict(row)   # Đăng nhập ĐÚNG → trả về thông tin người dùng
        return None   # Đăng nhập SAI → trả về None (không có gì)

    # =================================================================
    #   KHỐI TẠO TÀI KHOẢN MỚI (ĐĂNG KÝ)
    # =================================================================
    def register_user(self, fullname: str, phone: str, password: str) -> tuple[bool, str, dict[str, Any] | None]:
        """Tạo tài khoản mới. Trả về (thành công?, câu thông báo, thông tin người dùng)."""
        clean_name = fullname.strip()
        clean_phone = phone.strip()
        # Kiểm tra 1: không được bỏ trống, mật khẩu ít nhất 4 ký tự
        if not clean_name or not clean_phone or len(password) < 4:
            return False, "Vui lòng nhập đầy đủ họ tên, số điện thoại và mật khẩu (>= 4 ký tự).", None   # Báo lỗi: thiếu thông tin

        # Kiểm tra 2: số điện thoại đã có người dùng chưa?
        exists = self.conn.execute("SELECT id FROM users WHERE phone = ?", (clean_phone,)).fetchone()
        if exists:   # NẾU đã có người dùng SĐT này...
            return False, "Số điện thoại này đã được đăng ký.", None   # ...báo lỗi trùng SĐT

        # Thêm người dùng mới vào bảng users (mật khẩu được mã hoá trước khi lưu)
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO users (fullname, phone, email, dob, password_hash, tier, points)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean_name,
                clean_phone,
                f"{clean_phone}@snackvibe.vn",   # Email tạm tạo từ SĐT
                "01/01/2004",                     # Ngày sinh mặc định
                _hash_password(password),
                "Thành viên Mới ✨",
                100,                              # Tặng 100 điểm khi đăng ký
            ),
        )
        uid = cur.lastrowid   # id của người vừa tạo
        # Tạo sẵn 1 địa chỉ mặc định cho người dùng mới
        cur.execute(
            "INSERT INTO addresses (user_id, label, is_default) VALUES (?, ?, 1)",
            (uid, "Nhà riêng: 123 Lê Duẩn, TP. Vinh"),
        )
        self.conn.commit()
        # Đọc lại thông tin người dùng vừa tạo để trả về
        user = dict(self.conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone())
        return True, "Tạo tài khoản thành công!", user   # Báo thành công kèm thông tin người dùng mới

    def get_user(self, user_id: int) -> dict[str, Any] | None:
        """Lấy thông tin 1 người dùng theo id."""
        row = self.conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None   # Tìm thấy → trả về dict, không thấy → None

    # =================================================================
    #   KHỐI CẬP NHẬT HỒ SƠ CÁ NHÂN
    # =================================================================
    def update_user_profile(self, user_id: int, fullname: str, phone: str, email: str, dob: str) -> dict[str, Any] | None:
        """Sửa tên, SĐT, email, ngày sinh rồi trả về thông tin mới."""
        self.conn.execute(
            "UPDATE users SET fullname = ?, phone = ?, email = ?, dob = ? WHERE id = ?",
            (fullname.strip(), phone.strip(), email.strip(), dob.strip(), user_id),
        )
        self.conn.commit()
        return self.get_user(user_id)   # Đọc lại và trả về thông tin mới nhất

    # ------------------------------------------------------------------
    # Addresses  (ĐỊA CHỈ GIAO HÀNG)
    # ------------------------------------------------------------------
    def get_addresses(self, user_id: int) -> list[dict[str, Any]]:
        """Lấy tất cả địa chỉ của 1 người dùng."""
        rows = self.conn.execute(
            "SELECT * FROM addresses WHERE user_id = ? ORDER BY id ASC",   # ORDER BY = sắp xếp
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]   # Đổi từng dòng thành dict rồi trả về danh sách

    def set_default_address(self, user_id: int, address_id: int) -> None:
        """Chọn 1 địa chỉ làm mặc định."""
        # Bước 1: bỏ mặc định của TẤT CẢ địa chỉ
        self.conn.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
        # Bước 2: đặt mặc định cho địa chỉ được chọn
        self.conn.execute(
            "UPDATE addresses SET is_default = 1 WHERE id = ? AND user_id = ?",
            (address_id, user_id),
        )
        self.conn.commit()

    def add_address(self, user_id: int, label: str) -> dict[str, Any]:
        """Thêm địa chỉ mới và đặt nó làm mặc định luôn."""
        cur = self.conn.cursor()
        cur.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user_id,))
        cur.execute(
            "INSERT INTO addresses (user_id, label, is_default) VALUES (?, ?, 1)",
            (user_id, label.strip()),
        )
        self.conn.commit()
        row = self.conn.execute("SELECT * FROM addresses WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)   # Trả về địa chỉ vừa thêm

    # ------------------------------------------------------------------
    # Products & Vouchers  (MÓN ĂN & MÃ GIẢM GIÁ)
    # ------------------------------------------------------------------

    # =================================================================
    #   KHỐI LẤY DANH SÁCH MÓN (có lọc danh mục + tìm kiếm)
    # =================================================================
    def list_products(self, category: str = "Tất cả", query: str = "") -> list[SnackItem]:
        # Bắt đầu với câu "lấy tất cả". "WHERE 1=1" luôn đúng, chỉ để dễ nối thêm điều kiện "AND ..."
        sql = "SELECT * FROM products WHERE 1=1"
        params: list[Any] = []
        # Có chọn danh mục cụ thể → thêm điều kiện lọc danh mục
        if category and category != "Tất cả":
            sql += " AND category = ?"
            params.append(category)
        # Có gõ chữ tìm kiếm → tìm tên món CÓ CHỨA chữ đó
        # (LIKE '%chữ%' nghĩa là "chứa chữ này ở bất kỳ đâu")
        if query.strip():
            sql += " AND LOWER(name) LIKE ?"
            params.append(f"%{query.strip().lower()}%")
        sql += " ORDER BY id ASC"
        rows = self.conn.execute(sql, params).fetchall()
        # Đổi từng dòng dữ liệu thành 1 đối tượng SnackItem
        return [SnackItem(**dict(r)) for r in rows]

    def list_vouchers(self, category: str = "all") -> list[VoucherItem]:
        """Lấy danh sách voucher, có thể lọc theo loại (food / freeship / new_user)."""
        sql = "SELECT * FROM vouchers"
        params: list[Any] = []
        if category != "all":   # NẾU không phải 'tất cả' → thêm điều kiện lọc theo loại
            sql += " WHERE category = ?"
            params.append(category)
        sql += " ORDER BY id ASC"
        rows = self.conn.execute(sql, params).fetchall()
        # Đổi từng dòng thành đối tượng VoucherItem
        return [
            VoucherItem(
                id=r["id"],
                code=r["code"],
                badge_text=r["badge_text"],
                title=r["title"],
                category=r["category"],
                discount_type=r["discount_type"],
                discount_value=r["discount_value"],
                max_discount=r["max_discount"],
                min_order=r["min_order"],
                expiry=r["expiry"],
                is_saved=bool(r["is_saved"]),
            )
            for r in rows   # LẶP qua từng dòng dữ liệu để tạo VoucherItem
        ]

    def get_voucher_by_code(self, code: str) -> VoucherItem | None:
        """Tìm voucher theo mã (không phân biệt chữ hoa/thường). Không thấy → None."""
        r = self.conn.execute(
            "SELECT * FROM vouchers WHERE UPPER(code) = UPPER(?)",
            (code.strip(),),
        ).fetchone()
        if not r:   # NẾU không tìm thấy mã...
            return None   # ...trả về None
        return VoucherItem(   # Tìm thấy → đóng gói thành VoucherItem rồi trả về
            id=r["id"],
            code=r["code"],
            badge_text=r["badge_text"],
            title=r["title"],
            category=r["category"],
            discount_type=r["discount_type"],
            discount_value=r["discount_value"],
            max_discount=r["max_discount"],
            min_order=r["min_order"],
            expiry=r["expiry"],
            is_saved=bool(r["is_saved"]),
        )

    def save_voucher_code(self, code: str) -> tuple[bool, str]:
        """Lưu mã sự kiện người dùng tự gõ vào kho voucher."""
        clean = code.strip().upper()
        if not clean:   # NẾU người dùng chưa gõ mã...
            return False, "Vui lòng nhập mã giảm giá."   # ...báo lỗi
        # Trường hợp 1: mã đã có sẵn → chỉ cần đánh dấu "đã lưu"
        existing = self.get_voucher_by_code(clean)
        if existing:   # NẾU mã đã có trong database...
            self.conn.execute("UPDATE vouchers SET is_saved = 1 WHERE id = ?", (existing.id,))
            self.conn.commit()
            return True, f"Đã lưu mã {existing.code} ({existing.badge_text})!"   # ...báo đã lưu

        # Trường hợp 2: mã chưa có → tạo mới 1 voucher giảm 25.000đ
        # (Lưu ý: gõ mã gì cũng được tạo, đây là điểm có thể cải thiện sau)
        self.conn.execute(
            """
            INSERT INTO vouchers
            (code, badge_text, title, category, discount_type, discount_value, max_discount, min_order, expiry, is_saved)
            VALUES (?, ?, ?, 'food', 'fixed', 25000, 25000, 60000, '31/12/2026', 1)
            """,
            (clean, "GIẢM 25K", f"Mã Sự Kiện {clean}"),
        )
        self.conn.commit()
        return True, f"Đã lưu mã mới {clean} (Giảm 25.000đ)!"   # Báo đã tạo và lưu mã mới

    def mark_voucher_saved(self, voucher_id: int) -> None:
        """Đánh dấu 1 voucher là đã lưu."""
        self.conn.execute("UPDATE vouchers SET is_saved = 1 WHERE id = ?", (voucher_id,))
        self.conn.commit()

    # =================================================================
    #   KHỐI TÍNH TIỀN ĐƯỢC GIẢM
    # =================================================================
    def calculate_discount(self, voucher: VoucherItem | None, subtotal: int) -> int:
        """Tính số tiền được giảm khi dùng voucher cho đơn có giá 'subtotal'."""
        # Không có voucher, đơn bằng 0, hoặc chưa đủ đơn tối thiểu → không giảm
        if not voucher or subtotal <= 0 or subtotal < voucher.min_order:
            return 0   # ...thì giảm 0đ
        # Giảm theo phần trăm: vd 50% của 100.000đ = 50.000đ, nhưng không quá max_discount
        if voucher.discount_type == "percent":
            raw = int(subtotal * voucher.discount_value / 100)
            return min(raw, voucher.max_discount, subtotal)   # Lấy số NHỎ NHẤT trong 3 số: tiền giảm theo %, giảm tối đa, tổng đơn
        # Giảm số tiền cố định: vd giảm 30.000đ (không giảm quá tổng tiền đơn)
        return min(voucher.discount_value, voucher.max_discount, subtotal)

    # ------------------------------------------------------------------
    # Orders  (ĐƠN HÀNG)
    # ------------------------------------------------------------------
    def list_orders(self, user_id: int, status_filter: str = "Tất cả trạng thái", search: str = "") -> list[dict[str, Any]]:
        """Lấy các đơn của 1 người, có thể lọc theo trạng thái và tìm kiếm."""
        sql = "SELECT * FROM orders WHERE user_id = ?"
        params: list[Any] = [user_id]
        # Lọc theo trạng thái (Hoàn thành / Đã hủy...)
        if status_filter and status_filter != "Tất cả trạng thái":
            sql += " AND status = ?"
            params.append(status_filter)
        # Tìm theo mã đơn, ngày đặt hoặc tên món
        if search.strip():
            q = f"%{search.strip().lower()}%"
            sql += " AND (LOWER(order_code) LIKE ? OR LOWER(created_at) LIKE ? OR LOWER(items_summary) LIKE ?)"
            params.extend([q, q, q])
        sql += " ORDER BY id DESC"   # DESC = đơn mới nhất lên đầu
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]   # Trả về danh sách đơn (mỗi đơn là 1 dict)

    # =================================================================
    #   KHỐI TẠO ĐƠN HÀNG MỚI (lưu vào database)
    # =================================================================
    def create_order(
        self,
        user_id: int,
        cart_items: list[dict[str, Any]],
        address_text: str,
        payment_method: str,
        subtotal: int,
        discount: int,
        total: int,
    ) -> dict[str, Any]:
        # Mã đơn tạo từ giờ-phút-giây hiện tại, vd 14:05:09 → "#SV140509"
        # (Lưu ý: 2 đơn đặt trùng giờ-phút-giây sẽ trùng mã → lỗi. Có thể cải thiện sau.)
        order_code = f"#SV{datetime.now().strftime('%H%M%S')}"
        now_str = datetime.now().strftime("%d/%m/%Y %H:%M")   # Ngày giờ đặt, vd "19/12/2026 14:05"
        # Câu tóm tắt món, vd "1x Trà Sữa Đường Đen, 2x Xiên Que Thập Cẩm"
        summary = ", ".join(f"{it['qty']}x {it['name']}" for it in cart_items)
        thumb = cart_items[0]["emoji"] if cart_items else "🍔"   # Lấy emoji món đầu làm ảnh đại diện
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO orders
            (order_code, user_id, created_at, status, items_summary, items_json,
             store_name, address_text, payment_method, subtotal, discount, total, thumb_emoji)
            VALUES (?, ?, ?, 'Đang giao', ?, ?, 'SnackVibe Kitchen', ?, ?, ?, ?, ?, ?)
            """,
            (
                order_code,
                user_id,
                now_str,
                summary,
                json.dumps(cart_items, ensure_ascii=False),   # Lưu chi tiết các món dạng chuỗi JSON
                address_text,
                payment_method,
                subtotal,
                discount,
                total,
                thumb,
            ),
        )
        # CỘNG ĐIỂM THƯỞNG: cứ 1.000đ được 1 điểm, ít nhất 10 điểm mỗi đơn
        earned_points = max(10, total // 1000)
        cur.execute("UPDATE users SET points = points + ? WHERE id = ?", (earned_points, user_id))
        self.conn.commit()
        # Đọc lại đơn vừa tạo để trả về
        row = self.conn.execute("SELECT * FROM orders WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)   # Trả về đơn vừa tạo

    def rate_order(self, order_id: int, stars: int) -> None:
        """Lưu số sao người dùng đánh giá cho 1 đơn."""
        self.conn.execute("UPDATE orders SET user_rating = ? WHERE id = ?", (stars, order_id))
        self.conn.commit()

    def complete_order(self, order_code: str) -> None:
        """Đổi trạng thái đơn thành 'Hoàn thành' (khi giao xong)."""
        self.conn.execute(
            "UPDATE orders SET status = 'Hoàn thành' WHERE order_code = ?",
            (order_code,),
        )
        self.conn.commit()
