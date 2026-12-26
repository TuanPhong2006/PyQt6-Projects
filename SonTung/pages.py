"""
=====================================================================
 FILE pages.py  —  4 TRANG PHỤ CỦA CỬA SỔ CHÍNH
=====================================================================
Cửa sổ chính có một "chồng trang" (stackedWidget). Ngoài Trang chủ,
4 trang còn lại được viết ở đây:

  1) DealsPage          → Trang ƯU ĐÃI / KHO VOUCHER    (giao diện: deals_page.ui)
  2) OrderTrackingPage  → Trang THEO DÕI ĐƠN HÀNG       (giao diện: order_tracking_page.ui)
  3) HistoryPage        → Trang LỊCH SỬ ĐƠN HÀNG        (giao diện: history_page.ui)
  4) ProfilePage        → Trang HỒ SƠ & ĐỊA CHỈ         (giao diện: profile_page.ui)

Mỗi trang nhận vào vài hàm "gọi ngược" (callback) từ cửa sổ chính.
Khi có việc cần báo (vd bấm "Dùng ngay" voucher), trang sẽ gọi hàm đó
để cửa sổ chính xử lý tiếp (vd thêm voucher vào giỏ hàng).
=====================================================================
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from PyQt6 import uic
from PyQt6.QtCore import Qt, QTimer    # QTimer: đồng hồ hẹn giờ, cứ X mili-giây chạy 1 hàm
from PyQt6.QtWidgets import (
    QButtonGroup,     # Nhóm các nút chọn (radio) để chỉ chọn được 1 cái
    QInputDialog,     # Hộp thoại nhỏ để người dùng gõ chữ hoặc chọn số
    QMessageBox,
    QRadioButton,     # Nút tròn "chọn 1 trong nhiều"
    QSizePolicy,
    QSpacerItem,
    QWidget,
)

from database import SnackVibeDB, VoucherItem, format_vnd
from widgets import build_history_order_card, build_voucher_card, clear_layout


# #####################################################################
#   TRANG 1: ƯU ĐÃI / KHO VOUCHER
# #####################################################################
class DealsPage(QWidget):
    """Trang Ưu đãi: hiện danh sách voucher, lọc theo loại, lưu mã sự kiện."""

    # Bảng tra: tên nút lọc trong file .ui → loại voucher trong database
    FILTER_MAP = {
        "btn_filter_all": "all",            # Tất cả
        "btn_filter_freeship": "freeship",  # Miễn phí ship
        "btn_filter_food": "food",          # Giảm giá món
        "btn_filter_new_user": "new_user",  # Dành cho bạn mới
    }

    def __init__(   # Hàm khởi tạo: chạy 1 lần khi trang Ưu đãi được tạo
        self,
        db: SnackVibeDB,
        on_apply_voucher_to_cart: Callable[[VoucherItem], None],   # Hàm của cửa sổ chính để áp voucher
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        uic.loadUi(str(Path(__file__).resolve().parent / "deals_page.ui"), self)
        self.db = db
        self.on_apply_voucher_to_cart = on_apply_voucher_to_cart
        self.current_filter = "all"   # Đang lọc loại nào (mặc định: tất cả)

        self._connect_signals()
        self.refresh()   # Vẽ danh sách voucher lần đầu

    def _connect_signals(self) -> None:
        """Gắn nút bấm với hàm xử lý."""
        self.btn_save_voucher.clicked.connect(self._handle_save_code)   # Nút "Lưu mã"
        for btn_name, category in self.FILTER_MAP.items():   # LẶP qua từng nút lọc trong bảng tra
            btn = getattr(self, btn_name)
            btn.clicked.connect(lambda _checked, cat=category: self._set_filter(cat))

    def _set_filter(self, category: str) -> None:
        """Bấm 1 nút lọc → ghi nhớ loại đó → vẽ lại danh sách."""
        self.current_filter = category
        self.refresh()

    # =================================================================
    #   KHỐI LƯU MÃ SỰ KIỆN (người dùng tự gõ mã)
    # =================================================================
    def _handle_save_code(self) -> None:
        code = self.input_event_code.text().strip()
        ok, msg = self.db.save_voucher_code(code)   # Nhờ database lưu mã
        if ok:   # NẾU lưu thành công...
            self.input_event_code.clear()   # Xoá chữ trong ô
            self.refresh()                  # Vẽ lại để thấy voucher mới
            QMessageBox.information(self, "Kho Voucher SnackVibe", msg)
        else:   # NGƯỢC LẠI (lưu thất bại)...
            QMessageBox.warning(self, "Mã không hợp lệ", msg)

    # =================================================================
    #   KHỐI VẼ DANH SÁCH VOUCHER (lưới 2 cột)
    # =================================================================
    def refresh(self) -> None:
        clear_layout(self.grid_vouchers)   # Xoá thẻ cũ
        vouchers = self.db.list_vouchers(self.current_filter)
        for idx, voucher in enumerate(vouchers):   # LẶP qua từng voucher (idx = số thứ tự)
            card = build_voucher_card(voucher, self._use_voucher)
            # Hàng = idx // 2, cột = idx % 2  → mỗi hàng 2 voucher
            self.grid_vouchers.addWidget(card, idx // 2, idx % 2)

        # Khoảng trống cuối lưới để các thẻ dồn lên trên
        row_end = (len(vouchers) + 1) // 2
        self.grid_vouchers.addItem(
            QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding),
            row_end,
            0,
        )

    def _use_voucher(self, voucher: VoucherItem) -> None:
        """Bấm 'Dùng ngay' / 'Lưu & Dùng' trên 1 thẻ voucher."""
        if not voucher.is_saved:                 # Chưa lưu → lưu luôn
            self.db.mark_voucher_saved(voucher.id)
            self.refresh()
        self.on_apply_voucher_to_cart(voucher)   # Báo cửa sổ chính áp voucher vào giỏ


# #####################################################################
#   TRANG 2: THEO DÕI ĐƠN HÀNG (mô phỏng giao hàng)
# #####################################################################
class OrderTrackingPage(QWidget):
    """Trang theo dõi đơn: thanh tiến trình tự chạy qua 4 giai đoạn."""

    # 4 giai đoạn của đơn hàng. Mỗi giai đoạn gồm:
    # (phần trăm thanh tiến trình, trạng thái, thời gian dự kiến, dòng mô tả)
    STAGES = [
        (25, "● Đã xác nhận đơn", "🕒 Dự kiến đến trong 15 phút", "Quán đang tiếp nhận đơn hàng của bạn"),
        (50, "● Quán đang chuẩn bị", "🕒 Dự kiến đến trong 12 phút", "Đầu bếp SnackVibe đang chế biến nóng giòn"),
        (75, "● Đang giao tới bạn", "🕒 Dự kiến đến trong 8 phút", "Tài xế đang di chuyển trên đường Lê Duẩn"),
        (100, "● Giao thành công", "✓ Đã giao tận nơi", "Đơn hàng đã hoàn tất. Chúc bạn ngon miệng!"),
    ]

    def __init__(   # Hàm khởi tạo: chạy 1 lần khi trang Theo dõi đơn được tạo
        self,
        db: SnackVibeDB,
        on_order_completed: Callable[[], None],   # Hàm báo cửa sổ chính khi đơn giao xong
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        uic.loadUi(str(Path(__file__).resolve().parent / "order_tracking_page.ui"), self)
        self.db = db
        self.on_order_completed = on_order_completed
        self.active_order_code = "#SV202688"   # Mã đơn mẫu (trước khi có đơn thật)
        self.stage_index = 2                    # Đang ở giai đoạn số mấy (đếm từ 0)

        # ----- ĐỒNG HỒ MÔ PHỎNG -----
        # Cứ 4000 mili-giây (= 4 giây) thì gọi hàm _advance_stage một lần
        # để chuyển đơn sang giai đoạn tiếp theo.
        self.sim_timer = QTimer(self)
        self.sim_timer.setInterval(4000)
        self.sim_timer.timeout.connect(self._advance_stage)

        # ----- Các nút hỗ trợ (chỉ hiện thông báo, không gọi thật) -----
        self.btn_support.clicked.connect(
            lambda: QMessageBox.information(
                self,
                "Hỗ trợ SnackVibe",
                f"Tổng đài hỗ trợ đơn {self.active_order_code}: 1900 6868 (phản hồi trong 30 giây).",
            )
        )
        self.btn_call_driver.clicked.connect(
            lambda: QMessageBox.information(
                self,
                "Gọi tài xế",
                "Đang kết nối cuộc gọi miễn phí tới tài xế Nguyễn Văn A (37B2-123.45)...",
            )
        )
        self.btn_chat_driver.clicked.connect(self._chat_with_driver)

    def _chat_with_driver(self) -> None:
        """Bấm 'Nhắn tin tài xế': hiện ô để gõ lời nhắn."""
        # getText trả về 2 giá trị: chữ đã gõ, và ok (True nếu bấm OK, False nếu bấm Huỷ)
        msg, ok = QInputDialog.getText(
            self,
            "Nhắn tin tài xế Nguyễn Văn A",
            "Nhập lời nhắn gửi tài xế:",
            text="Anh ơi tới cổng gọi em nhé!",
        )
        if ok and msg.strip():   # NẾU bấm OK và có gõ chữ...
            QMessageBox.information(self, "Đã gửi tin nhắn", f"Đã gửi tới tài xế: \"{msg.strip()}\"")

    # =================================================================
    #   KHỐI BẮT ĐẦU THEO DÕI 1 ĐƠN MỚI
    # =================================================================
    def start_tracking_order(self, order: dict[str, Any]) -> None:
        """Được gọi ngay sau khi đặt đơn: hiện thông tin đơn và bật đồng hồ mô phỏng."""
        self.active_order_code = order["order_code"]
        self.lbl_order_id.setText(f"Đơn hàng {order['order_code']}")

        # Đổi chuỗi JSON đã lưu trở lại thành danh sách các món
        items = json.loads(order["items_json"])
        # Màn hình chỉ có 2 dòng để hiện món:
        #   dòng 1: món đầu tiên
        #   dòng 2: món thứ hai, HOẶC "và N món khác" nếu có từ 3 món trở lên
        if items:
            first = items[0]
            self.lbl_order_item_1.setText(f"{first['qty']}x {first['name']}")
            self.lbl_order_item_price_1.setText(format_vnd(first["unit_price"] * first["qty"]))
        if len(items) == 2:   # TRƯỜNG HỢP đơn có đúng 2 món → hiện món thứ 2
            second = items[1]
            self.lbl_order_item_2.setText(f"{second['qty']}x {second['name']}")
            self.lbl_order_item_price_2.setText(format_vnd(second["unit_price"] * second["qty"]))
            self.lbl_order_item_2.setVisible(True)
            self.lbl_order_item_price_2.setVisible(True)
        elif len(items) > 2:   # TRƯỜNG HỢP đơn có từ 3 món trở lên → gộp lại thành 'và N món khác'
            rest_qty = sum(it["qty"] for it in items[1:])                     # Tổng số lượng các món còn lại
            rest_price = sum(it["unit_price"] * it["qty"] for it in items[1:])  # Tổng tiền các món còn lại
            self.lbl_order_item_2.setText(f"và {rest_qty} món ăn vặt khác")
            self.lbl_order_item_price_2.setText(format_vnd(rest_price))
            self.lbl_order_item_2.setVisible(True)
            self.lbl_order_item_price_2.setVisible(True)
        else:   # TRƯỜNG HỢP còn lại (chỉ 1 món)
            # Chỉ có 1 món → ẩn dòng 2
            self.lbl_order_item_2.setVisible(False)
            self.lbl_order_item_price_2.setVisible(False)

        self.lbl_total_paid.setText(f"{format_vnd(order['total'])} • {order['payment_method']}")
        self.lbl_route_street.setText(f"Đang giao tới {order['address_text']}")

        # Bắt đầu từ giai đoạn 0 và bật đồng hồ
        self.stage_index = 0
        self._apply_stage(0)
        self.sim_timer.start()

    # =================================================================
    #   KHỐI CHUYỂN GIAI ĐOẠN (đồng hồ gọi mỗi 4 giây)
    # =================================================================
    def _advance_stage(self) -> None:
        if self.stage_index < len(self.STAGES) - 1:   # Chưa tới giai đoạn cuối
            self.stage_index += 1
            self._apply_stage(self.stage_index)
            if self.stage_index == len(self.STAGES) - 1:   # Vừa tới giai đoạn cuối = giao xong
                self.sim_timer.stop()                       # Tắt đồng hồ
                self.db.complete_order(self.active_order_code)   # Lưu trạng thái "Hoàn thành"
                self.on_order_completed()                   # Báo cửa sổ chính
        else:   # NGƯỢC LẠI (đã ở giai đoạn cuối rồi)...
            self.sim_timer.stop()

    def _apply_stage(self, idx: int) -> None:
        """Cập nhật màn hình theo giai đoạn số idx."""
        progress, status_text, eta_text, street_hint = self.STAGES[idx]
        self.progress_order.setValue(progress)    # Thanh tiến trình
        self.lbl_order_status.setText(status_text)
        self.lbl_eta_badge.setText(eta_text)
        if idx < len(self.STAGES) - 1:   # NẾU chưa phải giai đoạn cuối...
            self.lbl_route_street.setText(street_hint)
        else:   # NGƯỢC LẠI (giai đoạn cuối) — hai nhánh hiện cùng 1 kiểu chữ
            self.lbl_route_street.setText(street_hint)

        # Tô màu 4 bước: bước đã xong / bước hiện tại / bước chưa tới.
        # Màu sắc cụ thể được định nghĩa trong file .ui (dựa vào các "thuộc tính" này).
        step_labels = [
            self.lbl_step_title_1,
            self.lbl_step_title_2,
            self.lbl_step_title_3,
            self.lbl_step_title_4,
        ]
        for i, lbl in enumerate(step_labels):   # LẶP qua 4 nhãn bước (i = 0, 1, 2, 3)
            lbl.setProperty("stepDone", i < idx)       # Đã xong
            lbl.setProperty("stepCurrent", i == idx)   # Đang ở bước này
            lbl.setProperty("stepPending", i > idx)    # Chưa tới
            # 2 dòng dưới bắt Qt vẽ lại màu sau khi đổi thuộc tính
            lbl.style().unpolish(lbl)
            lbl.style().polish(lbl)


# #####################################################################
#   TRANG 3: LỊCH SỬ ĐƠN HÀNG
# #####################################################################
class HistoryPage(QWidget):
    """Trang Lịch sử: xem đơn cũ, lọc, tìm kiếm, đánh giá sao, đặt lại."""

    def __init__(   # Hàm khởi tạo: chạy 1 lần khi trang Lịch sử được tạo
        self,
        db: SnackVibeDB,
        user_id: int,
        on_reorder: Callable[[list[dict[str, Any]]], None],   # Hàm của cửa sổ chính để thêm lại món vào giỏ
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        uic.loadUi(str(Path(__file__).resolve().parent / "history_page.ui"), self)
        self.db = db
        self.user_id = user_id
        self.on_reorder = on_reorder

        # Đổi bộ lọc trạng thái hoặc gõ ô tìm kiếm → vẽ lại danh sách
        self.combo_status_filter.currentTextChanged.connect(self.refresh)
        self.input_date_search.textChanged.connect(self.refresh)
        self.refresh()

    def set_user(self, user_id: int) -> None:   # Đổi người dùng rồi tải lại danh sách đơn
        self.user_id = user_id
        self.refresh()

    # =================================================================
    #   KHỐI VẼ DANH SÁCH ĐƠN CŨ
    # =================================================================
    def refresh(self) -> None:
        clear_layout(self.history_list_layout)
        orders = self.db.list_orders(
            self.user_id,
            self.combo_status_filter.currentText(),   # Trạng thái đang chọn
            self.input_date_search.text(),            # Chữ đang tìm
        )
        for order in orders:   # LẶP qua từng đơn → tạo 1 thẻ đơn
            card = build_history_order_card(order, self._handle_rate, self._handle_reorder)
            self.history_list_layout.addWidget(card)

        self.history_list_layout.addItem(
            QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        )

    # =================================================================
    #   KHỐI ĐÁNH GIÁ SAO
    # =================================================================
    def _handle_rate(self, order: dict[str, Any]) -> None:
        # Hiện hộp chọn số từ 1 đến 5
        stars, ok = QInputDialog.getInt(
            self,
            f"Đánh giá đơn {order['order_code']}",
            "Chọn số sao đánh giá (1 - 5 ★):",
            value=5,
            min=1,
            max=5,
        )
        if ok:   # NẾU người dùng bấm OK (không bấm Huỷ)...
            self.db.rate_order(order["id"], stars)   # Lưu số sao
            self.refresh()
            QMessageBox.information(self, "Cảm ơn bạn!", f"Bạn đã đánh giá {stars} ★ cho đơn {order['order_code']}.")

    # =================================================================
    #   KHỐI ĐẶT LẠI ĐƠN CŨ
    # =================================================================
    def _handle_reorder(self, order: dict[str, Any]) -> None:
        items = json.loads(order["items_json"])   # Lấy lại danh sách món của đơn cũ
        self.on_reorder(items)                     # Báo cửa sổ chính thêm vào giỏ


# #####################################################################
#   TRANG 4: HỒ SƠ CÁ NHÂN & ĐỊA CHỈ
# #####################################################################
class ProfilePage(QWidget):
    """Trang Hồ sơ: sửa thông tin cá nhân, chọn/thêm địa chỉ, đăng xuất."""

    def __init__(   # Hàm khởi tạo: chạy 1 lần khi trang Hồ sơ được tạo
        self,
        db: SnackVibeDB,
        user: dict[str, Any],
        on_profile_updated: Callable[[dict[str, Any]], None],   # Báo khi lưu hồ sơ
        on_address_changed: Callable[[str], None],              # Báo khi đổi địa chỉ
        on_logout: Callable[[], None],                          # Báo khi bấm đăng xuất
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        uic.loadUi(str(Path(__file__).resolve().parent / "profile_page.ui"), self)
        self.db = db
        self.user = user
        self.on_profile_updated = on_profile_updated
        self.on_address_changed = on_address_changed
        self.on_logout = on_logout
        # Nhóm các nút chọn địa chỉ: tại 1 thời điểm chỉ chọn được 1 địa chỉ
        self._address_group = QButtonGroup(self)

        self.btn_save_profile.clicked.connect(self._save_profile)   # Nút "Lưu thông tin"
        self.btn_add_address.clicked.connect(self._add_address)     # Nút "Thêm địa chỉ"
        self.btn_logout.clicked.connect(self.on_logout)             # Nút "Đăng xuất"

        self.load_user(user)

    def load_user(self, user: dict[str, Any]) -> None:
        """Điền thông tin người dùng vào các ô trên màn hình."""
        self.user = user
        self.lbl_user_name.setText(user["fullname"])
        self.lbl_membership_badge.setText(user["tier"])
        self.lbl_points_counter.setText(f"{user['points']:,}".replace(",", ".") + " điểm thưởng")
        self.input_fullname.setText(user["fullname"])
        self.input_phone.setText(user["phone"])
        self.input_email.setText(user["email"] or "")   # "or ''" phòng khi email trống
        self.input_dob.setText(user["dob"] or "")
        self._reload_addresses()

    # =================================================================
    #   KHỐI VẼ DANH SÁCH ĐỊA CHỈ (các nút tròn để chọn)
    # =================================================================
    def _reload_addresses(self) -> None:
        # Bước 1: Xoá các nút địa chỉ đã tạo từ lần trước
        # Remove existing radio buttons in saved_addresses_layout (keep add_address_row at end)
        for btn in list(self._address_group.buttons()):
            self._address_group.removeButton(btn)
            self.saved_addresses_layout.removeWidget(btn)
            btn.deleteLater()

        # Bước 2: Xoá 2 nút địa chỉ mẫu có sẵn trong file .ui (chỉ để xem trước giao diện)
        for static_rb in (getattr(self, "rb_addr_home", None), getattr(self, "rb_addr_school", None)):
            if static_rb is not None:   # NẾU nút mẫu còn tồn tại → gỡ ra và xoá
                self.saved_addresses_layout.removeWidget(static_rb)
                static_rb.deleteLater()
        if hasattr(self, "rb_addr_home"):   # NẾU còn biến rb_addr_home → xoá biến đó
            delattr(self, "rb_addr_home")
        if hasattr(self, "rb_addr_school"):   # NẾU còn biến rb_addr_school → xoá biến đó
            delattr(self, "rb_addr_school")

        # Bước 3: Tạo nút mới cho từng địa chỉ lấy từ database
        addresses = self.db.get_addresses(self.user["id"])
        for idx, addr in enumerate(addresses):   # LẶP qua từng địa chỉ → tạo 1 nút tròn
            rb = QRadioButton(addr["label"])
            rb.setProperty("addrRadio", True)          # Để file .ui tô đúng kiểu
            rb.setChecked(bool(addr["is_default"]))    # Địa chỉ mặc định thì được chọn sẵn
            # Khi nút này được chọn (checked = True) → gọi _select_address
            rb.toggled.connect(
                lambda checked, a=addr: self._select_address(a) if checked else None
            )
            self._address_group.addButton(rb, addr["id"])
            self.saved_addresses_layout.insertWidget(idx, rb)

    def _select_address(self, addr: dict[str, Any]) -> None:
        """Chọn 1 địa chỉ → lưu làm mặc định → báo cửa sổ chính."""
        self.db.set_default_address(self.user["id"], addr["id"])
        self.on_address_changed(addr["label"])

    # =================================================================
    #   KHỐI LƯU THÔNG TIN CÁ NHÂN
    # =================================================================
    def _save_profile(self) -> None:
        updated = self.db.update_user_profile(
            self.user["id"],
            self.input_fullname.text(),
            self.input_phone.text(),
            self.input_email.text(),
            self.input_dob.text(),
        )
        if updated:   # NẾU lưu thành công (có thông tin mới trả về)...
            self.load_user(updated)            # Hiện lại thông tin mới
            self.on_profile_updated(updated)   # Báo cửa sổ chính đổi tên hiển thị
            QMessageBox.information(self, "Đã lưu", "Thông tin cá nhân đã được cập nhật.")

    # =================================================================
    #   KHỐI THÊM ĐỊA CHỈ MỚI
    # =================================================================
    def _add_address(self) -> None:
        text, ok = QInputDialog.getText(
            self,
            "Thêm địa chỉ giao hàng",
            "Nhập tên gợi nhớ và địa chỉ (vd: Ký túc xá: 45 Bạch Liêu):",
        )
        if ok and text.strip():   # NẾU bấm OK và có gõ địa chỉ...
            new_addr = self.db.add_address(self.user["id"], text.strip())   # Lưu vào database
            self._reload_addresses()                                       # Vẽ lại danh sách
            self.on_address_changed(new_addr["label"])                     # Báo cửa sổ chính
