"""
=====================================================================
 FILE main.py  —  ĐIỂM BẮT ĐẦU CHẠY CHƯƠNG TRÌNH SNACKVIBE
=====================================================================
Muốn chạy app, gõ lệnh:      python main.py
Muốn bỏ qua màn đăng nhập:   python main.py --skip-login

BẢN ĐỒ CODE (muốn tìm chức năng nào thì mở file đó):
  • main.py              → Khởi động app (file này)
  • app.py               → Cửa sổ ĐĂNG NHẬP / ĐĂNG KÝ + cửa sổ CHÍNH
                           (danh sách món, giỏ hàng, áp mã giảm giá, đặt đơn)
  • pages.py             → 4 trang phụ: Ưu đãi, Theo dõi đơn, Lịch sử, Hồ sơ
  • dialogs.py           → Hộp thoại chọn món (size, độ cay, topping, số lượng)
  • widgets.py           → Các hàm "vẽ" thẻ: thẻ món ăn, thẻ giỏ hàng, thẻ voucher...
  • database.py          → Làm việc với CƠ SỞ DỮ LIỆU (lưu tài khoản, món, đơn hàng)
  • test_sontung.py    → Chương trình tự kiểm tra xem app có chạy đúng không
  • *.ui                 → File giao diện vẽ bằng Qt Designer (không phải code Python)
  • sontung.db         → File dữ liệu SQLite (tự tạo ra khi chạy lần đầu)
=====================================================================
"""

from __future__ import annotations   # Cho phép viết kiểu dữ liệu kiểu mới (vd "dict | None")

# --- Nhập (import) các thư viện cần dùng ---
import argparse          # Đọc các tuỳ chọn gõ kèm lệnh chạy (ví dụ --skip-login)
import sys               # Làm việc với hệ thống: đường dẫn, thoát chương trình
from pathlib import Path  # Xử lý đường dẫn file/thư mục

# --- KHỐI: Đảm bảo Python tìm thấy các file .py cùng thư mục ---
# Dù bạn đứng ở thư mục nào để chạy lệnh, Python vẫn tìm được app.py, database.py...
APP_DIR = Path(__file__).resolve().parent   # Thư mục chứa file main.py này
if str(APP_DIR) not in sys.path:            # Nếu thư mục này CHƯA có trong danh sách tìm kiếm...
    sys.path.insert(0, str(APP_DIR))        # ...thì thêm nó vào đầu danh sách

from PyQt6.QtWidgets import QApplication   # Lớp "ứng dụng" bắt buộc phải có của PyQt6

from app import LoginWindow, SnackVibeMainWindow   # Cửa sổ đăng nhập và cửa sổ chính
from database import SnackVibeDB                    # Lớp quản lý cơ sở dữ liệu


# =====================================================================
#   HÀM CHÍNH main()
# =====================================================================
def main() -> int:
    """Hàm chính: tạo app, mở cửa sổ đầu tiên và chờ người dùng thao tác.
    Trả về một con số (mã thoát): 0 nghĩa là thoát bình thường."""

    # ----- BƯỚC 1: Đọc tuỳ chọn dòng lệnh -----
    parser = argparse.ArgumentParser(description="SnackVibe Desktop Application")   # Tạo bộ đọc tuỳ chọn
    parser.add_argument(              # Khai báo tuỳ chọn --skip-login
        "--skip-login",
        action="store_true",   # Có gõ --skip-login thì giá trị là True, không gõ là False
        help="Open the main 3-column dashboard directly using the default demo user.",
    )
    args = parser.parse_args()        # Đọc những gì người dùng đã gõ → lưu vào args

    # ----- BƯỚC 2: Tạo ứng dụng PyQt6 và kết nối cơ sở dữ liệu -----
    qt_app = QApplication(sys.argv)   # Mọi app PyQt đều phải tạo cái này đầu tiên
    db = SnackVibeDB()                # Mở (hoặc tạo mới) file sontung.db

    # ----- BƯỚC 3: Chọn cửa sổ sẽ hiện ra đầu tiên -----
    if args.skip_login:               # TRƯỜNG HỢP 1: có gõ --skip-login
        # Bỏ qua đăng nhập: lấy luôn người dùng có id = 1 (tài khoản demo)
        demo_user = db.get_user(1)
        window = SnackVibeMainWindow(db, demo_user)   # Mở thẳng cửa sổ chính
    else:                             # TRƯỜNG HỢP 2: chạy bình thường
        window = LoginWindow(db)      # Hiện cửa sổ ĐĂNG NHẬP trước

    # ----- BƯỚC 4: Hiện cửa sổ và chạy "vòng lặp sự kiện" -----
    window.show()                     # Cho cửa sổ hiện lên màn hình
    exit_code = qt_app.exec()         # Đứng chờ người dùng bấm nút, gõ phím... cho tới khi đóng app

    # ----- BƯỚC 5: Đóng app thì đóng luôn cơ sở dữ liệu -----
    db.close()                        # Đóng kết nối database cho an toàn
    return exit_code                  # Trả mã thoát về cho hệ điều hành


# --- KHỐI: Chỉ khi chạy trực tiếp "python main.py" thì mới gọi hàm main() ---
# (Nếu file này được import từ file khác thì khối này KHÔNG chạy)
if __name__ == "__main__":
    sys.exit(main())                  # Chạy main() rồi thoát chương trình với mã thoát của nó
