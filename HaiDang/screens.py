"""Phần GIAO DIỆN của HaiDang: các cửa sổ Đăng kí, Quên mật khẩu, Kho món ăn, Menu chính,
Lịch sử ăn uống và Theo dõi cân nặng.

Giao diện được vẽ sẵn trong các file .ui (bằng Qt Designer).
File này chỉ việc nạp file .ui và gắn chức năng cho các nút bấm.
"""

import csv
from datetime import date
from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QDir, QRectF, QSize, Qt
from PyQt6.QtGui import QBrush, QColor, QIcon, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGraphicsDropShadowEffect,
    QHeaderView,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QVBoxLayout,
)

from nutrition import (
    calculate_bmi,
    calculate_calorie_plan,
    generate_meal_plan,
    normalize_meal_type,
    validate_metrics,
)

# Thư mục chứa file code và thư mục ảnh
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"

# Ảnh minh hoạ cho từng bữa
MEAL_IMAGE_FILES = {
    "Bữa sáng": "food_breakfast.png",
    "Bữa trưa": "food_lunch.png",
    "Bữa phụ": "food_snack.png",
    "Bữa tối": "food_dinner.png",
}

# Mẹo hiển thị trong ô ghi chú khi không có cảnh báo
PROFILE_TIP = (
    "Mẹo: Hệ thống sử dụng công thức Mifflin-St Jeor để tính BMR/TDEE và tự động chia "
    "tỷ lệ Sáng (25%), Trưa (35%), Phụ (10%), Tối (30%) kèm hình minh hoạ."
)


# ===================== CÁC HÀM HỖ TRỢ GIAO DIỆN =====================


def load_ui(window, ui_filename: str) -> None:
    """Nạp giao diện từ file .ui vào cửa sổ."""
    # Cho phép stylesheet trong file .ui dùng ảnh bằng "url(assets:ten_anh)"
    QDir.addSearchPath("assets", str(ASSETS_DIR))
    uic.loadUi(str(BASE_DIR / ui_filename), window)


def center_window(window) -> None:
    """Đặt cửa sổ vào giữa màn hình, nhưng không để thanh tiêu đề bị đẩy ra ngoài mép trên."""
    screen = window.screen()
    if screen is None:
        return
    available = screen.availableGeometry()  # vùng màn hình trừ thanh taskbar
    frame = window.frameGeometry()          # khung cửa sổ (tính cả thanh tiêu đề)
    frame.moveCenter(available.center())

    # Nếu cửa sổ cao hơn màn hình thì mép trên sẽ bị âm -> kéo xuống cho thấy thanh tiêu đề
    x = max(available.left(), frame.left())
    y = max(available.top(), frame.top())
    window.move(x, y)


def apply_card_shadow(widget, blur: int = 26, y_offset: int = 6) -> None:
    """Thêm bóng đổ nhẹ cho khung (card) để trông nổi lên."""
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, y_offset)
    shadow.setColor(QColor(15, 23, 42, 22))
    widget.setGraphicsEffect(shadow)


