"""Phần LƯU DỮ LIỆU của HaiDang, dùng cơ sở dữ liệu SQLite (file haidang.db).

Gồm 6 bảng:
  - users          : tài khoản (tên, email, mật khẩu đã mã hoá)
  - recovery_codes : mã khôi phục dùng khi quên mật khẩu (đã mã hoá)
  - user_profiles  : cân nặng, chiều cao, tuổi... của từng người
  - foods          : kho món ăn
  - daily_logs     : nhật ký các bữa đã ăn mỗi ngày
  - weight_logs    : cân nặng ghi lại theo từng ngày (mỗi ngày 1 lần)
"""

from contextlib import contextmanager
from datetime import date, timedelta
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import sqlite3

from nutrition import normalize_meal_type, validate_email

# File dữ liệu nằm cùng thư mục với file code này
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "haidang.db"

# Các món ăn có sẵn khi mở app lần đầu: (tên món, bữa, calo)
DEFAULT_FOODS = (
    # Bữa sáng
    ("Phở bò tái", "Bữa sáng", 430),
    ("Bánh mì ốp la 2 trứng", "Bữa sáng", 390),
    ("Yến mạch sữa tươi & chuối", "Bữa sáng", 320),
    ("Xôi xéo chả lụa", "Bữa sáng", 480),
    ("Bún bò Huế (tô vừa)", "Bữa sáng", 460),
    ("Trứng luộc (2 quả) & khoai lang", "Bữa sáng", 280),
    ("Cháo yến mạch ức gà", "Bữa sáng", 310),
    # Bữa trưa
    ("Cơm gạo lứt, ức gà áp chảo & rau luộc", "Bữa trưa", 520),
    ("Cơm trắng, thịt kho trứng & canh cải", "Bữa trưa", 650),
    ("Bún chả Hà Nội", "Bữa trưa", 580),
    ("Cơm cá hồi nướng & bông cải xanh", "Bữa trưa", 560),
    ("Cơm sườn nướng & trứng ốp", "Bữa trưa", 700),
    ("Miến gà xé & rau thơm", "Bữa trưa", 440),
    ("Salad bò trộn dầu giấm & bánh mì đen", "Bữa trưa", 470),
    # Bữa phụ
    ("Sữa chua Hy Lạp ít đường", "Bữa phụ", 130),
    ("1 quả chuối & 15g hạnh nhân", "Bữa phụ", 190),
    ("Sinh tố bơ ít sữa", "Bữa phụ", 240),
    ("1 quả táo & 1 hộp sữa tươi không đường", "Bữa phụ", 185),
    ("Bánh quy yến mạch (2 cái)", "Bữa phụ", 150),
    ("Khoai lang luộc (150g)", "Bữa phụ", 135),
    # Bữa tối
    ("Ức gà luộc, salad rau củ & 1 chén cơm", "Bữa tối", 450),
    ("Cá diêu hồng hấp gừng & canh bí đỏ", "Bữa tối", 410),
    ("Tôm rim, rau muống xào tỏi & 1 chén cơm", "Bữa tối", 490),
    ("Bún riêu cua thanh đạm", "Bữa tối", 430),
    ("Đậu hũ sốt cà chua, canh rau ngót & 1 chén cơm", "Bữa tối", 400),
    ("Thịt bò xào bông cải & khoai tây nghiền", "Bữa tối", 530),
    ("Canh chua cá lóc & 1 chén cơm trắng", "Bữa tối", 460),
)


# ===================== MÃ HOÁ MẬT KHẨU =====================
# Không bao giờ lưu mật khẩu thật. Ta trộn mật khẩu với một chuỗi ngẫu nhiên ("muối" - salt)
# rồi băm (hash) 120.000 lần. Khi đăng nhập, băm lại mật khẩu vừa gõ và so sánh kết quả.


def _hash_password(password: str, salt: bytes = None) -> tuple:
    """Băm mật khẩu. Trả về (chuỗi đã băm, muối) dạng chữ hex để lưu vào bảng."""
    if salt is None:
        salt = os.urandom(16)  # tạo 16 byte ngẫu nhiên làm muối
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return digest.hex(), salt.hex()


