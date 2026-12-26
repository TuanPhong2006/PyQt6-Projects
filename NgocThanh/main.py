"""
=====================================================================
 FILE CHẠY CHÍNH CỦA CHƯƠNG TRÌNH NGOCTHANH
=====================================================================
 Cách chạy:   python main.py

 Chương trình gồm 4 file Python:
   - theme.py        : MÀU SẮC + ICON (emoji) của cả chương trình.
                       Muốn đổi màu / icon thì sửa file này.
   - main.py         : (file này) khởi động app, mở màn hình đăng nhập.
   - database.py     : làm việc với CSDL SQLite (file ngocthanh.db):
                       tạo bảng, dữ liệu mẫu, tài khoản, thêm/sửa/xóa.
   - controllers.py  : điều khiển giao diện (các file .ui), xử lý khi
                       người dùng bấm nút.

 Các file .ui là giao diện vẽ bằng Qt Designer, có thể mở ra sửa
 trực tiếp bằng Qt Designer.
=====================================================================
"""

from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from controllers import LoginWindow, MainWindow, build_global_stylesheet
from database import Database


def main() -> int:
    # ---------- 1. Tạo ứng dụng Qt và áp dụng giao diện chung ----------
    app = QApplication(sys.argv)
    app.setApplicationName("NgocThanh")
    app.setStyle("Fusion")                        # kiểu giao diện phẳng, giống nhau trên mọi máy
    app.setStyleSheet(build_global_stylesheet())  # mũi tên ô chọn, thanh cuộn... (xem controllers.py)

    # ---------- 2. Kết nối CSDL và mở cửa sổ đăng nhập ----------
    db = Database()             # tự tạo file ngocthanh.db nếu chưa có
    login_win = LoginWindow(db)

    # Biến lưu cửa sổ chính (chỉ tạo 1 lần, lần đăng nhập sau dùng lại)
    main_holder: dict[str, MainWindow | None] = {"window": None}

    # ---------- 3. Khi đăng nhập thành công -> ẩn đăng nhập, mở cửa sổ chính ----------
    def on_login_success(user: dict) -> None:
        login_win.hide()
        if main_holder["window"] is None:
            mw = MainWindow(db, user)
            mw.logout_requested.connect(on_logout)   # nối nút "Đăng xuất"
            main_holder["window"] = mw
        else:
            main_holder["window"].apply_user(user)   # đổi sang người dùng mới
        main_holder["window"].show()

    # ---------- 4. Khi bấm "Đăng xuất" -> hiện lại màn hình đăng nhập ----------
    def on_logout() -> None:
        login_win.show()

    login_win.login_succeeded.connect(on_login_success)
    login_win.show()
    return app.exec()   # vòng lặp chạy chương trình, chờ người dùng thao tác


if __name__ == "__main__":
    raise SystemExit(main())