def rounded_pixmap(image_path: Path, width: int, height: int, radius: int = 14) -> QPixmap:
    """Mở ảnh, thu phóng cho vừa khung rồi bo tròn 4 góc."""
    src = QPixmap(str(image_path))
    if src.isNull():
        return QPixmap()  # không mở được ảnh -> trả về ảnh rỗng

    # Phóng ảnh cho phủ kín khung, rồi cắt phần thừa ở giữa
    scaled = src.scaled(
        width,
        height,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = max(0, (scaled.width() - width) // 2)
    y = max(0, (scaled.height() - height) // 2)
    cropped = scaled.copy(x, y, width, height)

    # Vẽ ảnh lên một nền trong suốt, chỉ trong phạm vi hình chữ nhật bo góc
    result = QPixmap(width, height)
    result.fill(Qt.GlobalColor.transparent)
    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, width, height), radius, radius)
    painter.setClipPath(path)
    painter.drawPixmap(0, 0, cropped)
    painter.end()
    return result


def set_hero_image(label, radius: int = 16) -> None:
    """Hiện ảnh minh hoạ lớn (bát salad) ở màn đăng nhập/đăng kí."""
    pix = rounded_pixmap(ASSETS_DIR / "login_hero.png", label.width(), label.height(), radius=radius)
    if not pix.isNull():
        label.setPixmap(pix)


def meal_icon(meal_type: str, size: int = 48) -> QIcon:
    """Tạo biểu tượng ảnh nhỏ tương ứng với bữa ăn (để hiện trong bảng)."""
    meal_type = normalize_meal_type(meal_type)
    img_name = MEAL_IMAGE_FILES.get(meal_type, "food_lunch.png")
    pix = rounded_pixmap(ASSETS_DIR / img_name, size, size, radius=10)
    if pix.isNull():
        return QIcon()
    return QIcon(pix)


def format_date(iso_date: str) -> str:
    """Đổi ngày dạng "2026-12-19" thành "19/12/2026" cho dễ đọc. Ngày hôm nay thì ghi thêm "(Hôm nay)"."""
    year, month, day = iso_date.split("-")
    text = f"{day}/{month}/{year}"
    if iso_date == date.today().isoformat():
        text += " (Hôm nay)"
    return text


def show_recovery_code(parent, code: str) -> None:
    """Hiện mã khôi phục cho người dùng ghi lại."""
    QMessageBox.information(
        parent,
        "Mã khôi phục của bạn",
        f"Mã khôi phục: {code}\n\n"
        "Hãy ghi lại mã này ở nơi an toàn.\n"
        "Khi quên mật khẩu, bạn cần nhập mã này để đặt lại mật khẩu.",
    )


# ===================== CỬA SỔ QUÊN MẬT KHẨU =====================


class ForgotPasswordDialog(QDialog):
    """Hộp thoại đặt lại mật khẩu: cần tên, Gmail và mã khôi phục."""

    def __init__(self, db, parent=None) -> None:
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Khôi phục mật khẩu")
        self.setFixedWidth(420)

        # --- Tạo các ô nhập ---
        self.input_username = QLineEdit()
        self.input_username.setPlaceholderText("Tên người dùng đã đăng kí")
        self.input_email = QLineEdit()
        self.input_email.setPlaceholderText("Gmail đã đăng kí")
        self.input_code = QLineEdit()
        self.input_code.setPlaceholderText("Mã 6 chữ số nhận khi đăng kí")
        self.input_new_pw = QLineEdit()
        self.input_new_pw.setEchoMode(QLineEdit.EchoMode.Password)  # hiện dấu chấm thay cho chữ
        self.input_new_pw.setPlaceholderText("Mật khẩu mới (tối thiểu 6 ký tự)")
        self.input_confirm_pw = QLineEdit()
        self.input_confirm_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_confirm_pw.setPlaceholderText("Nhập lại mật khẩu mới")

        # --- Xếp các ô nhập thành dạng "nhãn : ô nhập" ---
        form = QFormLayout()
        form.addRow("Tên người dùng:", self.input_username)
        form.addRow("Gmail:", self.input_email)
        form.addRow("Mã khôi phục:", self.input_code)
        form.addRow("Mật khẩu mới:", self.input_new_pw)
        form.addRow("Xác nhận:", self.input_confirm_pw)

        # --- Hai nút Đặt lại / Huỷ ---
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Đặt lại mật khẩu")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Huỷ")
        buttons.accepted.connect(self._handle_submit)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _handle_submit(self) -> None:
        """Khi bấm "Đặt lại mật khẩu"."""
        # Kiểm tra 2 lần nhập mật khẩu có giống nhau không
        if self.input_new_pw.text() != self.input_confirm_pw.text():
            QMessageBox.warning(self, "Lỗi", "Mật khẩu xác nhận không khớp.")
            return

        # Gọi database để đổi mật khẩu, nếu sai thông tin thì hiện lỗi
        try:
            self.db.reset_password(
                self.input_username.text(),
                self.input_email.text(),
                self.input_code.text(),
                self.input_new_pw.text(),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Không thể đặt lại", str(error))
            return

        QMessageBox.information(self, "Thành công", "Đặt lại mật khẩu thành công. Hãy đăng nhập lại.")
        self.accept()


# ===================== CỬA SỔ ĐĂNG KÍ =====================


class RegisterWindow(QMainWindow):
    """Màn hình đăng kí tài khoản (giao diện: dkcalo.ui)."""

    def __init__(self, db, on_back) -> None:
        super().__init__()
        self.db = db
        self.on_back = on_back  # hàm sẽ gọi khi quay lại màn đăng nhập

        # Nạp giao diện và trang trí
        load_ui(self, "dkcalo.ui")
        center_window(self)
        set_hero_image(self.lbl_hero_img, radius=16)
        apply_card_shadow(self.panel_left)
        apply_card_shadow(self.panel_right)

        # Gắn chức năng cho các nút
        self.pushButton.clicked.connect(self.handle_register)
        self.btn_back_login.clicked.connect(lambda: self._go_back(None))
        self.lineEdit_confirm.returnPressed.connect(self.handle_register)  # bấm Enter cũng đăng kí

    def handle_register(self) -> None:
        """Khi bấm nút "Đăng kí"."""
        # Lấy dữ liệu người dùng nhập
        email = self.lineEdit_3.text().strip()
        username = self.lineEdit.text().strip()
        password = self.lineEdit_2.text()
        confirm = self.lineEdit_confirm.text()

        # Kiểm tra mật khẩu nhập lại
        if password != confirm:
            QMessageBox.warning(self, "Lỗi đăng kí", "Mật khẩu xác nhận không khớp.")
            return

        # Tạo tài khoản, sai thông tin thì hiện lỗi
        try:
            user_id = self.db.register_user(username, email, password)
        except ValueError as error:
            QMessageBox.warning(self, "Lỗi đăng kí", str(error))
            return

        # Tạo mã khôi phục và hiện cho người dùng ghi lại
        code = self.db.create_recovery_code(user_id)
        QMessageBox.information(self, "Đăng kí thành công", f"Tài khoản '{username}' đã được tạo!")
        show_recovery_code(self, code)
        self._go_back(username)

    def _go_back(self, prefill_username) -> None:
        """Đóng cửa sổ đăng kí và quay về màn đăng nhập."""
        self.close()
        self.on_back(prefill_username)


# ===================== CỬA SỔ KHO MÓN ĂN =====================


class FoodBankWindow(QMainWindow):
    """Màn hình xem / thêm / xoá món ăn (giao diện: dsmonan.ui)."""

    def __init__(self, db, user: dict, on_back) -> None:
        super().__init__()
        self.db = db
        self.user = user
        self.on_back = on_back  # hàm sẽ gọi khi quay lại menu chính

        # Nạp giao diện và trang trí
        load_ui(self, "dsmonan.ui")
        center_window(self)
        apply_card_shadow(self.card_list)
        apply_card_shadow(self.card_add)
        self._configure_table()

        # Gắn chức năng: đổi bộ lọc hoặc gõ tìm kiếm thì tải lại bảng
        self.combo_filter_meal.currentTextChanged.connect(self.refresh_foods)
        self.line_search.textChanged.connect(self.refresh_foods)
        self.comboBox.currentTextChanged.connect(self._update_meal_preview)
        # Gắn chức năng cho các nút
        self.pushButton.clicked.connect(self.handle_add_food)       # Thêm vào kho
        self.pushButton_3.clicked.connect(self.handle_delete_food)  # Xoá món đang chọn
        self.pushButton_2.clicked.connect(self._go_back)            # Quay lại thực đơn
        self.lineEdit_2.returnPressed.connect(self.handle_add_food)

        # Hiện dữ liệu lần đầu
        self._update_meal_preview(self.comboBox.currentText())
        self.refresh_foods()

    def _configure_table(self) -> None:
        """Chỉnh độ rộng cột, ẩn số thứ tự dòng, đặt cỡ ảnh trong bảng."""
        header = self.table_foods.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)           # cột tên giãn hết chỗ trống
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)  # cột bữa vừa nội dung
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)  # cột calo vừa nội dung
        self.table_foods.verticalHeader().setVisible(False)
        self.table_foods.setIconSize(QSize(42, 42))
        self.table_foods.setAlternatingRowColors(True)

    def _update_meal_preview(self, meal_type: str) -> None:
        """Đổi ảnh minh hoạ khi chọn bữa khác trong ô "Chọn bữa ăn"."""
        meal_type = normalize_meal_type(meal_type)
        img_name = MEAL_IMAGE_FILES.get(meal_type, "food_lunch.png")
        label = self.lbl_meal_preview
        pix = rounded_pixmap(ASSETS_DIR / img_name, label.width(), label.height(), radius=12)
        if not pix.isNull():
            label.setPixmap(pix)
        self.lbl_preview_title.setText(f"Minh hoạ: {meal_type}")

    def refresh_foods(self) -> None:
        """Tải lại bảng món ăn theo bộ lọc và từ khoá đang nhập."""
        foods = self.db.list_foods(meal_type=self.combo_filter_meal.currentText(), keyword=self.line_search.text())

        self.table_foods.setRowCount(len(foods))
        for row, food in enumerate(foods):  # enumerate cho ta cả số thứ tự dòng (row) và món (food)
            self.table_foods.setRowHeight(row, 56)

            # Cột 0: tên món + ảnh nhỏ. Lưu kèm id món (ẩn) để biết cần xoá món nào
            name_item = QTableWidgetItem(food["name"])
            name_item.setData(Qt.ItemDataRole.UserRole, food["id"])
            name_item.setIcon(meal_icon(food["meal_type"], size=42))

            # Cột 1: bữa ăn, cột 2: calo (căn giữa)
            meal_item = QTableWidgetItem(food["meal_type"])
            meal_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            cal_item = QTableWidgetItem(f"{food['calories']} kcal")
            cal_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_foods.setItem(row, 0, name_item)
            self.table_foods.setItem(row, 1, meal_item)
            self.table_foods.setItem(row, 2, cal_item)

        self.lbl_food_count.setText(f"Tổng số món đang hiển thị: {len(foods)}")

    def handle_add_food(self) -> None:
        """Khi bấm "+ Thêm vào kho món"."""
        meal_type = self.comboBox.currentText()
        name = self.lineEdit.text().strip()

        # Lưu món mới, sai thông tin thì hiện lỗi
        try:
            self.db.add_food(name, meal_type, self.lineEdit_2.text(), user_id=self.user["id"])
        except ValueError as error:
            QMessageBox.warning(self, "Không thể thêm món", str(error))
            return

        # Xoá chữ trong ô nhập và tải lại bảng
        self.lineEdit.clear()
        self.lineEdit_2.clear()
        self.refresh_foods()
        QMessageBox.information(self, "Đã thêm", f"Đã thêm '{name}' vào {meal_type}.")

    def handle_delete_food(self) -> None:
        """Khi bấm "- Xoá món đang chọn"."""
        # Kiểm tra đã chọn món chưa
        selected = self.table_foods.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Chưa chọn món", "Vui lòng chọn một món trong bảng để xoá.")
            return

        # Lấy id và tên món ở dòng đang chọn
        name_item = self.table_foods.item(selected[0].row(), 0)
        food_id = name_item.data(Qt.ItemDataRole.UserRole)
        food_name = name_item.text()

        # Hỏi lại cho chắc trước khi xoá
        reply = QMessageBox.question(
            self,
            "Xác nhận xoá",
            f"Bạn có chắc chắn muốn xoá món '{food_name}' khỏi kho?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        # Chỉ xoá được món do chính mình thêm
        if not self.db.delete_food(food_id, self.user["id"]):
            QMessageBox.warning(
                self,
                "Không thể xoá",
                "Bạn chỉ có thể xoá món do chính mình thêm vào.\nCác món có sẵn của app không xoá được.",
            )
            return
        self.refresh_foods()

    def _go_back(self) -> None:
        """Đóng kho món và quay về menu chính."""
        self.close()
        self.on_back()


# ===================== CỬA SỔ MENU CHÍNH =====================


class MenuWindow(QMainWindow):
    """Màn hình chính: tính calo, tạo thực đơn, ghi nhật ký (giao diện: menuclo.ui)."""

    def __init__(self, db, user: dict, on_logout) -> None:
        super().__init__()
        self.db = db
        self.user = user
        self.on_logout = on_logout  # hàm sẽ gọi khi đăng xuất
        self.current_plan = None    # kế hoạch calo đang hiển thị
        self.current_menu = None    # thực đơn đang hiển thị
        self.child_window = None    # cửa sổ con đang mở (kho món, lịch sử, cân nặng)

        # Nạp giao diện và trang trí
        load_ui(self, "menuclo.ui")
        center_window(self)
        self.lbl_welcome.setText(f"Xin chào, {user['username']} 👋")
        apply_card_shadow(self.top_bar, blur=18, y_offset=3)
        apply_card_shadow(self.card_profile)
        apply_card_shadow(self.card_plan)
        self._configure_table()
        # Nhớ kiểu trang trí gốc của ô ghi chú (để trả lại sau khi hiện cảnh báo)
        self.note_style = self.lbl_profile_note.styleSheet()

        # Gắn chức năng cho các nút
        self.pushButton.clicked.connect(self.handle_calculate_and_generate)  # Tính calo và tạo thực đơn
        self.pushButton_2.clicked.connect(self.handle_shuffle_menu)          # Đổi thực đơn khác
        self.btn_log_meal.clicked.connect(self.handle_log_selected_meal)
        self.btn_reset_logs.clicked.connect(self.handle_reset_logs)
        self.btn_open_foods.clicked.connect(self.open_food_bank)
        self.btn_history.clicked.connect(self.open_history)
        self.btn_weight.clicked.connect(self.open_weight)
        self.btn_export_csv.clicked.connect(self.handle_export_csv)
        self.btn_logout.clicked.connect(self._handle_logout)

        # Nếu đã lưu hồ sơ từ lần trước thì điền sẵn và tính luôn
        self._load_saved_profile()
        self._refresh_daily_progress()

    def _configure_table(self) -> None:
        """Chỉnh độ rộng cột, ẩn số thứ tự dòng, đặt cỡ ảnh trong bảng thực đơn."""
        header = self.table_menu.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table_menu.verticalHeader().setVisible(False)
        self.table_menu.setIconSize(QSize(46, 46))
        self.table_menu.setAlternatingRowColors(True)

    def _load_saved_profile(self) -> None:
        """Điền lại thông tin cá nhân đã lưu (nếu có)."""
        profile = self.db.get_profile(self.user["id"])
        if profile is None:
            return
        # :g giúp bỏ số 0 thừa, vd 60.0 -> "60"
        self.lineEdit.setText(f"{profile['weight_kg']:g}")
        self.lineEdit_2.setText(f"{profile['height_cm']:g}")
        self.lineEdit_3.setText(str(profile["age"]))
        self.comboBox.setCurrentText(profile["gender"])
        self.comboBox_2.setCurrentText(profile["goal"])
        self.comboBox_3.setCurrentText(profile["activity"])
        self._compute_and_render(save_profile=False)

    def _compute_and_render(self, save_profile: bool, avoid_previous: bool = False) -> bool:
        """Tính calo, tạo thực đơn rồi hiện lên màn hình. Trả về True nếu thành công."""
        # Bước 1: đọc và kiểm tra thông tin, rồi tính kế hoạch calo
        gender = self.comboBox.currentText()
        goal = self.comboBox_2.currentText()
        activity = self.comboBox_3.currentText()
        try:
            weight, height, age = validate_metrics(self.lineEdit.text(), self.lineEdit_2.text(), self.lineEdit_3.text())
            plan = calculate_calorie_plan(weight, height, age, gender, activity, goal)
        except ValueError as error:
            QMessageBox.warning(self, "Thông tin chưa hợp lệ", str(error))
            return False

        # Bước 2: lưu hồ sơ để lần sau mở app không phải nhập lại
        if save_profile:
            self.db.save_profile(self.user["id"], weight, height, age, gender, goal, activity)

        # Bước 3: tạo thực đơn (nếu bấm "Đổi thực đơn" thì tránh ra lại thực đơn cũ)
        previous = None
        if avoid_previous and self.current_menu is not None:
            previous = self.current_menu.signature
        menu = generate_meal_plan(self.db.list_foods(), plan.target_calories, previous_signature=previous)

        # Bước 4: lưu lại và hiển thị
        self.current_plan = plan
        self.current_menu = menu
        self._render_plan(plan, menu, goal)
        self._refresh_daily_progress()
        return True

    def _render_plan(self, plan, menu, goal: str) -> None:
        """Hiện kết quả tính toán và bảng thực đơn lên màn hình."""
        # --- Các ô chỉ số ---
        self.lbl_goal_badge.setText(f"Mục tiêu: {goal}")
        self.lbl_bmi.setText(f"{plan.bmi} ({plan.bmi_category})")
        self.lbl_bmr.setText(f"{plan.bmr:,} kcal")  # :, thêm dấu phẩy ngăn cách hàng nghìn
        self.lbl_tdee.setText(f"{plan.tdee:,} kcal")
        self.lbl_target.setText(f"{plan.target_calories:,} kcal")
        self.lbl_macros.setText(
            f"Gợi ý Macro:   Protein {plan.protein_g}g   •   Carb {plan.carbs_g}g   •   Fat {plan.fat_g}g"
        )

        # --- Ô ghi chú: có cảnh báo (vd dưới 18 tuổi) thì hiện cảnh báo màu cam, không thì hiện mẹo ---
        if plan.warning:
            self.lbl_profile_note.setText("⚠ " + plan.warning)
            self.lbl_profile_note.setStyleSheet(
                "background-color: #FFF7ED; color: #9A3412; border: 1px solid #FDBA74;"
                "border-radius: 12px; padding: 10px 14px; font: 9.5pt 'Segoe UI';"
            )
        else:
            self.lbl_profile_note.setText(PROFILE_TIP)
            self.lbl_profile_note.setStyleSheet(self.note_style)  # trả lại kiểu gốc

        # --- Bảng thực đơn: mỗi bữa một dòng ---
        self.table_menu.setRowCount(len(menu.meals))
        for row, meal in enumerate(menu.meals):
            self.table_menu.setRowHeight(row, 54)

            meal_item = QTableWidgetItem(meal.meal_type)
            meal_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            food_item = QTableWidgetItem(meal.display_name)
            food_item.setIcon(meal_icon(meal.meal_type, size=46))
            cal_item = QTableWidgetItem(f"{meal.calories} kcal")
            cal_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_menu.setItem(row, 0, meal_item)
            self.table_menu.setItem(row, 1, food_item)
            self.table_menu.setItem(row, 2, cal_item)

        # --- Dòng tổng calo và chênh lệch so với mục tiêu ---
        diff = menu.total_calories - menu.target_calories
        sign = "+" if diff > 0 else ""
        self.lbl_menu_total.setText(
            f"Tổng thực đơn gợi ý: {menu.total_calories:,} kcal  (chênh lệch mục tiêu: {sign}{diff} kcal)"
        )

    def _refresh_daily_progress(self) -> None:
        """Cập nhật dòng "Đã nạp hôm nay" và thanh tiến độ."""
        logs = self.db.get_daily_logs(self.user["id"])
        consumed = 0
        for log in logs:
            consumed += log["calories"]

        # Chưa tính calo thì chưa biết mục tiêu -> chỉ hiện số đã nạp
        if self.current_plan is None:
            self.lbl_consumed.setText(f"Đã nạp hôm nay: {consumed:,} kcal  (hãy tính calo để xem mục tiêu)")
            self.progress_daily.setValue(0)
            return

        # Tính phần trăm (tối đa 100%) và số calo còn lại / vượt
        target = self.current_plan.target_calories
        percent = min(100, round(consumed / target * 100))
        self.progress_daily.setValue(percent)
        remaining = target - consumed
        if remaining >= 0:
            status = f"Còn lại {remaining:,} kcal"
        else:
            status = f"Vượt {-remaining:,} kcal"
        self.lbl_consumed.setText(f"Đã nạp hôm nay: {consumed:,} / {target:,} kcal  •  {status}")

    def handle_calculate_and_generate(self) -> None:
        """Khi bấm "Tính calo và tạo thực đơn"."""
        self._compute_and_render(save_profile=True)

    def handle_shuffle_menu(self) -> None:
        """Khi bấm "Đổi thực đơn khác"."""
        self._compute_and_render(save_profile=True, avoid_previous=True)

    def handle_log_selected_meal(self) -> None:
        """Khi bấm "+ Ghi nhận bữa đang chọn": thêm bữa đó vào nhật ký hôm nay."""
        # Kiểm tra đã có thực đơn và đã chọn dòng nào chưa
        if self.current_menu is None:
            QMessageBox.information(self, "Chưa có thực đơn", "Hãy tính calo và tạo thực đơn trước.")
            return
        selected = self.table_menu.selectedItems()
        if not selected:
            QMessageBox.information(
                self, "Chọn bữa ăn", "Hãy chọn một dòng bữa ăn trong bảng thực đơn để ghi nhận vào nhật ký hôm nay."
            )
            return
        meal = self.current_menu.meals[selected[0].row()]

        # Bữa trống (kho chưa có món cho bữa này) thì không ghi được
        if meal.calories <= 0:
            QMessageBox.warning(
                self,
                "Bữa chưa có món",
                f"{meal.meal_type} chưa có món nào trong kho.\nHãy vào 'Kho món ăn' để thêm món trước.",
            )
            return

        # Nếu bữa này hôm nay đã ghi rồi thì hỏi lại, tránh bấm nhầm 2 lần
        for log in self.db.get_daily_logs(self.user["id"]):
            if log["meal_type"] == meal.meal_type:
                reply = QMessageBox.question(
                    self,
                    "Đã ghi nhận rồi",
                    f"Hôm nay bạn đã ghi nhận {meal.meal_type} rồi. Vẫn muốn ghi thêm?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
                break

        # Ghi vào nhật ký và cập nhật thanh tiến độ
        self.db.add_daily_log(self.user["id"], meal.meal_type, meal.display_name, meal.calories)
        self._refresh_daily_progress()
        QMessageBox.information(
            self,
            "Đã ghi nhận",
            f"Đã thêm {meal.meal_type}: {meal.display_name} ({meal.calories} kcal) vào nhật ký hôm nay.",
        )

    def handle_reset_logs(self) -> None:
        """Khi bấm "Xoá nhật ký hôm nay"."""
        if not self.db.get_daily_logs(self.user["id"]):
            QMessageBox.information(self, "Thông báo", "Hôm nay chưa có dữ liệu nhật ký nào.")
            return

        # Hỏi lại trước khi xoá
        reply = QMessageBox.question(
            self,
            "Xoá nhật ký",
            "Xoá toàn bộ lượng calo đã ghi nhận trong ngày hôm nay?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.db.clear_daily_logs(self.user["id"])
        self._refresh_daily_progress()

    def handle_export_csv(self) -> None:
        """Khi bấm "Xuất thực đơn CSV": lưu thực đơn ra file mở được bằng Excel."""
        if self.current_menu is None or self.current_plan is None:
            QMessageBox.warning(self, "Chưa có dữ liệu", "Vui lòng tính calo và tạo thực đơn trước khi xuất.")
            return

        # Hỏi người dùng muốn lưu file ở đâu
        default_path = str(BASE_DIR / f"thuc_don_{self.user['username']}.csv")
        file_path, _ = QFileDialog.getSaveFileName(self, "Xuất thực đơn ra CSV", default_path, "CSV Files (*.csv)")
        if not file_path:
            return  # người dùng bấm Huỷ

        # Ghi file. "utf-8-sig" giúp Excel hiển thị đúng tiếng Việt
        with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Bữa ăn", "Món gợi ý", "Calo (kcal)"])
            for meal in self.current_menu.meals:
                writer.writerow([meal.meal_type, meal.display_name, meal.calories])
            writer.writerow([])
            writer.writerow(["Tổng thực đơn", "", self.current_menu.total_calories])
            writer.writerow(["Mục tiêu hàng ngày", "", self.current_plan.target_calories])
            writer.writerow(["BMR", "", self.current_plan.bmr])
            writer.writerow(["TDEE", "", self.current_plan.tdee])

        QMessageBox.information(self, "Xuất thành công", f"Đã lưu thực đơn tại:\n{file_path}")

    # ----- Mở các cửa sổ con: ẩn menu chính, mở cửa sổ mới -----

    def open_food_bank(self) -> None:
        """Khi bấm "Kho món ăn"."""
        self.hide()
        self.child_window = FoodBankWindow(self.db, self.user, on_back=self._return_from_child)
        self.child_window.show()

    def open_history(self) -> None:
        """Khi bấm "Lịch sử ăn uống". Truyền theo calo mục tiêu (nếu đã tính) để đánh giá từng ngày."""
        target = None
        if self.current_plan is not None:
            target = self.current_plan.target_calories
        self.hide()
        self.child_window = HistoryWindow(self.db, self.user, target, on_back=self._return_from_child)
        self.child_window.show()

    def open_weight(self) -> None:
        """Khi bấm "Cân nặng"."""
        self.hide()
        self.child_window = WeightWindow(self.db, self.user, on_back=self._return_from_child)
        self.child_window.show()

    def _return_from_child(self) -> None:
        """Khi quay lại từ một cửa sổ con: hiện lại menu chính và cập nhật số liệu."""
        self.show()
        self.child_window = None
        # Ở trang Lịch sử có thể đã xoá bữa ăn -> cập nhật lại thanh tiến độ
        self._refresh_daily_progress()

        # Ở trang Cân nặng có thể đã lưu cân nặng mới -> điền số mới và tính lại
        profile = self.db.get_profile(self.user["id"])
        if profile is not None:
            new_weight = f"{profile['weight_kg']:g}"
            if new_weight != self.lineEdit.text():
                self.lineEdit.setText(new_weight)
                self._compute_and_render(save_profile=False)

    def _handle_logout(self) -> None:
        """Khi bấm "Đăng xuất"."""
        self.close()
        self.on_logout()


# ===================== CỬA SỔ LỊCH SỬ ĂN UỐNG =====================


class HistoryWindow(QMainWindow):
    """Màn hình xem lại calo đã nạp trong 7 ngày gần nhất (giao diện: lsanuong.ui)."""

    def __init__(self, db, user: dict, target_calories, on_back) -> None:
        super().__init__()
        self.db = db
        self.user = user
        self.target = target_calories              # calo mục tiêu mỗi ngày (None nếu chưa tính)
        self.on_back = on_back                     # hàm sẽ gọi khi quay lại menu chính
        self.selected_date = date.today().isoformat()  # ngày đang xem chi tiết

        # Nạp giao diện và trang trí
        load_ui(self, "lsanuong.ui")
        center_window(self)
        apply_card_shadow(self.card_days)
        apply_card_shadow(self.card_detail)
        self._configure_tables()

        # Gắn chức năng
        self.table_days.itemSelectionChanged.connect(self.show_selected_day)  # chọn ngày -> xem chi tiết
        self.btn_delete_log.clicked.connect(self.handle_delete_log)
        self.btn_back.clicked.connect(self._go_back)

        # Hiện dữ liệu lần đầu
        self.refresh_days()

    def _configure_tables(self) -> None:
        """Chỉnh độ rộng cột và ẩn số thứ tự dòng của 2 bảng."""
        days_header = self.table_days.horizontalHeader()
        days_header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # 3 cột chia đều
        self.table_days.verticalHeader().setVisible(False)

        detail_header = self.table_detail.horizontalHeader()
        detail_header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        detail_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        detail_header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table_detail.verticalHeader().setVisible(False)
        self.table_detail.setIconSize(QSize(40, 40))

    def _rate_day(self, calories: int) -> tuple:
        """Đánh giá một ngày so với mục tiêu. Trả về (chữ hiển thị, màu chữ)."""
        if calories == 0:
            return "Chưa ghi", "#94A3B8"  # xám
        if self.target is None:
            return "—", "#475569"
        # Trong khoảng 90% - 110% mục tiêu là đạt
        if calories < self.target * 0.9:
            return "Ăn thiếu", "#D97706"  # cam
        if calories > self.target * 1.1:
            return "Ăn vượt", "#DC2626"  # đỏ
        return "Đạt mục tiêu", "#16A34A"  # xanh lá

    def refresh_days(self) -> None:
        """Tải lại bảng 7 ngày và ô tổng kết."""
        days = self.db.get_daily_totals(self.user["id"], days=7)

        # --- Bảng 7 ngày ---
        self.table_days.setRowCount(len(days))
        selected_row = 0
        for row, day in enumerate(days):
            self.table_days.setRowHeight(row, 46)

            # Cột 0: ngày. Lưu kèm ngày dạng "2026-12-19" (ẩn) để biết đang chọn ngày nào
            date_item = QTableWidgetItem(format_date(day["date"]))
            date_item.setData(Qt.ItemDataRole.UserRole, day["date"])

            # Cột 1: calo đã nạp, cột 2: đánh giá (có màu)
            cal_item = QTableWidgetItem(f"{day['calories']:,} kcal")
            cal_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            rating, color = self._rate_day(day["calories"])
            rate_item = QTableWidgetItem(rating)
            rate_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            rate_item.setForeground(QBrush(QColor(color)))

            self.table_days.setItem(row, 0, date_item)
            self.table_days.setItem(row, 1, cal_item)
            self.table_days.setItem(row, 2, rate_item)

            if day["date"] == self.selected_date:
                selected_row = row

        # --- Ô tổng kết: trung bình chỉ tính các ngày có ghi nhật ký ---
        days_with_data = [day["calories"] for day in days if day["calories"] > 0]
        if days_with_data:
            average = round(sum(days_with_data) / len(days_with_data))
            self.lbl_avg.setText(f"Trung bình: {average:,} kcal/ngày ({len(days_with_data)} ngày có ghi)")
        else:
            self.lbl_avg.setText("Trung bình: chưa có dữ liệu")
        if self.target is None:
            self.lbl_target_info.setText("Mục tiêu mỗi ngày: hãy tính calo ở menu chính")
        else:
            self.lbl_target_info.setText(f"Mục tiêu mỗi ngày: {self.target:,} kcal")

        # Chọn lại ngày đang xem -> bảng chi tiết tự cập nhật
        self.table_days.selectRow(selected_row)
        self.show_selected_day()

    def show_selected_day(self) -> None:
        """Hiện các bữa đã ăn của ngày đang chọn ở bảng bên phải."""
        selected = self.table_days.selectedItems()
        if not selected:
            return
        date_item = self.table_days.item(selected[0].row(), 0)
        self.selected_date = date_item.data(Qt.ItemDataRole.UserRole)
        logs = self.db.get_daily_logs(self.user["id"], self.selected_date)

        # --- Tiêu đề và tổng calo của ngày ---
        total = 0
        for log in logs:
            total += log["calories"]
        self.lbl_detail_title.setText(f"Chi tiết ngày {format_date(self.selected_date)}")
        self.lbl_detail_total.setText(f"Đã ghi {len(logs)} bữa  •  Tổng: {total:,} kcal")

        # --- Bảng chi tiết: mỗi bữa đã ghi một dòng ---
        self.table_detail.setRowCount(len(logs))
        for row, log in enumerate(logs):
            self.table_detail.setRowHeight(row, 50)

            # Cột 0: bữa ăn (kèm ảnh). Lưu kèm id nhật ký (ẩn) để biết cần xoá dòng nào
            meal_item = QTableWidgetItem(log["meal_type"])
            meal_item.setData(Qt.ItemDataRole.UserRole, log["id"])
            meal_item.setIcon(meal_icon(log["meal_type"], size=40))

            food_item = QTableWidgetItem(log["food_name"])
            cal_item = QTableWidgetItem(f"{log['calories']} kcal")
            cal_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_detail.setItem(row, 0, meal_item)
            self.table_detail.setItem(row, 1, food_item)
            self.table_detail.setItem(row, 2, cal_item)

    def handle_delete_log(self) -> None:
        """Khi bấm "- Xoá bữa đang chọn"."""
        selected = self.table_detail.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Chưa chọn bữa", "Vui lòng chọn một bữa trong bảng bên phải để xoá.")
            return

        # Lấy id nhật ký ở dòng đang chọn
        meal_item = self.table_detail.item(selected[0].row(), 0)
        log_id = meal_item.data(Qt.ItemDataRole.UserRole)

        # Hỏi lại trước khi xoá
        reply = QMessageBox.question(
            self,
            "Xác nhận xoá",
            f"Xoá {meal_item.text()} khỏi nhật ký ngày {format_date(self.selected_date)}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.db.delete_daily_log(log_id, self.user["id"])
        self.refresh_days()

    def _go_back(self) -> None:
        """Đóng trang lịch sử và quay về menu chính."""
        self.close()
        self.on_back()


# ===================== CỬA SỔ THEO DÕI CÂN NẶNG =====================


class WeightWindow(QMainWindow):
    """Màn hình ghi cân nặng mỗi ngày và xem thay đổi (giao diện: cannang.ui)."""

    def __init__(self, db, user: dict, on_back) -> None:
        super().__init__()
        self.db = db
        self.user = user
        self.on_back = on_back  # hàm sẽ gọi khi quay lại menu chính

        # Nạp giao diện và trang trí
        load_ui(self, "cannang.ui")
        center_window(self)
        apply_card_shadow(self.card_input)
        apply_card_shadow(self.card_history)
        self.table_weights.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_weights.verticalHeader().setVisible(False)

        # Gắn chức năng cho các nút
        self.btn_save_weight.clicked.connect(self.handle_save_weight)
        self.lineEdit_weight.returnPressed.connect(self.handle_save_weight)  # bấm Enter cũng lưu
        self.btn_delete_weight.clicked.connect(self.handle_delete_weight)
        self.btn_back.clicked.connect(self._go_back)

        # Hiện dữ liệu lần đầu
        self.refresh()

    def _get_height(self):
        """Lấy chiều cao trong hồ sơ để tính BMI. Chưa có hồ sơ thì trả về None."""
        profile = self.db.get_profile(self.user["id"])
        if profile is None:
            return None
        return profile["height_cm"]

    def refresh(self) -> None:
        """Tải lại bảng lịch sử cân nặng và ô tổng kết."""
        logs = self.db.get_weight_logs(self.user["id"])  # ngày cũ nhất đứng đầu
        height = self._get_height()

        # --- Bảng lịch sử: lần cân mới nhất hiện ở trên cùng ---
        self.table_weights.setRowCount(len(logs))
        row = 0
        for i in range(len(logs) - 1, -1, -1):  # chạy ngược từ cuối danh sách về đầu
            log = logs[i]
            self.table_weights.setRowHeight(row, 46)

            # Cột 0: ngày. Lưu kèm id (ẩn) để biết cần xoá dòng nào
            date_item = QTableWidgetItem(format_date(log["log_date"]))
            date_item.setData(Qt.ItemDataRole.UserRole, log["id"])
            weight_item = QTableWidgetItem(f"{log['weight_kg']:g} kg")

            # Cột 2: thay đổi so với lần cân TRƯỚC đó (lần cân đầu tiên thì không có)
            if i == 0:
                change_text = "—"
            else:
                change = round(log["weight_kg"] - logs[i - 1]["weight_kg"], 1)
                change_text = f"{change:+g} kg"  # :+g luôn hiện dấu + hoặc -
            change_item = QTableWidgetItem(change_text)

            # Cột 3: BMI (cần chiều cao trong hồ sơ)
            if height is None:
                bmi_text = "—"
            else:
                bmi, category = calculate_bmi(log["weight_kg"], height)
                bmi_text = f"{bmi} ({category})"
            bmi_item = QTableWidgetItem(bmi_text)

            # Căn giữa cả 4 cột rồi đưa vào bảng
            items = [date_item, weight_item, change_item, bmi_item]
            for col in range(4):
                items[col].setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table_weights.setItem(row, col, items[col])
            row += 1

        self.lbl_weight_count.setText(f"Số lần cân: {len(logs)}")
        self._update_stats(logs, height)

    def _update_stats(self, logs: list, height) -> None:
        """Cập nhật ô "Tổng kết": lần cân đầu, gần nhất, thay đổi và BMI hiện tại."""
        if not logs:
            self.lbl_first.setText("Đầu tiên: —")
            self.lbl_latest.setText("Gần nhất: —")
            self.lbl_change.setText("Thay đổi: —")
            self.lbl_bmi_now.setText("BMI hiện tại: —")
            return

        first = logs[0]    # lần cân cũ nhất
        latest = logs[-1]  # lần cân mới nhất ([-1] = phần tử cuối danh sách)
        self.lbl_first.setText(f"Đầu tiên: {first['weight_kg']:g} kg, ngày {format_date(first['log_date'])}")
        self.lbl_latest.setText(f"Gần nhất: {latest['weight_kg']:g} kg, ngày {format_date(latest['log_date'])}")

        change = round(latest["weight_kg"] - first["weight_kg"], 1)
        if change > 0:
            self.lbl_change.setText(f"Thay đổi: tăng {change:g} kg")
        elif change < 0:
            self.lbl_change.setText(f"Thay đổi: giảm {-change:g} kg")
        else:
            self.lbl_change.setText("Thay đổi: không đổi")

        if height is None:
            self.lbl_bmi_now.setText("BMI hiện tại: hãy nhập chiều cao ở menu chính")
        else:
            bmi, category = calculate_bmi(latest["weight_kg"], height)
            self.lbl_bmi_now.setText(f"BMI hiện tại: {bmi} ({category})")

    def handle_save_weight(self) -> None:
        """Khi bấm "Lưu cân nặng"."""
        try:
            weight = self.db.save_weight(self.user["id"], self.lineEdit_weight.text())
        except ValueError as error:
            QMessageBox.warning(self, "Không thể lưu", str(error))
            return

        self.lineEdit_weight.clear()
        self.refresh()
        QMessageBox.information(
            self, "Đã lưu", f"Đã lưu cân nặng hôm nay: {weight:g} kg.\nHồ sơ ở menu chính cũng được cập nhật."
        )

    def handle_delete_weight(self) -> None:
        """Khi bấm "- Xoá lần cân"."""
        selected = self.table_weights.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Chưa chọn", "Vui lòng chọn một lần cân trong bảng để xoá.")
            return

        # Lấy id ở dòng đang chọn
        date_item = self.table_weights.item(selected[0].row(), 0)
        log_id = date_item.data(Qt.ItemDataRole.UserRole)

        # Hỏi lại trước khi xoá
        reply = QMessageBox.question(
            self,
            "Xác nhận xoá",
            f"Xoá lần cân ngày {date_item.text()}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.db.delete_weight_log(log_id, self.user["id"])
        self.refresh()

    def _go_back(self) -> None:
        """Đóng trang cân nặng và quay về menu chính."""
        self.close()
        self.on_back()
