"""
=====================================================================
 FILE dialogs.py  —  HỘP THOẠI CHỌN MÓN
=====================================================================
Khi bấm vào 1 món ăn ở trang chủ, hộp thoại này hiện ra để chọn:
  • Size (Nhỏ / Vừa / Lớn)      → mỗi size cộng thêm tiền khác nhau
  • Độ cay                      → không đổi giá
  • Topping (phô mai, hành phi, rong biển) → mỗi topping cộng thêm tiền
  • Số lượng (+ / −)
  • Ghi chú riêng
Bấm "Thêm vào giỏ" → kết quả được lưu vào self.result_item để
cửa sổ chính lấy ra và thêm vào giỏ hàng.
Giao diện lấy từ file product_detail_dialog.ui
=====================================================================
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PyQt6 import uic
from PyQt6.QtWidgets import QDialog   # QDialog: cửa sổ nhỏ bật lên, có nút OK/Huỷ

from database import SnackItem, format_vnd


class ProductDetailDialog(QDialog):
    """Hộp thoại tuỳ chỉnh món trước khi thêm vào giỏ."""

    # Bảng giá size: tên nút → (tên size, tiền cộng thêm)
    SIZE_DELTAS = {
        "rb_size_s": ("Nhỏ", 0),        # Size nhỏ: giữ nguyên giá gốc
        "rb_size_m": ("Vừa", 10000),    # Size vừa: +10.000đ
        "rb_size_l": ("Lớn", 20000),    # Size lớn: +20.000đ
    }

    # Bảng giá topping: (tên ô tích, tên topping, tiền cộng thêm)
    TOPPINGS = [
        ("cb_cheese", "Sốt phô mai", 8000),
        ("cb_fried_onion", "Hành phi giòn", 5000),
        ("cb_seaweed", "Rong biển vụn", 5000),
    ]

    def __init__(self, product: SnackItem, parent: Any = None) -> None:   # Hàm khởi tạo: chạy khi mở hộp thoại
        super().__init__(parent)
        ui_path = Path(__file__).resolve().parent / "product_detail_dialog.ui"
        uic.loadUi(str(ui_path), self)

        self.product = product                        # Món đang được chọn
        self.quantity = 1                             # Số lượng, mặc định 1
        self.result_item: dict[str, Any] | None = None  # Kết quả (chỉ có khi bấm "Thêm vào giỏ")

        self._populate_product_info()   # Điền thông tin món
        self._connect_signals()         # Gắn nút bấm
        self._update_total_price()      # Tính và hiện giá

    def _populate_product_info(self) -> None:
        """Điền tên, hình, mô tả, đánh giá... của món vào hộp thoại."""
        self.lbl_product_image.setText(self.product.emoji)
        self.lbl_product_title.setText(self.product.name)
        self.lbl_rating.setText(f"{self.product.rating} • {self.product.sold_count} đã bán")
        self.lbl_spice_badge.setText(self.product.spice_label)
        self.lbl_product_desc.setText(self.product.description)
        self.rb_size_s.setText(f"Nhỏ ({format_vnd(self.product.base_price)})")
        self.rb_size_s.setChecked(True)   # Mặc định chọn size Nhỏ
        self.lbl_qty.setText("1")

    def _connect_signals(self) -> None:
        """Gắn các nút với hàm xử lý."""
        self.btn_cancel.clicked.connect(self.reject)               # Huỷ → đóng, không thêm gì
        self.btn_minus.clicked.connect(lambda: self._change_qty(-1))  # Nút −
        self.btn_plus.clicked.connect(lambda: self._change_qty(1))    # Nút +
        self.btn_confirm_add.clicked.connect(self._confirm_selection)  # Nút "Thêm vào giỏ"

        # Mỗi khi đổi size hoặc tích/bỏ tích topping → tính lại giá
        for rb in (self.rb_size_s, self.rb_size_m, self.rb_size_l):
            rb.toggled.connect(self._update_total_price)
        for cb_name, _, _ in self.TOPPINGS:   # LẶP qua từng ô topping (dấu _ = bỏ qua giá trị không dùng)
            getattr(self, cb_name).toggled.connect(self._update_total_price)

    def _change_qty(self, delta: int) -> None:
        """Tăng/giảm số lượng, giới hạn trong khoảng 1 đến 20."""
        self.quantity = max(1, min(20, self.quantity + delta))
        self.lbl_qty.setText(str(self.quantity))
        self._update_total_price()

    # ----- Các hàm đọc lựa chọn hiện tại của người dùng -----
    def _selected_size(self) -> tuple[str, int]:
        """Trả về (tên size, tiền cộng thêm) của size đang được chọn."""
        for obj_name, info in self.SIZE_DELTAS.items():   # LẶP qua 3 nút size
            if getattr(self, obj_name).isChecked():   # NẾU nút này đang được chọn...
                return info   # ...trả về (tên size, tiền thêm)
        return ("Nhỏ", 0)   # Không nút nào được chọn → mặc định size Nhỏ

    def _selected_spice(self) -> str:
        """Trả về chữ của mức cay đang được chọn."""
        for rb in (self.rb_spice_none, self.rb_spice_medium, self.rb_spice_hot):   # LẶP qua 3 nút độ cay
            if rb.isChecked():   # NẾU nút này đang được chọn...
                return rb.text()   # ...trả về chữ trên nút
        return "Cay vừa"   # Không nút nào được chọn → mặc định Cay vừa

    def _selected_toppings(self) -> tuple[list[str], int]:
        """Trả về (danh sách tên topping đã tích, tổng tiền topping)."""
        names: list[str] = []
        extra = 0
        for cb_name, label, price in self.TOPPINGS:   # LẶP qua từng topping
            if getattr(self, cb_name).isChecked():   # NẾU topping này được tích...
                names.append(label)
                extra += price
        return names, extra   # Trả về (danh sách tên, tổng tiền topping)

    # =================================================================
    #   KHỐI TÍNH GIÁ
    # =================================================================
    def compute_unit_price(self) -> int:
        """Giá 1 phần = giá gốc + tiền size + tiền topping."""
        # Ví dụ: Gà rán 35.000 + size Vừa 10.000 + phô mai 8.000 = 53.000đ
        _, size_delta = self._selected_size()
        _, topping_extra = self._selected_toppings()
        return self.product.base_price + size_delta + topping_extra   # Cộng 3 khoản lại

    def _update_total_price(self) -> None:
        """Hiện tổng tiền (giá 1 phần × số lượng) lên nút 'Thêm vào giỏ'."""
        total = self.compute_unit_price() * self.quantity
        self.btn_confirm_add.setText(f"Thêm Vào Giỏ • {format_vnd(total)}")

    # =================================================================
    #   KHỐI XÁC NHẬN "THÊM VÀO GIỎ"
    # =================================================================
    def _confirm_selection(self) -> None:
        size_name, _ = self._selected_size()
        spice = self._selected_spice()
        toppings, _ = self._selected_toppings()
        # Ghép các lựa chọn thành 1 dòng ghi chú, vd "Size Vừa • Cay vừa • Sốt phô mai"
        parts = [f"Size {size_name}", spice] + toppings
        user_note = self.input_note.text().strip()
        if user_note:   # NẾU người dùng có gõ ghi chú → thêm vào cuối
            parts.append(user_note)

        # Đóng gói món đã chọn thành 1 dict (giống cấu trúc 1 món trong giỏ hàng)
        self.result_item = {
            "product_id": self.product.id,
            "name": self.product.name,
            "emoji": self.product.emoji,
            "note": " • ".join(parts),
            "unit_price": self.compute_unit_price(),
            "qty": self.quantity,
        }
        self.accept()   # Đóng hộp thoại và báo "đồng ý"
