"""
=====================================================================
 FILE widgets.py  —  CÁC HÀM "VẼ" THẺ GIAO DIỆN
=====================================================================
Các thẻ (card) xuất hiện nhiều lần trên màn hình được tạo bằng code
ở đây, thay vì vẽ sẵn trong file .ui:

  • clear_layout()             : xoá sạch các thẻ cũ trước khi vẽ lại
  • build_product_card()       : thẻ MÓN ĂN ở trang chủ
  • build_cart_item_card()     : 1 dòng món trong GIỎ HÀNG (có nút + / −)
  • build_voucher_card()       : thẻ MÃ GIẢM GIÁ ở trang Ưu đãi
  • build_history_order_card() : thẻ ĐƠN CŨ ở trang Lịch sử

Mẹo: setProperty("productCard", True) giống như dán một "nhãn tên" lên
thành phần. File .ui có sẵn phần trang trí (QSS, giống CSS của web) nói
"thành phần nào có nhãn productCard thì tô màu/bo góc thế này".

Các kiểu bố cục (layout) dùng ở đây:
  QVBoxLayout = xếp các thứ theo CỘT DỌC (trên xuống dưới)
  QHBoxLayout = xếp các thứ theo HÀNG NGANG (trái sang phải)
  QSpacerItem = khoảng trống co giãn, dùng để đẩy các thứ sang 1 bên
=====================================================================
"""

from __future__ import annotations

from typing import Any, Callable

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,        # Khung chứa (dùng làm nền của thẻ)
    QHBoxLayout,
    QLabel,        # Dòng chữ (hoặc emoji)
    QLayout,
    QPushButton,   # Nút bấm
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
)

from database import SnackItem, VoucherItem, format_vnd


def clear_layout(layout: QLayout) -> None:
    """Xoá hết mọi thứ bên trong 1 bố cục (để chuẩn bị vẽ lại)."""
    while layout.count():                 # Còn phần tử nào thì còn xoá
        item = layout.takeAt(0)           # Lấy phần tử đầu tiên ra
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()          # Là 1 thành phần giao diện → xoá nó
        elif item.layout() is not None:
            clear_layout(item.layout())   # Là 1 bố cục con → xoá bên trong nó (gọi lại chính hàm này)


def _set_prop(widget: Any, key: str, value: Any) -> None:
    """Viết tắt cho widget.setProperty(...) — dán 'nhãn' để file .ui tô màu."""
    widget.setProperty(key, value)


