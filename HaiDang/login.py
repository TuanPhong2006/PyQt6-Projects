"""File CHẠY CHÍNH của HaiDang: mở màn hình đăng nhập.

Cách chạy:  python login.py
"""

import sys

from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox

from database import Database
from screens import (
    ForgotPasswordDialog,
    MenuWindow,
    RegisterWindow,
    apply_card_shadow,
    center_window,
    load_ui,
    set_hero_image,
    show_recovery_code,
)


class Login(QMainWindow):
    """Màn hình đăng nhập (giao diện: bgclo.ui)."""

    def __init__(self, db=None) -> None:
        super().__init__()
        # Dùng database được truyền vào (khi test), không có thì mở file haidang.db
        if db is None:
            db = Database()
        self.db = db
        self.register_window = None  # cửa sổ đăng kí (khi đang mở)
        self.menu_window = None      # cửa sổ menu chính (khi đã đăng nhập)

        # Nạp giao diện và trang trí
        load_ui(self, "bgclo.ui")
        center_window(self)
        set_hero_image(self.lbl_hero_img, radius=16)
        apply_card_shadow(self.panel_hero)
        apply_card_shadow(self.card_login)

        # Gắn chức năng cho các nút
        self.pushButton.clicked.connect(self.handle_login)               # Đăng nhập
        self.btn_goto_register.clicked.connect(self.open_register)       # Chưa có tài khoản? Đăng kí
        self.btn_forgot.clicked.connect(self.open_forgot_password)       # Quên mật khẩu?
        self.lineEdit.returnPressed.connect(self.handle_login)           # bấm Enter ở ô tên
        self.lineEdit_2.returnPressed.connect(self.handle_login)         # bấm Enter ở ô mật khẩu

    def handle_login(self) -> None:
        """Khi bấm "Đăng nhập"."""
        username = self.lineEdit.text().strip()
        password = self.lineEdit_2.text()

        # Kiểm tra đã nhập đủ chưa
        if not username or not password:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập tên người dùng và mật khẩu.")
            return

        # Kiểm tra tên và mật khẩu
        user = self.db.authenticate_user(username, password)
        if user is None:
            QMessageBox.warning(self, "Đăng nhập thất bại", "Tên người dùng hoặc mật khẩu không đúng.")
            return

        # Tài khoản tạo từ bản cũ chưa có mã khôi phục -> tạo mã và hiện cho người dùng
        if not self.db.has_recovery_code(user["id"]):
            code = self.db.create_recovery_code(user["id"])
            show_recovery_code(self, code)

        # Đăng nhập thành công: ẩn màn đăng nhập, mở menu chính
        self.lineEdit_2.clear()
        self.hide()
        self.menu_window = MenuWindow(self.db, user, on_logout=self._on_logout)
        self.menu_window.show()

    def open_register(self) -> None:
        """Mở màn hình đăng kí."""
        self.hide()
        self.register_window = RegisterWindow(self.db, on_back=self._on_back_from_register)
        self.register_window.show()

    def open_forgot_password(self) -> None:
        """Mở hộp thoại quên mật khẩu."""
        dialog = ForgotPasswordDialog(self.db, parent=self)
        dialog.exec()

    def _on_back_from_register(self, prefill_username) -> None:
        """Quay lại từ màn đăng kí. Nếu vừa đăng kí xong thì điền sẵn tên đăng nhập."""
        if prefill_username:
            self.lineEdit.setText(prefill_username)
            self.lineEdit_2.clear()
            self.lineEdit_2.setFocus()
        self.show()
        self.register_window = None

    def _on_logout(self) -> None:
        """Sau khi đăng xuất: hiện lại màn đăng nhập."""
        self.menu_window = None
        self.show()


def main() -> int:
    """Khởi động ứng dụng."""
    app = QApplication(sys.argv)
    window = Login()
    window.show()
    return app.exec()  # chạy vòng lặp sự kiện, chờ người dùng thao tác cho tới khi đóng app


# Chỉ chạy main() khi chạy trực tiếp file này (không chạy khi file được import)
if __name__ == "__main__":
    sys.exit(main())
