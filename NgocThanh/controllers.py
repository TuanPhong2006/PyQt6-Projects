"""
=====================================================================
 CONTROLLERS.PY - ĐIỀU KHIỂN GIAO DIỆN (xử lý khi bấm nút, hiện dữ liệu)
=====================================================================
 Mỗi màn hình = 1 file .ui (vẽ bằng Qt Designer) + 1 class ở file này.

 Mục lục (tìm nhanh bằng Ctrl+F theo tên class):
   0. Cài đặt chung + giao diện dùng chung    build_global_stylesheet
   1. Hàm hỗ trợ vẽ bảng, hóa đơn in          _make_item, _format_receipt_text
   2. Thẻ sản phẩm ở trang bán hàng           ClickableProductCard
   3. MÀN HÌNH ĐĂNG NHẬP                      LoginWindow      (sport_login.ui)
   4. Hộp thoại thêm / sửa sản phẩm           ProductFormDialog (product_form_dialog.ui)
   5. Hộp thoại thêm / sửa khách hàng         CustomerFormDialog (vẽ bằng code)
   6. Trang KHO SẢN PHẨM                      ProductsPage     (products_page.ui)
   7. Trang BÁN HÀNG POS                      PosSalesPage     (pos_sales_page.ui)
   8. Trang ĐƠN HÀNG / HÓA ĐƠN                OrdersHistoryPage (orders_history_page.ui)
   9. Trang KHÁCH HÀNG                        CustomersPage    (customers_page.ui)
  10. CỬA SỔ CHÍNH + TỔNG QUAN + ĐĂNG XUẤT    MainWindow       (sport_main_window.ui)

 Muốn đổi TÀI KHOẢN / MẬT KHẨU cố định -> xem database.py, mục 4.
=====================================================================
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from PyQt6 import uic
from PyQt6.QtCore import QDate, QRectF, QSettings, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLayout,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStyle,
    QStyledItemDelegate,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import theme  # màu sắc + icon của chương trình (xem theme.py)
from database import BASE_DIR, LOW_STOCK_THRESHOLD, Database, format_vnd, resolve_asset_path


# =====================================================================
# 0. CÀI ĐẶT CHUNG
# =====================================================================
# Nút danh mục ở trang Bán hàng  ->  tên danh mục thật trong CSDL
POS_CATEGORY_MAP = {
    "Tất cả": "Tất cả danh mục",
    "Giày": "Giày thể thao",
    "Áo đấu": "Quần áo tập",
    "Vợt & Bóng": "Vợt & Bóng",
    "Phụ kiện": "Phụ kiện Gym",
}


def build_global_stylesheet() -> str:
    """Trả về đoạn CSS (QSS) dùng chung cho cả ứng dụng."""
    # Lấy đường dẫn tới 2 icon mũi tên (dùng dấu "/" vì QSS không hiểu dấu "\")
    arrow_down = resolve_asset_path("assets/icons/chevron_down.png").replace("\\", "/")
    arrow_up = resolve_asset_path("assets/icons/chevron_up.png").replace("\\", "/")
    return f"""
    /* Mũi tên cho ô chọn (ComboBox) và ô chọn ngày (DateEdit) */
    QComboBox::down-arrow, QDateEdit::down-arrow {{
        image: url({arrow_down});
        width: 12px; height: 12px;
    }}
    QComboBox::drop-down {{ width: 28px; border: none; }}

    /* Nút tăng / giảm của ô nhập số (SpinBox) */
    QSpinBox::up-button, QSpinBox::down-button {{
        subcontrol-origin: padding;   /* nằm bên trong viền ô, không đè lên viền */
        width: 20px;
        border: none;
        background-color: transparent;
    }}
    QSpinBox::up-button {{ subcontrol-position: top right; }}
    QSpinBox::down-button {{ subcontrol-position: bottom right; }}
    QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background-color: #EFF6FF; border-radius: 4px; }}
    QSpinBox::up-arrow {{ image: url({arrow_up}); width: 10px; height: 10px; }}
    QSpinBox::down-arrow {{ image: url({arrow_down}); width: 10px; height: 10px; }}

    /* Thanh cuộn mảnh, bo tròn */
    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
    QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: #94A3B8; border-radius: 3px; min-height: 32px; }}
    QScrollBar::handle:horizontal {{ background: #94A3B8; border-radius: 3px; min-width: 32px; }}
    QScrollBar::handle:hover {{ background: #FF5A1F; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

    /* Ô gợi ý khi rê chuột */
    QToolTip {{
        background-color: #0B1E3F; color: #FFFFFF;
        border: none; padding: 5px 8px; border-radius: 4px;
    }}
    """


# =====================================================================
# 1. HÀM HỖ TRỢ
# =====================================================================
# Đường dẫn đầy đủ tới file .ui
def _ui_path(filename: str) -> str:
    return str(BASE_DIR / filename)


# Xóa hết các ô/nút cũ trong 1 khung (trước khi vẽ lại)
def _clear_layout(layout: Any) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()
        elif item.layout() is not None:
            _clear_layout(item.layout())


# Tạo 1 ô trong bảng (căn trái / phải / giữa, có thể kèm icon)
def _make_item(
    text: str,
    align_right: bool = False,
    align_center: bool = False,
    user_data: Any = None,
    icon_path: str = "",
) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    if align_right:
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    elif align_center:
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    else:
        item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    if user_data is not None:
        item.setData(Qt.ItemDataRole.UserRole, user_data)
    if icon_path:
        item.setIcon(QIcon(icon_path))
    return item


# Vẽ nhãn bo tròn có màu trong bảng (vd: "Còn hàng", "Đã thanh toán", "VIP")
class PillBadgeDelegate(QStyledItemDelegate):
    """Paints a crisp flat pill badge inside a QTableWidget cell without child widgets."""

    def paint(self, painter: QPainter, option: Any, index: Any) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw row background (alternating or selected)
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, QColor("#FFEDD5"))
        else:
            bg_brush = index.data(Qt.ItemDataRole.BackgroundRole)
            if bg_brush:
                painter.fillRect(option.rect, bg_brush)

        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        colors = index.data(Qt.ItemDataRole.UserRole + 1)
        bg_hex, fg_hex = colors if isinstance(colors, tuple) else ("#F1F5F9", "#334155")

        font = QFont(option.font)
        font.setPointSize(9)
        font.setWeight(QFont.Weight.Bold)
        painter.setFont(font)

        fm = painter.fontMetrics()
        text_w = fm.horizontalAdvance(text)
        pill_w = text_w + 18
        pill_h = 22
        x = option.rect.x() + 8
        y = option.rect.y() + (option.rect.height() - pill_h) / 2
        pill_rect = QRectF(x, y, pill_w, pill_h)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(bg_hex))
        painter.drawRoundedRect(pill_rect, 11, 11)

        painter.setPen(QColor(fg_hex))
        painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, text)
        painter.restore()


# Tạo ô bảng dạng nhãn màu (dùng cùng PillBadgeDelegate)
def _make_badge_item(text: str, bg_hex: str, fg_hex: str) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setData(Qt.ItemDataRole.UserRole + 1, (bg_hex, fg_hex))
    return item


# Tạo nội dung HÓA ĐƠN IN (hiện ra sau khi thanh toán / khi bấm "In lại")
# Muốn đổi tên cửa hàng, lời cảm ơn trên hóa đơn thì sửa ở đây.
def _format_receipt_text(order: dict[str, Any]) -> str:
    lines = [
        "========================================",
        "               NGOCTHANH                ",
        "   Hệ thống bán lẻ dụng cụ thể thao     ",
        "========================================",
        f"Mã hóa đơn : {order['order_code']}",
        f"Ngày giờ   : {order['created_at']}",
        f"Thu ngân   : {order['cashier_name']}",
        f"Khách hàng : {order['customer_name']}",
        f"Thanh toán : {order['payment_method']}",
        f"Trạng thái : {order['status']}",
        "----------------------------------------",
    ]
    for item in order.get("items", []):
        lines.append(f"{item['product_name']} ({item['size_variant']})")
        lines.append(f"  {item['quantity']} x {format_vnd(item['unit_price'])} = {format_vnd(item['line_total'])}")
    lines.extend(
        [
            "----------------------------------------",
            f"Tạm tính   : {format_vnd(order['subtotal'])}",
            f"Giảm giá   : -{format_vnd(order['discount_amount'])} ({order['discount_percent']}%)",
            f"TỔNG CỘNG  : {format_vnd(order['total_amount'])}",
            "========================================",
            "    Cảm ơn quý khách & hẹn gặp lại!     ",
        ]
    )
    return "\n".join(lines)


# =====================================================================
# 2. THẺ SẢN PHẨM Ở TRANG BÁN HÀNG (ảnh, tên, size, tồn kho, giá, nút "+ Thêm")
#    Bấm vào thẻ -> gửi tín hiệu "clicked" để thêm sản phẩm vào giỏ.
# =====================================================================
class ClickableProductCard(QFrame):
    """Clickable product card inside the POS catalog grid."""

    clicked = pyqtSignal(int)

    def __init__(self, product: dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.product_id = int(product["id"])
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFixedHeight(228)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setObjectName("pos_dynamic_card")
        self.setStyleSheet(
            """
            QFrame#pos_dynamic_card {
                background-color: #FFFFFF;
                border: 2px solid #DCE3EE;
                border-radius: 16px;
            }
            QFrame#pos_dynamic_card:hover {
                border: 2px solid #FF5A1F;
                background-color: #FFF7ED;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        img_label = QLabel()
        img_label.setFixedHeight(92)
        img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Nền ô ảnh có màu riêng theo danh mục (giày xanh, áo hồng, vợt/bóng xanh lá, phụ kiện cam)
        category_colors = {
            "Giày thể thao": "#DBEAFE",
            "Quần áo tập": "#FEE2E2",
            "Vợt & Bóng": "#DCFCE7",
            "Phụ kiện Gym": "#FFEDD5",
        }
        img_bg = category_colors.get(product.get("category", ""), "#F1F5F9")
        img_label.setStyleSheet(
            f"background-color: {img_bg}; border: none; border-radius: 12px; color: #0B1E3F; font-size: 11px; font-weight: 700;"
        )
        resolved = resolve_asset_path(product.get("image_path", ""))
        if resolved:
            pix = QPixmap(resolved).scaled(
                136, 84, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            img_label.setPixmap(pix)
        else:
            img_label.setPixmap(theme.hinh("no_photo.png", 84, 84))  # sản phẩm chưa có ảnh
        layout.addWidget(img_label)

        name_label = QLabel(product["name"])
        name_label.setWordWrap(True)
        name_label.setFixedHeight(38)
        name_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        name_label.setStyleSheet("color: #0F172A; font-size: 13px; font-weight: 600; background: transparent;")
        layout.addWidget(name_label)

        meta_row = QHBoxLayout()
        meta_row.setContentsMargins(0, 0, 0, 0)
        size_badge = QLabel(product["size_variant"] or "Standard")
        size_badge.setFixedHeight(22)
        size_badge.setStyleSheet(
            "background-color: #0B1E3F; color: #A3E635; border-radius: 6px; padding: 2px 8px; font-size: 11px; font-weight: 700;"
        )
        stock_qty = int(product["stock"])
        if stock_qty <= 0:
            stock_bg, stock_fg = "#FEE2E2", "#DC2626"
        elif stock_qty <= LOW_STOCK_THRESHOLD:
            stock_bg, stock_fg = "#FEF3C7", "#B45309"
        else:
            stock_bg, stock_fg = "#F1F5F9", "#475569"
        stock_label = QLabel(f"📦 {stock_qty}")
        stock_label.setFixedHeight(22)
        stock_label.setStyleSheet(
            f"background-color: {stock_bg}; color: {stock_fg}; border-radius: 10px; padding: 2px 8px; font-size: 11px; font-weight: 700;"
        )
        meta_row.addWidget(size_badge)
        meta_row.addStretch()
        meta_row.addWidget(stock_label)
        layout.addLayout(meta_row)

        footer_row = QHBoxLayout()
        footer_row.setContentsMargins(0, 2, 0, 0)
        price_label = QLabel(format_vnd(product["sell_price"]))
        price_label.setFixedHeight(24)
        price_label.setStyleSheet("color: #FF5A1F; font-size: 15px; font-weight: 900; font-style: italic; background: transparent;")
        add_pill = QLabel("🛍️ Thêm")
        add_pill.setFixedHeight(24)
        add_pill.setStyleSheet(
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #FF8A00, stop:1 #FF5A1F);"
            " color: #FFFFFF; border-radius: 8px; padding: 2px 10px; font-size: 11px; font-weight: 800;"
        )
        footer_row.addWidget(price_label)
        footer_row.addStretch()
        footer_row.addWidget(add_pill)
        layout.addLayout(footer_row)

    def mousePressEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.product_id)
        super().mousePressEvent(event)


# =====================================================================
# 3. MÀN HÌNH ĐĂNG NHẬP  (giao diện: sport_login.ui)
#    - _load_remembered_credentials : điền sẵn tài khoản khi mở app
#    - _handle_login                : XỬ LÝ KHI BẤM NÚT "ĐĂNG NHẬP"
#    - _handle_forgot_password      : khi bấm "Quên mật khẩu?"
#    Tài khoản / mật khẩu thật được lưu trong CSDL -> xem database.py, mục 4.
# =====================================================================
class LoginWindow(QWidget):
    """Login screen loaded from sport_login.ui."""

    login_succeeded = pyqtSignal(dict)

    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        uic.loadUi(_ui_path("sport_login.ui"), self)
        theme.ap_dung(self)  # tô màu + gắn icon
        self.settings = QSettings("NgocThanh", "DesktopPOS")

        # Hình minh họa cúp + bóng bên trái (ảnh: assets/illustrations/login_hero.png)
        self.brand_visual_placeholder.setPixmap(theme.hinh("login_hero.png", 214, 214))

        chk_icon = resolve_asset_path("assets/icons/check_white.png").replace("\\", "/")
        self.chk_remember.setStyleSheet(
            f"""
            QCheckBox#chk_remember::indicator {{
                width: 16px; height: 16px;
                border: 1.5px solid #CBD5E1; border-radius: 4px; background-color: #FFFFFF;
            }}
            QCheckBox#chk_remember::indicator:hover {{ border-color: #FF5A1F; }}
            QCheckBox#chk_remember::indicator:checked {{
                background-color: #FF5A1F; border-color: #FF5A1F;
                image: url({chk_icon});
            }}
            """
        )

        self._load_remembered_credentials()

        # Nối nút với hàm xử lý: bấm "Đăng nhập" hoặc nhấn Enter ở ô mật khẩu
        self.btn_login.clicked.connect(self._handle_login)
        self.input_password.returnPressed.connect(self._handle_login)
        self.btn_forgot_password.clicked.connect(self._handle_forgot_password)

    # ----- Điền sẵn tài khoản khi mở app -----
    def _load_remembered_credentials(self) -> None:
        # Nếu lần trước có tick "Ghi nhớ tài khoản" thì điền lại tên đăng nhập
        remembered = self.settings.value("remember_user", "", type=str)
        remembered_role = self.settings.value("remember_role", "", type=str)
        if remembered:
            self.input_username.setText(remembered)
            self.chk_remember.setChecked(True)
        else:
            # Lần đầu mở app: điền sẵn tài khoản mẫu cho tiện chạy thử.
            # (Nếu đã đổi mật khẩu ở database.py thì sửa cả 2 dòng này,
            #  hoặc xóa 2 dòng này để ô đăng nhập để trống.)
            self.input_username.setText("admin")
            self.input_password.setText("123456")
        if remembered_role:
            idx = self.combo_role.findText(remembered_role)
            if idx >= 0:
                self.combo_role.setCurrentIndex(idx)

    # ----- XỬ LÝ ĐĂNG NHẬP -----
    def _handle_login(self) -> None:
        # Bước 1: đọc dữ liệu người dùng nhập
        username = self.input_username.text().strip()
        password = self.input_password.text()
        role = self.combo_role.currentText()

        # Bước 2: bỏ trống thì báo lỗi
        if not username or not password:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
            return

        # Bước 3: kiểm tra tên + mật khẩu + vai trò trong CSDL (database.py, mục 5)
        user = self.db.authenticate_user(username, password, role)
        if not user:
            QMessageBox.warning(
                self,
                "Đăng nhập thất bại",
                "Sai tên đăng nhập, mật khẩu hoặc vai trò truy cập không khớp.\n"
                "(Tài khoản mẫu: admin / 123456 hoặc thungan / 123456)",
            )
            return

        # Bước 4: lưu / xóa "Ghi nhớ tài khoản"
        if self.chk_remember.isChecked():
            self.settings.setValue("remember_user", username)
            self.settings.setValue("remember_role", role)
        else:
            self.settings.remove("remember_user")
            self.settings.remove("remember_role")

        # Bước 5: đăng nhập thành công -> báo cho main.py mở cửa sổ chính
        self.input_password.clear()
        self.login_succeeded.emit(user)

    # ----- Bấm "Quên mật khẩu?" -> hiện thông báo -----
    # (Nếu đổi mật khẩu ở database.py thì sửa cả dòng gợi ý bên dưới
    #  và dòng gợi ý trong hàm _handle_login ở trên.)
    def _handle_forgot_password(self) -> None:
        QMessageBox.information(
            self,
            "Khôi phục mật khẩu",
            "Vui lòng liên hệ Quản lý cửa hàng để cấp lại mật khẩu.\n\n"
            "Tài khoản mặc định:\n"
            "• Quản lý cửa hàng: admin / 123456\n"
            "• Thu ngân: thungan / 123456",
        )


# =====================================================================
# 4. HỘP THOẠI THÊM / SỬA SẢN PHẨM  (giao diện: product_form_dialog.ui)
#    product = None  -> thêm mới ;  có product -> sửa sản phẩm đó
# =====================================================================
class ProductFormDialog(QDialog):
    """Add/Edit product modal loaded from product_form_dialog.ui."""

    def __init__(self, db: Database, product: dict[str, Any] | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db = db
        self.product = product
        self.selected_image_path = product.get("image_path", "") if product else ""
        uic.loadUi(_ui_path("product_form_dialog.ui"), self)
        theme.ap_dung(self)  # tô màu + gắn icon

        if product:
            self.setWindowTitle(f"Cập nhật sản phẩm — {product['sku']}")
            self._populate_form(product)
        else:
            self.setWindowTitle("Thêm sản phẩm mới — NgocThanh")
            self._render_image_preview("")  # chưa có ảnh -> hiện hình "Chưa có ảnh"

        self.btn_select_image.clicked.connect(self._select_image)
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save_product.clicked.connect(self._save)

    # Điền thông tin sản phẩm cũ vào các ô (khi sửa)
    def _populate_form(self, product: dict[str, Any]) -> None:
        self.input_sku.setText(product["sku"])
        self.input_product_name.setText(product["name"])
        self.input_size.setText(product["size_variant"])
        self.input_color.setText(product.get("color", ""))
        self.spin_stock.setValue(int(product["stock"]))
        self.spin_cost_price.setValue(int(product["cost_price"]))
        self.spin_sell_price.setValue(int(product["sell_price"]))
        self.text_description.setPlainText(product.get("description", ""))

        brand_idx = self.combo_brand.findText(product["brand"])
        if brand_idx >= 0:
            self.combo_brand.setCurrentIndex(brand_idx)
        cat_idx = self.combo_category.findText(product["category"])
        if cat_idx >= 0:
            self.combo_category.setCurrentIndex(cat_idx)

        self._render_image_preview(self.selected_image_path)

    # Hiện ảnh xem trước
    def _render_image_preview(self, path: str) -> None:
        resolved = resolve_asset_path(path)
        if resolved:
            pix = QPixmap(resolved).scaled(
                182, 182, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            self.lbl_product_image_preview.setPixmap(pix)
        else:
            # Chưa chọn ảnh -> hiện hình "Chưa có ảnh"
            self.lbl_product_image_preview.setPixmap(theme.hinh("no_photo.png", 182, 182))

    # Bấm "Chọn ảnh từ máy..." -> mở hộp chọn file ảnh
    def _select_image(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn ảnh sản phẩm",
            str(BASE_DIR / "assets" / "products"),
            "Hình ảnh (*.png *.jpg *.jpeg *.webp *.bmp)",
        )
        if file_path:
            self.selected_image_path = file_path
            self._render_image_preview(file_path)

    # Bấm "Lưu Sản Phẩm": kiểm tra dữ liệu -> lưu vào CSDL
    def _save(self) -> None:
        sku = self.input_sku.text().strip()
        name = self.input_product_name.text().strip()
        size_val = self.input_size.text().strip() or "Standard"
        sell_price = self.spin_sell_price.value()

        if not sku or not name:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập đầy đủ Mã SKU và Tên sản phẩm.")
            return
        if sell_price <= 0:
            QMessageBox.warning(self, "Giá không hợp lệ", "Giá bán lẻ phải lớn hơn 0.")
            return

        payload = {
            "sku": sku,
            "name": name,
            "category": self.combo_category.currentText(),
            "brand": self.combo_brand.currentText(),
            "size_variant": size_val,
            "color": self.input_color.text().strip(),
            "cost_price": self.spin_cost_price.value(),
            "sell_price": sell_price,
            "stock": self.spin_stock.value(),
            "image_path": self.selected_image_path,
            "description": self.text_description.toPlainText().strip(),
        }

        try:
            product_id = int(self.product["id"]) if self.product else None
            self.db.save_product(payload, product_id=product_id)
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Trùng mã SKU", f"Mã SKU '{sku}' đã tồn tại trong hệ thống.")
            return

        self.accept()


# =====================================================================
# 5. HỘP THOẠI THÊM / SỬA KHÁCH HÀNG  (vẽ trực tiếp bằng code, không có file .ui)
# =====================================================================
class CustomerFormDialog(QDialog):
    """Simple clean dialog to add or edit a customer."""

    def __init__(self, customer: dict[str, Any] | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Cập nhật khách hàng" if customer else "Thêm khách hàng mới")
        self.setFixedWidth(400)
        self.setStyleSheet(
            """
            QDialog { background-color: #FFFFFF; font-family: "Segoe UI", Arial, sans-serif; }
            QLineEdit, QComboBox {
                background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 6px;
                padding: 7px 10px; font-size: 13px; color: #0F172A;
            }
            QDialog { background-color: #EEF2F7; }
            QLineEdit, QComboBox { border: 2px solid #DCE3EE; border-radius: 10px; }
            QLineEdit:focus, QComboBox:focus { border: 2px solid #FF5A1F; }
            QLabel { color: #0B1E3F; font-size: 13px; font-weight: 700; background: transparent; }
            QPushButton {
                background-color: #FFFFFF; color: #0B1E3F; border: 2px solid #0B1E3F;
                border-radius: 12px; padding: 7px 18px; font-size: 13px; font-weight: 800;
            }
            QPushButton:hover { background-color: #EEF2F7; }
            QPushButton#btn_save_customer {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #FF8A00, stop:1 #FF5A1F);
                color: #FFFFFF; border: none;
            }
            QPushButton#btn_save_customer:hover { background-color: #FF5A1F; }
            """
        )

        # Bố cục: 3 dòng nhập (họ tên, SĐT, hạng) + 2 nút Lưu / Hủy
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(10)
        self.input_name = QLineEdit(customer["full_name"] if customer else "")
        self.input_name.setPlaceholderText("Nguyễn Văn B")
        self.input_phone = QLineEdit(customer["phone"] if customer else "")
        self.input_phone.setPlaceholderText("0912345678")
        self.combo_tier = QComboBox()
        self.combo_tier.addItems(["Thành viên", "Bạc", "Vàng", "VIP"])
        if customer:
            idx = self.combo_tier.findText(customer["tier"])
            if idx >= 0:
                self.combo_tier.setCurrentIndex(idx)

        form.addRow("👤  Họ và tên:", self.input_name)
        form.addRow("📱  Số điện thoại:", self.input_phone)
        form.addRow("🏅  Hạng thành viên:", self.combo_tier)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("💾  Lưu")
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("btn_save_customer")  # nút Lưu màu xanh
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("❌  Hủy")
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    # Bấm "Lưu": bắt buộc nhập họ tên và SĐT
    def _validate_and_accept(self) -> None:
        if not self.input_name.text().strip() or not self.input_phone.text().strip():
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập đầy đủ họ tên và số điện thoại.")
            return
        self.accept()


# =====================================================================
# 6. TRANG KHO SẢN PHẨM  (giao diện: products_page.ui)
#    Tìm kiếm, lọc, thêm / sửa / xóa sản phẩm, nhập kho nhanh.
# =====================================================================
class ProductsPage(QWidget):
    """Inventory & product management page loaded from products_page.ui."""

    data_changed = pyqtSignal()

    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        uic.loadUi(_ui_path("products_page.ui"), self)
        theme.ap_dung(self)  # tô màu + gắn icon
        self.table_products.setIconSize(QSize(34, 34))
        self.table_products.setItemDelegateForColumn(7, PillBadgeDelegate(self.table_products))
        hdr = self.table_products.horizontalHeader()
        hdr.setStretchLastSection(False)
        hdr.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table_products.setColumnWidth(0, 100)
        self.table_products.setColumnWidth(2, 118)
        self.table_products.setColumnWidth(3, 104)  # Thương hiệu (trước đây bị cắt chữ)
        self.table_products.setColumnWidth(4, 128)  # Size / Phân loại (trước đây bị cắt chữ)
        self.table_products.setColumnWidth(5, 104)
        self.table_products.setColumnWidth(6, 76)
        self.table_products.setColumnWidth(7, 110)

        # Nối nút / ô lọc với hàm xử lý
        self.input_search_sku.textChanged.connect(self.refresh)
        self.combo_category.currentTextChanged.connect(self.refresh)
        self.combo_brand.currentTextChanged.connect(self.refresh)
        self.btn_add_product.clicked.connect(self._add_product)
        self.btn_edit_product.clicked.connect(self._edit_product)
        self.btn_delete_product.clicked.connect(self._delete_product)
        self.btn_import_stock.clicked.connect(self._import_stock)
        self.table_products.cellDoubleClicked.connect(lambda *_: self._edit_product())

        self.refresh()

    # Lấy id sản phẩm đang được chọn trong bảng
    def _selected_product_id(self) -> int | None:
        row = self.table_products.currentRow()
        if row < 0:
            return None
        item = self.table_products.item(row, 0)
        return int(item.data(Qt.ItemDataRole.UserRole)) if item else None

    # Vẽ lại bảng sản phẩm theo bộ lọc hiện tại
    def refresh(self) -> None:
        rows = self.db.list_products(
            search=self.input_search_sku.text(),
            category=self.combo_category.currentText(),
            brand=self.combo_brand.currentText(),
        )
        self.table_products.setRowCount(len(rows))
        for r_idx, p in enumerate(rows):
            stock = int(p["stock"])
            # Chọn chữ + màu nhãn trạng thái theo số tồn kho
            if stock <= 0:
                status_text, bg, fg = "Hết hàng", "#FEE2E2", "#DC2626"
            elif stock <= LOW_STOCK_THRESHOLD:
                status_text, bg, fg = "Sắp hết", "#FEF3C7", "#B45309"
            else:
                status_text, bg, fg = "Còn hàng", "#DCFCE7", "#15803D"

            thumb = resolve_asset_path(p.get("image_path", ""))
            self.table_products.setItem(r_idx, 0, _make_item(p["sku"], user_data=p["id"]))
            self.table_products.setItem(r_idx, 1, _make_item(p["name"], icon_path=thumb))
            self.table_products.setItem(r_idx, 2, _make_item(p["category"]))
            self.table_products.setItem(r_idx, 3, _make_item(p["brand"]))
            self.table_products.setItem(r_idx, 4, _make_item(p["size_variant"]))
            self.table_products.setItem(r_idx, 5, _make_item(format_vnd(p["sell_price"]), align_right=True))
            self.table_products.setItem(r_idx, 6, _make_item(str(stock), align_right=True))
            self.table_products.setItem(r_idx, 7, _make_badge_item(status_text, bg, fg))

        self.lbl_product_count.setText(f"Hiển thị {len(rows)} sản phẩm")

    # Nút "+ Thêm Sản Phẩm"
    def _add_product(self) -> None:
        dlg = ProductFormDialog(self.db, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            self.data_changed.emit()

    # Nút "Sửa thông tin" (hoặc nhấp đúp vào 1 dòng)
    def _edit_product(self) -> None:
        product_id = self._selected_product_id()
        if product_id is None:
            QMessageBox.information(self, "Chưa chọn sản phẩm", "Vui lòng chọn một sản phẩm trong bảng để sửa.")
            return
        product = self.db.get_product(product_id)
        if not product:
            return
        dlg = ProductFormDialog(self.db, product=product, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            self.data_changed.emit()

    # Nút "Nhập kho": hỏi số lượng rồi cộng vào tồn kho
    def _import_stock(self) -> None:
        product_id = self._selected_product_id()
        if product_id is None:
            QMessageBox.information(self, "Chưa chọn sản phẩm", "Vui lòng chọn sản phẩm cần nhập thêm tồn kho.")
            return
        product = self.db.get_product(product_id)
        if not product:
            return
        qty, ok = QInputDialog.getInt(
            self,
            "Nhập kho nhanh",
            f"Nhập số lượng bổ sung cho '{product['name']}' (Tồn hiện tại: {product['stock']}):",
            10,
            1,
            10000,
        )
        if ok:
            self.db.adjust_product_stock(product_id, qty)
            self.refresh()
            self.data_changed.emit()

    # Nút "Xóa sản phẩm" (có hỏi xác nhận)
    def _delete_product(self) -> None:
        product_id = self._selected_product_id()
        if product_id is None:
            QMessageBox.information(self, "Chưa chọn sản phẩm", "Vui lòng chọn một sản phẩm để xóa.")
            return
        product = self.db.get_product(product_id)
        if not product:
            return
        reply = QMessageBox.question(
            self,
            "Xác nhận xóa",
            f"Bạn có chắc chắn muốn xóa sản phẩm '{product['name']}' ({product['sku']})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_product(product_id)
            self.refresh()
            self.data_changed.emit()


# =====================================================================
# 7. TRANG BÁN HÀNG POS  (giao diện: pos_sales_page.ui)
#    Bên trái: danh sách sản phẩm. Bên phải: giỏ hàng + thanh toán.
#    self.cart = { id_sản_phẩm: {"product": ..., "quantity": số lượng} }
# =====================================================================
class PosSalesPage(QWidget):
    """POS sales screen loaded from pos_sales_page.ui."""

    data_changed = pyqtSignal()

    def __init__(self, db: Database, current_user: dict[str, Any]) -> None:
        super().__init__()
        self.db = db
        self.current_user = current_user
        self.cart: dict[int, dict[str, Any]] = {}
        self.active_category = "Tất cả"

        uic.loadUi(_ui_path("pos_sales_page.ui"), self)
        theme.ap_dung(self)  # tô màu + gắn icon

        # Các nút lọc danh mục (Tất cả, Giày, Áo đấu, ...)
        self._cat_buttons = [
            self.btn_cat_all,
            self.btn_cat_shoes,
            self.btn_cat_apparel,
            self.btn_cat_racket_ball,
            self.btn_cat_accessories,
        ]
        # Mỗi nút ứng với 1 danh mục (tên giống trong POS_CATEGORY_MAP ở đầu file)
        cat_names = ["Tất cả", "Giày", "Áo đấu", "Vợt & Bóng", "Phụ kiện"]
        for btn, name in zip(self._cat_buttons, cat_names):
            btn.clicked.connect(lambda checked, c=name: self._select_category(c))

        # Gõ tìm -> lọc sản phẩm; nhấn Enter -> thêm nhanh theo mã SKU
        self.input_pos_search.textChanged.connect(self._render_catalog)
        self.input_pos_search.returnPressed.connect(self._quick_scan_add)
        self.spin_discount.valueChanged.connect(self._update_totals)
        self.btn_clear_invoice.clicked.connect(self._clear_invoice)
        self.btn_complete_sale.clicked.connect(self._complete_sale)

        self.table_pos_cart.setRowCount(0)
        cart_hdr = self.table_pos_cart.horizontalHeader()
        cart_hdr.setStretchLastSection(False)
        cart_hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        cart_hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        cart_hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        cart_hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table_pos_cart.setColumnWidth(1, 56)
        self.table_pos_cart.setColumnWidth(2, 92)
        self.table_pos_cart.setColumnWidth(3, 44)

        # Hình "giỏ hàng trống": đặt nằm giữa bảng giỏ hàng, chỉ hiện khi giỏ chưa có gì
        self.empty_cart_label = QLabel()
        self.empty_cart_label.setPixmap(theme.hinh("empty_cart.png", 180, 140))
        self.empty_cart_text = QLabel("Giỏ hàng đang trống\nBấm vào sản phẩm để thêm nhé! 👈")
        self.empty_cart_text.setStyleSheet("color: #0B1E3F; font-size: 13px; font-weight: 700;")
        empty_layout = QVBoxLayout(self.table_pos_cart.viewport())
        empty_layout.addStretch()
        for lbl in (self.empty_cart_label, self.empty_cart_text):
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)  # không chặn chuột
            empty_layout.addWidget(lbl)
        empty_layout.addStretch()

        self.pos_catalog_container_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self._render_catalog()
        self._render_cart()

    def set_current_user(self, user: dict[str, Any]) -> None:
        self.current_user = user

    def refresh(self) -> None:
        self._render_catalog()
        self._render_cart()

    def _select_category(self, label: str) -> None:
        self.active_category = label.replace("&&", "&")
        self._render_catalog()

    # Vẽ lưới thẻ sản phẩm (3 cột)
    def _render_catalog(self) -> None:
        _clear_layout(self.grid_pos_products)
        category_filter = POS_CATEGORY_MAP.get(self.active_category, "Tất cả danh mục")
        products = self.db.list_products(
            search=self.input_pos_search.text(),
            category=category_filter,
        )
        for idx, product in enumerate(products):
            card = ClickableProductCard(product)
            card.clicked.connect(self._add_to_cart)
            self.grid_pos_products.addWidget(card, idx // 3, idx % 3)

    # Nhấn Enter ở ô tìm: nếu gõ đúng mã SKU thì thêm luôn vào giỏ
    def _quick_scan_add(self) -> None:
        query = self.input_pos_search.text().strip().lower()
        if not query:
            return
        products = self.db.list_products(search=query)
        exact = [p for p in products if p["sku"].lower() == query]
        target = exact[0] if exact else (products[0] if len(products) == 1 else None)
        if target:
            self._add_to_cart(int(target["id"]))
            self.input_pos_search.clear()

    # Thêm 1 sản phẩm vào giỏ (không cho vượt quá số tồn kho)
    def _add_to_cart(self, product_id: int) -> None:
        product = self.db.get_product(product_id)
        if not product:
            return
        if int(product["stock"]) <= 0:
            QMessageBox.warning(self, "😢 Hết hàng", f"Sản phẩm '{product['name']}' hiện đã hết hàng trong kho.")
            return

        current_qty = self.cart[product_id]["quantity"] if product_id in self.cart else 0
        if current_qty + 1 > int(product["stock"]):
            QMessageBox.warning(
                self,
                "Vượt quá tồn kho",
                f"Chỉ còn {product['stock']} sản phẩm '{product['name']}' trong kho.",
            )
            return

        if product_id in self.cart:
            self.cart[product_id]["quantity"] += 1
        else:
            self.cart[product_id] = {"product": product, "quantity": 1}

        self._render_cart()

    # Vẽ lại bảng giỏ hàng: tên, ô số lượng, thành tiền, nút xóa
    def _render_cart(self) -> None:
        entries = list(self.cart.values())
        self.table_pos_cart.setRowCount(len(entries))
        for row_idx, entry in enumerate(entries):
            p = entry["product"]
            qty = entry["quantity"]
            pid = int(p["id"])

            name_item = _make_item(f"{p['name']} ({p['size_variant']})")
            name_item.setToolTip(name_item.text())  # rê chuột để xem đủ tên sản phẩm
            self.table_pos_cart.setItem(row_idx, 0, name_item)

            qty_spin = QSpinBox()
            qty_spin.setRange(1, max(1, int(p["stock"])))
            qty_spin.setValue(qty)
            qty_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
            # Ô số lượng nền trắng cho đồng bộ (trước đây bị nền đen)
            qty_spin.setStyleSheet(
                "QSpinBox { background-color: #FFFFFF; color: #0F172A; border: 1px solid #CBD5E1;"
                " border-radius: 6px; padding: 2px 4px; font-weight: 600; }"
                "QSpinBox::up-button, QSpinBox::down-button { width: 16px; }"
            )
            qty_spin.valueChanged.connect(lambda val, prod_id=pid: self._update_item_qty(prod_id, val))
            self.table_pos_cart.setCellWidget(row_idx, 1, qty_spin)

            line_total = int(p["sell_price"]) * qty
            self.table_pos_cart.setItem(row_idx, 2, _make_item(format_vnd(line_total), align_right=True))

            btn_remove = QPushButton("×")
            btn_remove.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            btn_remove.setStyleSheet(
                "QPushButton { background-color: #FEF2F2; color: #DC2626; border: 1px solid #FECACA; border-radius: 4px; font-weight: 700; }"
                "QPushButton:hover { background-color: #FEE2E2; }"
            )
            btn_remove.clicked.connect(lambda _, prod_id=pid: self._remove_item(prod_id))
            self.table_pos_cart.setCellWidget(row_idx, 3, btn_remove)

        # Giỏ trống thì hiện hình minh họa, có hàng thì ẩn đi
        self.empty_cart_label.setVisible(not entries)
        self.empty_cart_text.setVisible(not entries)
        self._update_totals()

    # Đổi số lượng 1 món trong giỏ
    def _update_item_qty(self, product_id: int, new_qty: int) -> None:
        if product_id in self.cart:
            self.cart[product_id]["quantity"] = int(new_qty)
            self._render_cart()

    # Bấm "×" để bỏ 1 món khỏi giỏ
    def _remove_item(self, product_id: int) -> None:
        self.cart.pop(product_id, None)
        self._render_cart()

    # Tính lại "Tạm tính" và "Tổng thanh toán" (sau giảm giá %)
    def _update_totals(self) -> None:
        subtotal = sum(int(e["product"]["sell_price"]) * int(e["quantity"]) for e in self.cart.values())
        disc_pct = self.spin_discount.value()
        total = subtotal - int(subtotal * disc_pct / 100)
        self.lbl_subtotal_value.setText(format_vnd(subtotal))
        self.lbl_final_total.setText(f"Tổng thanh toán: {format_vnd(total)}")

    # Nút "Làm mới": xóa giỏ hàng, giảm giá, SĐT khách
    def _clear_invoice(self) -> None:
        self.cart.clear()
        self.spin_discount.setValue(0)
        self.input_customer_phone.clear()
        self._render_cart()

    # ----- NÚT "THANH TOÁN & IN HÓA ĐƠN" -----
    # Gửi giỏ hàng sang database.create_order (database.py, mục 9),
    # thành công thì hiện hóa đơn và làm mới giỏ hàng.
    def _complete_sale(self) -> None:
        if not self.cart:
            QMessageBox.information(self, "Giỏ hàng trống", "Vui lòng chọn ít nhất một sản phẩm để thanh toán.")
            return

        cart_payload = [
            {"product_id": pid, "quantity": entry["quantity"]}
            for pid, entry in self.cart.items()
        ]
        try:
            order = self.db.create_order(
                cashier_name=self.current_user["full_name"],
                cart_items=cart_payload,
                discount_percent=self.spin_discount.value(),
                payment_method=self.combo_payment_method.currentText(),
                customer_phone=self.input_customer_phone.text().strip(),
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Không thể thanh toán", str(exc))
            return

        receipt = _format_receipt_text(order)
        QMessageBox.information(
            self,
            f"🎉 Thanh toán thành công — {order['order_code']}",
            receipt,
        )
        self._clear_invoice()
        self._render_catalog()
        self.data_changed.emit()


# =====================================================================
# 8. TRANG ĐƠN HÀNG / LỊCH SỬ HÓA ĐƠN  (giao diện: orders_history_page.ui)
#    Bên trái: danh sách hóa đơn (lọc theo từ khóa, trạng thái, ngày).
#    Bên phải: chi tiết hóa đơn đang chọn + nút In lại / Đổi trả.
# =====================================================================
class OrdersHistoryPage(QWidget):
    """Master-detail orders history page loaded from orders_history_page.ui."""

    data_changed = pyqtSignal()

    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        self.current_order_id: int | None = None
        uic.loadUi(_ui_path("orders_history_page.ui"), self)
        theme.ap_dung(self)  # tô màu + gắn icon

        # Mặc định xem hóa đơn trong 30 ngày gần nhất
        today = QDate.currentDate()
        self.date_order_from.setDate(today.addDays(-30))
        self.date_order_to.setDate(today)

        ord_hdr = self.table_orders.horizontalHeader()
        ord_hdr.setStretchLastSection(False)
        ord_hdr.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        ord_hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table_orders.setItemDelegateForColumn(5, PillBadgeDelegate(self.table_orders))
        self.table_orders.setColumnWidth(0, 98)   # Mã HĐ (trước đây bị cắt "#HD2026...")
        self.table_orders.setColumnWidth(1, 102)  # Ngày giờ
        self.table_orders.setColumnWidth(3, 92)
        self.table_orders.setColumnWidth(4, 124)  # Thanh toán
        self.table_orders.setColumnWidth(5, 112)

        item_hdr = self.table_order_items.horizontalHeader()
        item_hdr.setStretchLastSection(False)
        item_hdr.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        item_hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table_order_items.setColumnWidth(1, 64)
        self.table_order_items.setColumnWidth(2, 38)
        self.table_order_items.setColumnWidth(3, 90)

        self.input_order_search.textChanged.connect(self.refresh)
        self.combo_order_status.currentTextChanged.connect(self.refresh)
        self.date_order_from.dateChanged.connect(self.refresh)
        self.date_order_to.dateChanged.connect(self.refresh)
        self.table_orders.itemSelectionChanged.connect(self._on_order_selected)
        self.btn_reprint_invoice.clicked.connect(self._reprint_invoice)
        self.btn_refund_order.clicked.connect(self._refund_order)

        self.refresh()

    # Vẽ lại danh sách hóa đơn theo bộ lọc
    def refresh(self) -> None:
        orders = self.db.list_orders(
            search=self.input_order_search.text(),
            status=self.combo_order_status.currentText(),
            date_from=self.date_order_from.date().toString("yyyy-MM-dd"),
            date_to=self.date_order_to.date().toString("yyyy-MM-dd"),
        )
        self.table_orders.setRowCount(len(orders))
        for r_idx, o in enumerate(orders):
            # Đổi "2026-12-17 11:30:00" thành "17/12 11:30" cho gọn, dễ đọc
            created = o["created_at"]
            dt_short = f"{created[8:10]}/{created[5:7]} {created[11:16]}"
            self.table_orders.setItem(r_idx, 0, _make_item(o["order_code"], user_data=o["id"]))
            self.table_orders.setItem(r_idx, 1, _make_item(dt_short))
            name_item = _make_item(o["customer_name"])
            name_item.setToolTip(o["customer_name"])  # rê chuột để xem đủ tên nếu tên dài
            self.table_orders.setItem(r_idx, 2, name_item)
            self.table_orders.setItem(r_idx, 3, _make_item(format_vnd(o["total_amount"]), align_right=True))
            self.table_orders.setItem(r_idx, 4, _make_item(o["payment_method"]))

            if o["status"] == "Đã thanh toán":
                bg, fg = "#DCFCE7", "#15803D"
            elif o["status"] == "Đã đổi trả":
                bg, fg = "#FEF3C7", "#B45309"
            else:
                bg, fg = "#FEE2E2", "#DC2626"
            self.table_orders.setItem(r_idx, 5, _make_badge_item(o["status"], bg, fg))

        self.lbl_orders_count_badge.setText(f"{len(orders)} hóa đơn")
        if orders:
            self.table_orders.selectRow(0)
            # Gọi trực tiếp để phần chi tiết luôn khớp với dòng đầu tiên
            # (nếu dòng 0 đã được chọn sẵn thì Qt không báo "đổi lựa chọn",
            #  phần chi tiết sẽ giữ hóa đơn cũ -> bấm Đổi/Trả sẽ bị nhầm)
            self._on_order_selected()
        else:
            self._clear_detail()

    # Xóa trắng phần chi tiết (khi không có hóa đơn nào)
    def _clear_detail(self) -> None:
        self.current_order_id = None
        self.lbl_detail_invoice_id.setText("Chưa chọn hóa đơn")
        self.lbl_detail_status_badge.setText("—")
        self.lbl_detail_cashier.setText("Thu ngân: —")
        self.lbl_detail_customer.setText("Khách hàng: —")
        self.table_order_items.setRowCount(0)
        self.lbl_detail_subtotal_value.setText("0đ")
        self.lbl_detail_discount_value.setText("0đ")
        self.lbl_detail_total_value.setText("0đ")

    # Chọn 1 hóa đơn -> hiện chi tiết bên phải
    def _on_order_selected(self) -> None:
        row = self.table_orders.currentRow()
        if row < 0:
            return
        item = self.table_orders.item(row, 0)
        if not item:
            return
        order_id = int(item.data(Qt.ItemDataRole.UserRole))
        detail = self.db.get_order_detail(order_id)
        if not detail:
            self._clear_detail()
            return

        self.current_order_id = order_id
        self.lbl_detail_invoice_id.setText(f"🔖 Chi tiết {detail['order_code']}")
        self.lbl_detail_status_badge.setText(detail["status"])
        if detail["status"] == "Đã thanh toán":
            self.lbl_detail_status_badge.setStyleSheet(
                "background-color: #DCFCE7; color: #15803D; border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
            )
        elif detail["status"] == "Đã đổi trả":
            self.lbl_detail_status_badge.setStyleSheet(
                "background-color: #FEF3C7; color: #B45309; border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
            )
        else:
            self.lbl_detail_status_badge.setStyleSheet(
                "background-color: #FEE2E2; color: #DC2626; border-radius: 4px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
            )

        self.lbl_detail_cashier.setText(f"Thu ngân: {detail['cashier_name']} • {detail['created_at']}")
        phone_text = f" • {detail['customer_phone']}" if detail["customer_phone"] else ""
        self.lbl_detail_customer.setText(f"Khách hàng: {detail['customer_name']}{phone_text}")

        items = detail["items"]
        self.table_order_items.setRowCount(len(items))
        for r_idx, it in enumerate(items):
            self.table_order_items.setItem(r_idx, 0, _make_item(it["product_name"]))
            self.table_order_items.setItem(r_idx, 1, _make_item(it["size_variant"]))
            self.table_order_items.setItem(r_idx, 2, _make_item(str(it["quantity"]), align_center=True))
            self.table_order_items.setItem(r_idx, 3, _make_item(format_vnd(it["line_total"]), align_right=True))

        self.lbl_detail_subtotal_value.setText(format_vnd(detail["subtotal"]))
        self.lbl_detail_discount_value.setText(f"-{format_vnd(detail['discount_amount'])}")
        self.lbl_detail_total_value.setText(format_vnd(detail["total_amount"]))

    # Nút "In lại hóa đơn"
    def _reprint_invoice(self) -> None:
        if self.current_order_id is None:
            QMessageBox.information(self, "Chưa chọn hóa đơn", "Vui lòng chọn hóa đơn cần in lại.")
            return
        detail = self.db.get_order_detail(self.current_order_id)
        if not detail:
            return
        receipt = _format_receipt_text(detail)
        QMessageBox.information(self, f"Bản in hóa đơn {detail['order_code']}", receipt)

    # Nút "Đổi / Trả hàng": trả hàng về kho, đổi trạng thái thành "Đã đổi trả"
    def _refund_order(self) -> None:
        if self.current_order_id is None:
            QMessageBox.information(self, "Chưa chọn hóa đơn", "Vui lòng chọn hóa đơn cần đổi / trả.")
            return
        detail = self.db.get_order_detail(self.current_order_id)
        if not detail:
            return
        reply = QMessageBox.question(
            self,
            "Xác nhận đổi / trả hàng",
            f"Xác nhận đổi / trả toàn bộ hóa đơn {detail['order_code']} và hoàn trả số lượng về kho?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.db.refund_order(self.current_order_id)
        except ValueError as exc:
            QMessageBox.warning(self, "Không thể thực hiện", str(exc))
            return

        self.refresh()
        self.data_changed.emit()


# =====================================================================
# 9. TRANG KHÁCH HÀNG  (giao diện: customers_page.ui)
#    Tìm kiếm, lọc theo hạng, thêm / sửa / xóa khách hàng.
# =====================================================================
class CustomersPage(QWidget):
    """Customer membership management page loaded from customers_page.ui."""

    data_changed = pyqtSignal()

    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        uic.loadUi(_ui_path("customers_page.ui"), self)
        theme.ap_dung(self)  # tô màu + gắn icon
        self.table_customers.setItemDelegateForColumn(3, PillBadgeDelegate(self.table_customers))
        cust_hdr = self.table_customers.horizontalHeader()
        cust_hdr.setStretchLastSection(False)
        cust_hdr.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        cust_hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table_customers.setColumnWidth(0, 82)
        self.table_customers.setColumnWidth(2, 120)
        self.table_customers.setColumnWidth(3, 125)
        self.table_customers.setColumnWidth(4, 115)
        self.table_customers.setColumnWidth(5, 130)

        self.input_customer_search.textChanged.connect(self.refresh)
        self.combo_customer_tier.currentTextChanged.connect(self.refresh)
        self.btn_add_customer.clicked.connect(self._add_customer)
        self.btn_edit_customer.clicked.connect(self._edit_customer)
        self.btn_delete_customer.clicked.connect(self._delete_customer)
        self.table_customers.cellDoubleClicked.connect(lambda *_: self._edit_customer())

        self.refresh()

    # Lấy khách hàng đang được chọn trong bảng
    def _selected_customer(self) -> dict[str, Any] | None:
        row = self.table_customers.currentRow()
        if row < 0:
            return None
        item = self.table_customers.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    # Vẽ lại bảng khách hàng (mỗi hạng 1 màu nhãn)
    def refresh(self) -> None:
        tier_colors = {
            "VIP": ("#0B1E3F", "#FACC15"),
            "Vàng": ("#FEF3C7", "#B45309"),
            "Bạc": ("#F1F5F9", "#334155"),
            "Thành viên": ("#DBEAFE", "#1D4ED8"),
        }
        rows = self.db.list_customers(
            search=self.input_customer_search.text(),
            tier=self.combo_customer_tier.currentText(),
        )
        self.table_customers.setRowCount(len(rows))
        for r_idx, c in enumerate(rows):
            self.table_customers.setItem(r_idx, 0, _make_item(c["code"], user_data=c))
            self.table_customers.setItem(r_idx, 1, _make_item(c["full_name"]))
            self.table_customers.setItem(r_idx, 2, _make_item(c["phone"]))
            bg, fg = tier_colors.get(c["tier"], ("#F1F5F9", "#334155"))
            self.table_customers.setItem(r_idx, 3, _make_badge_item(c["tier"], bg, fg))
            self.table_customers.setItem(r_idx, 4, _make_item(f"{c['points']} điểm", align_right=True))
            self.table_customers.setItem(r_idx, 5, _make_item(format_vnd(c["total_spent"]), align_right=True))
        self.lbl_customer_count.setText(f"Hiển thị {len(rows)} khách hàng")

    # Nút "+ Thêm Khách Hàng"
    def _add_customer(self) -> None:
        dlg = CustomerFormDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.db.save_customer(
                    dlg.input_name.text(),
                    dlg.input_phone.text(),
                    dlg.combo_tier.currentText(),
                )
            except sqlite3.IntegrityError:
                QMessageBox.warning(self, "Trùng số điện thoại", "Số điện thoại này đã được đăng ký.")
                return
            self.refresh()
            self.data_changed.emit()

    # Nút "Sửa thông tin" (hoặc nhấp đúp vào 1 dòng)
    def _edit_customer(self) -> None:
        cust = self._selected_customer()
        if not cust:
            QMessageBox.information(self, "Chưa chọn khách hàng", "Vui lòng chọn một khách hàng trong bảng.")
            return
        dlg = CustomerFormDialog(customer=cust, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.db.save_customer(
                    dlg.input_name.text(),
                    dlg.input_phone.text(),
                    dlg.combo_tier.currentText(),
                    customer_id=int(cust["id"]),
                )
            except sqlite3.IntegrityError:
                QMessageBox.warning(self, "Trùng số điện thoại", "Số điện thoại này đã thuộc về khách hàng khác.")
                return
            self.refresh()
            self.data_changed.emit()

    # Nút "Xóa khách hàng" (có hỏi xác nhận)
    def _delete_customer(self) -> None:
        cust = self._selected_customer()
        if not cust:
            QMessageBox.information(self, "Chưa chọn khách hàng", "Vui lòng chọn khách hàng cần xóa.")
            return
        reply = QMessageBox.question(
            self,
            "Xác nhận xóa",
            f"Bạn có chắc chắn muốn xóa khách hàng '{cust['full_name']}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_customer(int(cust["id"]))
            self.refresh()
            self.data_changed.emit()


# =====================================================================
# 10. CỬA SỔ CHÍNH  (giao diện: sport_main_window.ui)
#     - Thanh menu bên trái: Tổng quan / Bán hàng / Kho / Đơn hàng / Khách hàng
#     - Trang số 0 là TỔNG QUAN (Dashboard), các trang 1-4 là các class ở trên
#     - Nút "Đăng xuất" ở góc dưới bên trái
# =====================================================================
class MainWindow(QWidget):
    """Main SaaS dashboard container loaded from sport_main_window.ui."""

    logout_requested = pyqtSignal()

    def __init__(self, db: Database, user: dict[str, Any]) -> None:
        super().__init__()
        self.db = db
        self.current_user = user

        self.window = QMainWindow()
        uic.loadUi(_ui_path("sport_main_window.ui"), self.window)
        theme.ap_dung(self.window)  # tô màu + gắn icon
        self._bind_widgets()
        self._add_illustrations()
        self._embed_subpages()
        self._connect_signals()
        self.apply_user(user)
        self.refresh_dashboard()

    # Lấy các nút / nhãn trong file .ui ra để dùng
    def _bind_widgets(self) -> None:
        w = self.window
        self.stackedWidget = w.stackedWidget
        self.btn_nav_dashboard = w.btn_nav_dashboard
        self.btn_nav_sales = w.btn_nav_sales
        self.btn_nav_products = w.btn_nav_products
        self.btn_nav_orders = w.btn_nav_orders
        self.btn_nav_customers = w.btn_nav_customers
        self.btn_logout = w.btn_logout
        self.lbl_user_badge = w.lbl_user_badge
        self.combo_date_filter = w.combo_date_filter
        self.btn_quick_pos = w.btn_quick_pos

        self.lbl_kpi_revenue_value = w.lbl_kpi_revenue_value
        self.lbl_kpi_orders_value = w.lbl_kpi_orders_value
        self.lbl_kpi_low_stock_value = w.lbl_kpi_low_stock_value
        self.lbl_kpi_customers_value = w.lbl_kpi_customers_value
        self.lbl_low_stock_badge = w.lbl_low_stock_badge
        self.table_top_products = w.table_top_products
        self.list_low_stock = w.list_low_stock

        top_hdr = self.table_top_products.horizontalHeader()
        top_hdr.setStretchLastSection(False)
        top_hdr.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        top_hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table_top_products.setColumnWidth(0, 96)
        self.table_top_products.setColumnWidth(2, 108)
        self.table_top_products.setColumnWidth(3, 68)
        self.table_top_products.setColumnWidth(4, 104)
        self.list_low_stock.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    # Thêm hình minh họa: bạn nhỏ chạy bộ ở menu trái + khung "Xin chào" ở trang Tổng quan
    def _add_illustrations(self) -> None:
        w = self.window

        # --- Hình bạn nhỏ chạy bộ, đặt ngay trên đường kẻ ở cuối menu ---
        mascot = QLabel()
        mascot.setPixmap(theme.hinh("sidebar_mascot.png", 200, 165))
        mascot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cheer = QLabel("Cố lên! Bán thật nhiều nhé 💪")
        cheer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cheer.setStyleSheet("color: #FFFFFF; font-size: 12px; font-weight: 800; background: transparent;")
        pos = w.sidebar_layout.indexOf(w.sidebar_divider)
        w.sidebar_layout.insertWidget(pos, mascot)
        w.sidebar_layout.insertWidget(pos + 1, cheer)

        # --- Khung "Xin chào" nhiều màu ở đầu trang Tổng quan ---
        banner = QFrame()
        banner.setObjectName("welcome_banner")
        banner.setFixedHeight(120)
        banner.setStyleSheet(
            "QFrame#welcome_banner { border-radius: 18px;"
            " background: qlineargradient(x1:0, y1:0, x2:1, y2:0,"
            " stop:0 #0B1E3F, stop:0.6 #1E3A8A, stop:1 #FF5A1F); }"
            "QLabel { background: transparent; color: #FFFFFF; }"
        )
        row = QHBoxLayout(banner)
        row.setContentsMargins(26, 10, 16, 10)
        text_col = QVBoxLayout()
        self.lbl_welcome = QLabel()  # chữ "Xin chào ..." (điền tên trong apply_user)
        self.lbl_welcome.setStyleSheet("font-size: 22px; font-weight: 900; font-style: italic;")
        sub = QLabel("Khởi động thôi! Hôm nay cùng phá kỷ lục doanh thu nhé! 🔥")
        sub.setStyleSheet("font-size: 13px; font-weight: 600;")
        text_col.addStretch()
        text_col.addWidget(self.lbl_welcome)
        text_col.addWidget(sub)
        text_col.addStretch()
        art = QLabel()
        art.setPixmap(theme.hinh("banner_art.png", 300, 110))
        row.addLayout(text_col)
        row.addStretch()
        row.addWidget(art)
        w.dashboard_content_layout.insertWidget(0, banner)

    # Đặt 1 trang con vào chỗ trống trong cửa sổ chính
    def _replace_page_content(self, page_widget: QWidget, child_page: QWidget) -> None:
        layout = page_widget.layout()
        _clear_layout(layout)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(child_page)

    # Tạo 4 trang con và gắn vào cửa sổ chính (trang 1-4)
    def _embed_subpages(self) -> None:
        self.pos_page = PosSalesPage(self.db, self.current_user)
        self.products_page = ProductsPage(self.db)
        self.orders_page = OrdersHistoryPage(self.db)
        self.customers_page = CustomersPage(self.db)

        self._replace_page_content(self.stackedWidget.widget(1), self.pos_page)
        self._replace_page_content(self.stackedWidget.widget(2), self.products_page)
        self._replace_page_content(self.stackedWidget.widget(3), self.orders_page)
        self._replace_page_content(self.stackedWidget.widget(4), self.customers_page)

    # Nối các nút menu với trang tương ứng
    def _connect_signals(self) -> None:
        nav_map = [
            (self.btn_nav_dashboard, 0),
            (self.btn_nav_sales, 1),
            (self.btn_nav_products, 2),
            (self.btn_nav_orders, 3),
            (self.btn_nav_customers, 4),
        ]
        for btn, idx in nav_map:
            btn.clicked.connect(lambda _, i=idx: self._switch_page(i))

        self.btn_quick_pos.clicked.connect(lambda: self._switch_page(1))
        self.combo_date_filter.currentTextChanged.connect(self.refresh_dashboard)
        self.btn_logout.clicked.connect(self._handle_logout)

        for page in (self.pos_page, self.products_page, self.orders_page, self.customers_page):
            page.data_changed.connect(self._refresh_all)

    # Hiện tên vai trò + ca làm của người đang đăng nhập (góc dưới trái)
    def apply_user(self, user: dict[str, Any]) -> None:
        self.current_user = user
        self.pos_page.set_current_user(user)
        role_short = "Admin" if "Quản lý" in user["role"] else "Thu ngân"
        self.lbl_user_badge.setText(f"😎 {role_short} • {user['shift']}")
        self.lbl_welcome.setText(f"Xin chào, {user['full_name']}! 👋")
        self._switch_page(0)
        self._refresh_all()

    # Chuyển trang khi bấm menu (0 = Tổng quan, 1 = Bán hàng, 2 = Kho, 3 = Đơn hàng, 4 = Khách hàng)
    def _switch_page(self, index: int) -> None:
        self.stackedWidget.setCurrentIndex(index)
        buttons = [
            self.btn_nav_dashboard,
            self.btn_nav_sales,
            self.btn_nav_products,
            self.btn_nav_orders,
            self.btn_nav_customers,
        ]
        buttons[index].setChecked(True)
        if index == 0:
            self.refresh_dashboard()
        elif index == 1:
            self.pos_page.refresh()
        elif index == 2:
            self.products_page.refresh()
        elif index == 3:
            self.orders_page.refresh()
        elif index == 4:
            self.customers_page.refresh()

    # Có thay đổi dữ liệu ở 1 trang -> cập nhật lại tất cả các trang
    def _refresh_all(self) -> None:
        self.refresh_dashboard()
        self.pos_page.refresh()
        self.products_page.refresh()
        self.orders_page.refresh()
        self.customers_page.refresh()

    # ----- TRANG TỔNG QUAN: 4 thẻ số liệu, top bán chạy, cảnh báo tồn kho -----
    def refresh_dashboard(self) -> None:
        period = self.combo_date_filter.currentText()
        metrics = self.db.get_dashboard_metrics(period)
        # Tiêu đề thẻ doanh thu đổi theo khoảng thời gian đang chọn
        # (trước đây luôn ghi "hôm nay" và có số "+12.5%" là số giả)
        self.window.lbl_kpi_revenue_title.setText(f"💰  Doanh thu {period.lower()}")
        self.window.lbl_revenue_badge.setText(period)
        self.window.lbl_kpi_revenue_sub.setText("đơn đã thanh toán")
        self.lbl_kpi_revenue_value.setText(format_vnd(metrics["revenue"]))
        self.lbl_kpi_orders_value.setText(f"{metrics['order_count']} đơn")
        self.lbl_kpi_low_stock_value.setText(f"{metrics['low_stock_count']} mã SKU")
        self.lbl_kpi_customers_value.setText(f"{metrics['new_customers']} khách")
        self.lbl_low_stock_badge.setText(f"{metrics['low_stock_count']} SKU")

        top = metrics["top_products"]
        self.table_top_products.setRowCount(len(top))
        for r_idx, row in enumerate(top):
            self.table_top_products.setItem(r_idx, 0, _make_item(row["sku"]))
            self.table_top_products.setItem(r_idx, 1, _make_item(row["product_name"]))
            self.table_top_products.setItem(r_idx, 2, _make_item(row["category"]))
            self.table_top_products.setItem(r_idx, 3, _make_item(str(row["sold_qty"]), align_right=True))
            self.table_top_products.setItem(r_idx, 4, _make_item(format_vnd(row["revenue"]), align_right=True))

        self.list_low_stock.clear()
        low_items = metrics["low_stock_items"]
        if not low_items:
            self.list_low_stock.addItem("Tất cả sản phẩm đều đủ định mức tồn kho.")
        else:
            for p in low_items:
                self.list_low_stock.addItem(f"{p['name']} ({p['size_variant']}) — Còn {p['stock']}")

    # ----- NÚT "ĐĂNG XUẤT": ẩn cửa sổ chính, quay về màn hình đăng nhập -----
    def _handle_logout(self) -> None:
        self.window.hide()
        self.logout_requested.emit()

    def show(self) -> None:
        self.window.show()