def _verify_password(password: str, stored_hash: str, salt_hex: str) -> bool:
    """Kiểm tra mật khẩu vừa gõ có khớp với mật khẩu đã lưu không."""
    digest_hex, _ = _hash_password(password, bytes.fromhex(salt_hex))
    # compare_digest so sánh an toàn (không để lộ thời gian so sánh)
    return hmac.compare_digest(digest_hex, stored_hash)


class Database:
    """Lớp quản lý toàn bộ việc đọc/ghi dữ liệu của app."""

    def __init__(self, db_path=None) -> None:
        # Nếu không truyền đường dẫn thì dùng file haidang.db mặc định
        if db_path is None:
            self.db_path = DEFAULT_DB_PATH
        else:
            self.db_path = Path(db_path)
        self._init_schema()
        self._seed_default_foods()

    # ===================== KẾT NỐI =====================
    # @contextmanager cho phép viết "with self._connect() as conn:".
    # Khi khối with chạy xong: tự lưu (commit) và đóng kết nối.
    # Nếu có lỗi giữa chừng: tự huỷ (rollback) các thay đổi dở dang.

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # cho phép lấy cột theo tên: row["username"]
        conn.execute("PRAGMA foreign_keys = ON")  # bật kiểm tra liên kết giữa các bảng
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ===================== TẠO BẢNG =====================

    def _init_schema(self) -> None:
        """Tạo các bảng nếu chưa có (CREATE TABLE IF NOT EXISTS)."""
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    email TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS recovery_codes (
                    user_id INTEGER PRIMARY KEY,
                    code_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS user_profiles (
                    user_id INTEGER PRIMARY KEY,
                    weight_kg REAL NOT NULL,
                    height_cm REAL NOT NULL,
                    age INTEGER NOT NULL,
                    gender TEXT NOT NULL,
                    goal TEXT NOT NULL,
                    activity TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS foods (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    meal_type TEXT NOT NULL,
                    calories INTEGER NOT NULL CHECK (calories > 0),
                    is_default INTEGER NOT NULL DEFAULT 0,
                    created_by INTEGER,
                    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS daily_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    log_date TEXT NOT NULL,
                    meal_type TEXT NOT NULL,
                    food_name TEXT NOT NULL,
                    calories INTEGER NOT NULL CHECK (calories > 0),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS weight_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    log_date TEXT NOT NULL,
                    weight_kg REAL NOT NULL,
                    UNIQUE (user_id, log_date),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                """
            )

    def _seed_default_foods(self) -> None:
        """Thêm các món có sẵn, CHỈ MỘT LẦN DUY NHẤT.

        SQLite có sẵn một ô số tên là "user_version" (mặc định = 0).
        Thêm món xong thì đặt nó = 1, nên lần sau mở app sẽ không thêm lại,
        kể cả khi người dùng đã xoá hết món.
        """
        with self._connect() as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version >= 1:
                return  # đã thêm món mặc định từ trước

            count = conn.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
            if count == 0:
                conn.executemany(
                    "INSERT INTO foods (name, meal_type, calories, is_default) VALUES (?, ?, ?, 1)",
                    DEFAULT_FOODS,
                )
            conn.execute("PRAGMA user_version = 1")

    # ===================== TÀI KHOẢN =====================

    def register_user(self, username: str, email: str, password: str) -> int:
        """Tạo tài khoản mới. Trả về id của tài khoản. Sai thông tin thì báo lỗi ValueError."""
        # Kiểm tra thông tin nhập vào
        username = username.strip()
        if len(username) < 3:
            raise ValueError("Tên người dùng phải có ít nhất 3 ký tự.")
        if " " in username:
            raise ValueError("Tên người dùng không được chứa khoảng trắng.")
        email = validate_email(email)
        if len(password) < 6:
            raise ValueError("Mật khẩu phải có ít nhất 6 ký tự.")

        pw_hash, salt = _hash_password(password)
        with self._connect() as conn:
            # Kiểm tra tên đã có người dùng chưa (không phân biệt hoa/thường)
            existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
            if existing is not None:
                raise ValueError("Tên người dùng đã tồn tại. Vui lòng chọn tên khác.")

            # Lưu tài khoản mới
            cur = conn.execute(
                "INSERT INTO users (username, email, password_hash, salt) VALUES (?, ?, ?, ?)",
                (username, email, pw_hash, salt),
            )
            return cur.lastrowid

    def authenticate_user(self, username: str, password: str):
        """Đăng nhập: đúng thì trả về thông tin người dùng (dict), sai thì trả về None."""
        username = username.strip()
        if not username or not password:
            return None

        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, username, email, password_hash, salt FROM users WHERE username = ?",
                (username,),
            ).fetchone()

        # Không có tài khoản, hoặc sai mật khẩu
        if row is None:
            return None
        if not _verify_password(password, row["password_hash"], row["salt"]):
            return None
        return {"id": row["id"], "username": row["username"], "email": row["email"]}

    # ===================== MÃ KHÔI PHỤC (khi quên mật khẩu) =====================
    # Khi đăng kí, app tạo một mã 6 chữ số và hiện cho người dùng ghi lại.
    # Muốn đặt lại mật khẩu thì phải nhập đúng mã này, nên người khác
    # dù biết tên và Gmail cũng không đổi được mật khẩu của bạn.

    def create_recovery_code(self, user_id: int) -> str:
        """Tạo mã khôi phục mới (6 chữ số) cho tài khoản, trả về mã để hiện cho người dùng."""
        # secrets.randbelow(1000000) cho số ngẫu nhiên từ 0 đến 999999 (khó đoán hơn random)
        code = f"{secrets.randbelow(1000000):06d}"  # :06d = luôn đủ 6 chữ số, thêm số 0 phía trước
        code_hash, salt = _hash_password(code)
        with self._connect() as conn:
            # Xoá mã cũ (nếu có) rồi lưu mã mới
            conn.execute("DELETE FROM recovery_codes WHERE user_id = ?", (user_id,))
            conn.execute(
                "INSERT INTO recovery_codes (user_id, code_hash, salt) VALUES (?, ?, ?)",
                (user_id, code_hash, salt),
            )
        return code

    def has_recovery_code(self, user_id: int) -> bool:
        """Tài khoản đã có mã khôi phục chưa? (tài khoản tạo từ bản cũ sẽ chưa có)"""
        with self._connect() as conn:
            row = conn.execute("SELECT user_id FROM recovery_codes WHERE user_id = ?", (user_id,)).fetchone()
        return row is not None

    def reset_password(self, username: str, email: str, recovery_code: str, new_password: str) -> None:
        """Đặt lại mật khẩu. Cần đúng cả tên, Gmail và mã khôi phục."""
        username = username.strip()
        email = validate_email(email)
        if len(new_password) < 6:
            raise ValueError("Mật khẩu mới phải có ít nhất 6 ký tự.")

        with self._connect() as conn:
            # Lấy tài khoản cùng mã khôi phục của tài khoản đó
            row = conn.execute(
                """
                SELECT users.id, users.email, recovery_codes.code_hash, recovery_codes.salt
                FROM users
                LEFT JOIN recovery_codes ON recovery_codes.user_id = users.id
                WHERE users.username = ?
                """,
                (username,),
            ).fetchone()

            # Kiểm tra tên, Gmail và mã khôi phục
            if row is None or row["email"].lower() != email.lower():
                raise ValueError("Tên người dùng hoặc Gmail không khớp.")
            if row["code_hash"] is None:
                raise ValueError("Tài khoản này chưa có mã khôi phục. Hãy đăng nhập để nhận mã.")
            if not _verify_password(recovery_code.strip(), row["code_hash"], row["salt"]):
                raise ValueError("Mã khôi phục không đúng.")

            # Lưu mật khẩu mới
            pw_hash, salt = _hash_password(new_password)
            conn.execute(
                "UPDATE users SET password_hash = ?, salt = ? WHERE id = ?",
                (pw_hash, salt, row["id"]),
            )

    # ===================== HỒ SƠ CÁ NHÂN =====================

    def save_profile(self, user_id, weight_kg, height_cm, age, gender, goal, activity) -> None:
        """Lưu hồ sơ. Nếu người này đã có hồ sơ thì cập nhật (ON CONFLICT ... DO UPDATE)."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_profiles (user_id, weight_kg, height_cm, age, gender, goal, activity, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id) DO UPDATE SET
                    weight_kg = excluded.weight_kg,
                    height_cm = excluded.height_cm,
                    age = excluded.age,
                    gender = excluded.gender,
                    goal = excluded.goal,
                    activity = excluded.activity,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (user_id, weight_kg, height_cm, age, gender, goal, activity),
            )

    def get_profile(self, user_id: int):
        """Lấy hồ sơ của người dùng (dict), chưa có thì trả về None."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT weight_kg, height_cm, age, gender, goal, activity FROM user_profiles WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        if row is None:
            return None
        return dict(row)

    # ===================== KHO MÓN ĂN =====================

    def list_foods(self, meal_type: str = None, keyword: str = "") -> list:
        """Lấy danh sách món, có thể lọc theo bữa và tìm theo từ khoá."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, name, meal_type, calories, is_default, created_by FROM foods ORDER BY name"
            ).fetchall()

        # Lọc bằng Python thay vì SQL, vì hàm LOWER của SQLite không hiểu chữ có dấu
        # (vd: "Đậu" không đổi thành "đậu"), còn .lower() của Python thì hiểu.
        keyword = keyword.strip().lower()
        result = []
        for row in rows:
            if meal_type and meal_type != "Tất cả" and row["meal_type"] != normalize_meal_type(meal_type):
                continue  # khác bữa đang lọc -> bỏ qua
            if keyword and keyword not in row["name"].lower():
                continue  # tên món không chứa từ khoá -> bỏ qua
            result.append(dict(row))

        # Sắp xếp theo thứ tự bữa: sáng -> trưa -> phụ -> tối
        order = {"Bữa sáng": 1, "Bữa trưa": 2, "Bữa phụ": 3, "Bữa tối": 4}
        result.sort(key=lambda food: order.get(food["meal_type"], 5))
        return result

    def add_food(self, name: str, meal_type: str, calories_raw, user_id: int = None) -> int:
        """Thêm món mới vào kho. Trả về id món. Sai thông tin thì báo lỗi ValueError."""
        # Kiểm tra tên món
        name = name.strip()
        if not name:
            raise ValueError("Vui lòng nhập tên món ăn.")
        meal_type = normalize_meal_type(meal_type)

        # Kiểm tra calo phải là số nguyên từ 1 đến 5000
        calories_text = str(calories_raw).strip()
        if not calories_text.isdigit():
            raise ValueError("Lượng calo phải là một số nguyên dương (kcal).")
        calories = int(calories_text)
        if not (1 <= calories <= 5000):
            raise ValueError("Lượng calo phải nằm trong khoảng 1 - 5000 kcal.")

        # Kiểm tra trùng tên trong cùng bữa (không phân biệt hoa/thường, kể cả chữ có dấu)
        for food in self.list_foods(meal_type=meal_type):
            if food["name"].lower() == name.lower():
                raise ValueError(f"Món '{name}' đã có trong {meal_type}.")

        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO foods (name, meal_type, calories, is_default, created_by) VALUES (?, ?, ?, 0, ?)",
                (name, meal_type, calories, user_id),
            )
            return cur.lastrowid

    def delete_food(self, food_id: int, user_id: int) -> bool:
        """Xoá món. Mỗi người CHỈ được xoá món do chính mình thêm vào.

        Trả về True nếu đã xoá, False nếu không được phép xoá (món có sẵn hoặc của người khác).
        """
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM foods WHERE id = ? AND created_by = ?", (food_id, user_id))
            return cur.rowcount > 0  # rowcount = số dòng đã bị xoá

    # ===================== NHẬT KÝ ĂN UỐNG =====================

    def add_daily_log(self, user_id, meal_type, food_name, calories, log_date=None) -> int:
        """Ghi lại một bữa đã ăn. Mặc định ghi cho ngày hôm nay."""
        if int(calories) <= 0:
            raise ValueError("Bữa ăn này chưa có món nào nên không thể ghi nhận.")
        if log_date is None:
            log_date = date.today().isoformat()  # dạng "2026-12-19"

        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO daily_logs (user_id, log_date, meal_type, food_name, calories) VALUES (?, ?, ?, ?, ?)",
                (user_id, log_date, normalize_meal_type(meal_type), food_name.strip(), int(calories)),
            )
            return cur.lastrowid

    def get_daily_logs(self, user_id: int, log_date: str = None) -> list:
        """Lấy các bữa đã ghi trong một ngày (mặc định hôm nay), mới nhất đứng đầu."""
        if log_date is None:
            log_date = date.today().isoformat()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, log_date, meal_type, food_name, calories
                FROM daily_logs
                WHERE user_id = ? AND log_date = ?
                ORDER BY id DESC
                """,
                (user_id, log_date),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_daily_log(self, log_id: int, user_id: int) -> bool:
        """Xoá một dòng nhật ký (chỉ xoá được nhật ký của chính mình)."""
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM daily_logs WHERE id = ? AND user_id = ?", (log_id, user_id))
            return cur.rowcount > 0

    def clear_daily_logs(self, user_id: int, log_date: str = None) -> int:
        """Xoá toàn bộ nhật ký trong một ngày (mặc định hôm nay) bằng 1 câu lệnh. Trả về số dòng đã xoá."""
        if log_date is None:
            log_date = date.today().isoformat()
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM daily_logs WHERE user_id = ? AND log_date = ?", (user_id, log_date))
            return cur.rowcount

    def get_daily_totals(self, user_id: int, days: int = 7) -> list:
        """Tổng calo đã nạp của từng ngày, trong `days` ngày gần nhất (hôm nay đứng đầu).

        Trả về danh sách dạng: [{"date": "2026-12-19", "calories": 1500}, ...]
        """
        result = []
        for i in range(days):
            # timedelta(days=i) = lùi lại i ngày so với hôm nay
            day = (date.today() - timedelta(days=i)).isoformat()
            total = 0
            for log in self.get_daily_logs(user_id, day):
                total += log["calories"]
            result.append({"date": day, "calories": total})
        return result

    # ===================== CÂN NẶNG =====================

    def save_weight(self, user_id: int, weight_raw, log_date: str = None) -> float:
        """Lưu cân nặng của một ngày (mặc định hôm nay). Trả về cân nặng đã lưu.

        Mỗi ngày chỉ có 1 số cân: nếu hôm nay đã cân rồi thì ghi đè số mới.
        Đồng thời cập nhật cân nặng trong hồ sơ để lần tính calo sau dùng số mới.
        """
        # Kiểm tra cân nặng là số hợp lệ (cho phép gõ dấu phẩy)
        try:
            weight = float(str(weight_raw).strip().replace(",", "."))
        except ValueError:
            raise ValueError("Cân nặng phải là một số hợp lệ (kg).")
        if not (20 <= weight <= 300):
            raise ValueError("Cân nặng phải nằm trong khoảng 20 - 300 kg.")
        if log_date is None:
            log_date = date.today().isoformat()

        with self._connect() as conn:
            # Thêm mới, hoặc nếu ngày đó đã có thì cập nhật (nhờ UNIQUE (user_id, log_date))
            conn.execute(
                """
                INSERT INTO weight_logs (user_id, log_date, weight_kg) VALUES (?, ?, ?)
                ON CONFLICT(user_id, log_date) DO UPDATE SET weight_kg = excluded.weight_kg
                """,
                (user_id, log_date, weight),
            )
            # Cập nhật cân nặng trong hồ sơ (nếu người dùng đã có hồ sơ)
            conn.execute("UPDATE user_profiles SET weight_kg = ? WHERE user_id = ?", (weight, user_id))
        return weight

    def get_weight_logs(self, user_id: int) -> list:
        """Lấy toàn bộ lịch sử cân nặng, ngày cũ nhất đứng đầu."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, log_date, weight_kg FROM weight_logs WHERE user_id = ? ORDER BY log_date",
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_weight_log(self, log_id: int, user_id: int) -> bool:
        """Xoá một lần cân (chỉ xoá được của chính mình)."""
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM weight_logs WHERE id = ? AND user_id = ?", (log_id, user_id))
            return cur.rowcount > 0