# =====================================================================
#   THẺ MÓN ĂN (trang chủ)
# =====================================================================
def build_product_card(
    item: SnackItem,
    on_open_detail: Callable[[SnackItem], None],   # Hàm gọi khi bấm vào món
) -> QFrame:
    """Tạo 1 thẻ món ăn gồm: hình, tên, đánh giá, giá, nút '+ Thêm'."""
    card = QFrame()
    card.setFrameShape(QFrame.Shape.NoFrame)
    _set_prop(card, "productCard", True)

    layout = QVBoxLayout(card)            # Các thứ trong thẻ xếp dọc
    layout.setContentsMargins(12, 12, 12, 12)   # Lề trong: trái, trên, phải, dưới
    layout.setSpacing(8)                  # Khoảng cách giữa các dòng

    # --- Hình món (emoji to) ---
    img = QLabel(item.emoji)
    img.setMinimumHeight(130)
    img.setMaximumHeight(130)
    img.setAlignment(Qt.AlignmentFlag.AlignCenter)   # Căn giữa
    _set_prop(img, "prodImage", True)
    layout.addWidget(img)

    # --- Tên món ---
    title = QLabel(item.name)
    title.setWordWrap(True)               # Tên dài thì tự xuống dòng
    _set_prop(title, "prodName", True)
    layout.addWidget(title)

    # --- Hàng đánh giá sao ---
    rating_row = QHBoxLayout()
    rating = QLabel(item.rating)
    _set_prop(rating, "prodRating", True)
    rating_row.addWidget(rating)
    rating_row.addItem(QSpacerItem(10, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
    layout.addLayout(rating_row)

    # --- Hàng dưới cùng: giá bên trái, nút "+ Thêm" bên phải ---
    bottom_row = QHBoxLayout()
    price = QLabel(format_vnd(item.base_price))
    _set_prop(price, "prodPrice", True)
    bottom_row.addWidget(price)
    bottom_row.addItem(QSpacerItem(10, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))

    btn_add = QPushButton("+ Thêm")
    _set_prop(btn_add, "prodAddBtn", True)
    btn_add.setCursor(Qt.CursorShape.PointingHandCursor)   # Di chuột vào thì hiện hình bàn tay
    btn_add.clicked.connect(lambda: on_open_detail(item))  # Bấm → mở hộp thoại chọn món
    bottom_row.addWidget(btn_add)
    layout.addLayout(bottom_row)

    # Bấm vào bất kỳ chỗ nào trên thẻ cũng mở hộp thoại chọn món
    card.mousePressEvent = lambda _e: on_open_detail(item)  # type: ignore[method-assign]
    return card   # Trả về thẻ món đã tạo xong


# =====================================================================
#   DÒNG MÓN TRONG GIỎ HÀNG
# =====================================================================
def build_cart_item_card(
    index: int,                                   # Vị trí của món trong giỏ (0, 1, 2...)
    cart_item: dict[str, Any],                    # Thông tin món
    on_change_qty: Callable[[int, int], None],    # Hàm gọi khi bấm + hoặc −
) -> QFrame:
    """Tạo 1 dòng giỏ hàng: hình | tên, ghi chú, thành tiền, nút − số lượng +."""
    card = QFrame()
    card.setFrameShape(QFrame.Shape.NoFrame)
    _set_prop(card, "cartCard", True)

    outer = QHBoxLayout(card)    # Xếp ngang: hình bên trái, thông tin bên phải
    outer.setContentsMargins(10, 10, 10, 10)
    outer.setSpacing(10)

    # --- Hình nhỏ bên trái ---
    thumb = QLabel(cart_item["emoji"])
    thumb.setFixedSize(48, 48)
    thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
    _set_prop(thumb, "cartThumb", True)
    outer.addWidget(thumb)

    # --- Cột thông tin bên phải (xếp dọc) ---
    info = QVBoxLayout()
    info.setSpacing(3)

    title = QLabel(cart_item["name"])
    _set_prop(title, "cartItemTitle", True)
    info.addWidget(title)

    # .get("note", "Mặc định"): nếu món không có ghi chú thì hiện chữ "Mặc định"
    note = QLabel(cart_item.get("note", "Mặc định"))
    note.setWordWrap(True)
    _set_prop(note, "cartItemNote", True)
    info.addWidget(note)

    # --- Hàng dưới: thành tiền | − số lượng + ---
    bottom = QHBoxLayout()
    bottom.setSpacing(5)

    line_total = cart_item["unit_price"] * cart_item["qty"]   # Thành tiền = giá × số lượng
    price = QLabel(format_vnd(line_total))
    _set_prop(price, "cartItemPrice", True)
    bottom.addWidget(price)
    bottom.addItem(QSpacerItem(10, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))

    btn_minus = QPushButton("−")
    btn_minus.setFixedSize(22, 22)
    _set_prop(btn_minus, "cartQtyMinus", True)
    btn_minus.clicked.connect(lambda: on_change_qty(index, -1))   # Giảm 1
    bottom.addWidget(btn_minus)

    lbl_qty = QLabel(str(cart_item["qty"]))
    lbl_qty.setMinimumSize(16, 22)
    lbl_qty.setAlignment(Qt.AlignmentFlag.AlignCenter)
    _set_prop(lbl_qty, "cartQtyVal", True)
    bottom.addWidget(lbl_qty)

    btn_plus = QPushButton("+")
    btn_plus.setFixedSize(22, 22)
    _set_prop(btn_plus, "cartQtyPlus", True)
    btn_plus.clicked.connect(lambda: on_change_qty(index, 1))     # Tăng 1
    bottom.addWidget(btn_plus)

    info.addLayout(bottom)
    outer.addLayout(info)
    return card   # Trả về dòng giỏ hàng đã tạo xong


# =====================================================================
#   THẺ VOUCHER (trang Ưu đãi)
# =====================================================================
def build_voucher_card(
    voucher: VoucherItem,
    on_use_voucher: Callable[[VoucherItem], None],   # Hàm gọi khi bấm "Dùng ngay"
) -> QFrame:
    """Tạo 1 thẻ voucher hình 'vé': nhãn, tiêu đề, điều kiện, nút dùng."""
    card = QFrame()
    card.setFrameShape(QFrame.Shape.NoFrame)
    _set_prop(card, "voucherCard", True)

    outer = QHBoxLayout(card)
    outer.setContentsMargins(10, 12, 14, 12)
    outer.setSpacing(12)

    # Dải màu trang trí bên trái (cho giống tấm vé)
    accent = QFrame()
    _set_prop(accent, "ticketAccent", True)
    outer.addWidget(accent)

    body = QVBoxLayout()
    body.setSpacing(6)

    # --- Nhãn trên cùng (vd "GIẢM 30K") — voucher freeship dùng màu khác ---
    top = QHBoxLayout()
    badge = QLabel(voucher.badge_text)
    badge_prop = "voucherBadgeShip" if voucher.category == "freeship" else "voucherBadge"
    _set_prop(badge, badge_prop, True)
    top.addWidget(badge)
    top.addItem(QSpacerItem(10, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
    body.addLayout(top)

    # --- Tiêu đề ---
    title = QLabel(voucher.title)
    _set_prop(title, "voucherTitle", True)
    body.addWidget(title)

    # --- Điều kiện: đơn tối thiểu, mã, hạn dùng ---
    cond = QLabel(f"Cho đơn từ {format_vnd(voucher.min_order)} • Mã: {voucher.code} • HSD: {voucher.expiry}")
    cond.setWordWrap(True)
    _set_prop(cond, "voucherCond", True)
    body.addWidget(cond)

    # --- Nút: đã lưu thì ghi "Dùng Ngay", chưa lưu thì ghi "Lưu & Dùng" ---
    btn_row = QHBoxLayout()
    btn_row.addItem(QSpacerItem(10, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
    btn_use = QPushButton("Dùng Ngay" if voucher.is_saved else "Lưu & Dùng")
    _set_prop(btn_use, "voucherAction", "use" if voucher.is_saved else "saved")
    btn_use.setCursor(Qt.CursorShape.PointingHandCursor)
    btn_use.clicked.connect(lambda: on_use_voucher(voucher))
    btn_row.addWidget(btn_use)
    body.addLayout(btn_row)

    outer.addLayout(body)
    return card   # Trả về thẻ voucher đã tạo xong


# =====================================================================
#   THẺ ĐƠN HÀNG CŨ (trang Lịch sử)
# =====================================================================
def build_history_order_card(
    order: dict[str, Any],
    on_rate: Callable[[dict[str, Any]], None],      # Hàm gọi khi bấm "Đánh giá"
    on_reorder: Callable[[dict[str, Any]], None],   # Hàm gọi khi bấm "Đặt lại"
) -> QFrame:
    """Tạo 1 thẻ đơn cũ: mã đơn, trạng thái, các món, tổng tiền, nút đánh giá/đặt lại."""
    card = QFrame()
    card.setFrameShape(QFrame.Shape.NoFrame)
    _set_prop(card, "historyCard", True)

    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(10)

    # --- Hàng 1: mã đơn + ngày giờ (trái), trạng thái (phải) ---
    top = QHBoxLayout()
    meta = QLabel(f"{order['order_code']} • {order['created_at']}")
    _set_prop(meta, "orderMeta", True)
    top.addWidget(meta)
    top.addItem(QSpacerItem(20, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))

    status_lbl = QLabel(order["status"])
    # Đơn đã huỷ dùng màu khác đơn hoàn thành
    badge_state = "cancelled" if order["status"] == "Đã hủy" else "completed"
    _set_prop(status_lbl, "statusBadge", badge_state)
    top.addWidget(status_lbl)
    layout.addLayout(top)

    # --- Hàng 2: hình | tóm tắt món + quán + địa chỉ | tổng tiền ---
    mid = QHBoxLayout()
    mid.setSpacing(12)

    thumb = QLabel(order["thumb_emoji"])
    thumb.setFixedSize(58, 58)
    thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
    _set_prop(thumb, "orderThumb", True)
    mid.addWidget(thumb)

    info_col = QVBoxLayout()
    info_col.setSpacing(4)
    items_lbl = QLabel(order["items_summary"])
    items_lbl.setWordWrap(True)
    _set_prop(items_lbl, "orderItems", True)
    info_col.addWidget(items_lbl)

    sub_lbl = QLabel(f"{order['store_name']} • {order['address_text']} • {order['payment_method']}")
    _set_prop(sub_lbl, "orderSub", True)
    info_col.addWidget(sub_lbl)
    mid.addLayout(info_col)

    mid.addItem(QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))

    total_lbl = QLabel(format_vnd(order["total"]))
    _set_prop(total_lbl, "orderTotal", True)
    mid.addWidget(total_lbl)
    layout.addLayout(mid)

    # --- Đường kẻ ngang phân cách ---
    divider = QFrame()
    _set_prop(divider, "cardDivider", True)
    layout.addWidget(divider)

    # --- Hàng 3: các nút hành động (căn phải) ---
    actions = QHBoxLayout()
    actions.setSpacing(10)
    actions.addItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))

    # Nút đánh giá: chỉ hiện với đơn KHÔNG bị huỷ
    if order["status"] != "Đã hủy":
        rated = int(order.get("user_rating") or 0)   # Số sao đã đánh giá (0 = chưa đánh giá)
        rate_text = f"Đã đánh giá {rated}★" if rated > 0 else "Đánh giá ⭐"
        btn_rate = QPushButton(rate_text)
        _set_prop(btn_rate, "rateBtn", True)
        btn_rate.setEnabled(rated == 0)               # Đánh giá rồi thì khoá nút lại
        btn_rate.clicked.connect(lambda: on_rate(order))
        actions.addWidget(btn_rate)

    # Nút đặt lại: luôn có
    btn_reorder = QPushButton("Đặt Lại")
    _set_prop(btn_reorder, "reorderBtn", True)
    btn_reorder.setCursor(Qt.CursorShape.PointingHandCursor)
    btn_reorder.clicked.connect(lambda: on_reorder(order))
    actions.addWidget(btn_reorder)

    layout.addLayout(actions)
    return card   # Trả về thẻ đơn hàng đã tạo xong
