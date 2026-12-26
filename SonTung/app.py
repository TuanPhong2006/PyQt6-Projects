"""
=====================================================================
 FILE app.py  —  CỬA SỔ ĐĂNG NHẬP/ĐĂNG KÝ  +  CỬA SỔ CHÍNH
=====================================================================
File này có 2 "lớp" (class) lớn:

  1) LoginWindow          → Cửa sổ ĐĂNG NHẬP và ĐĂNG KÝ  (giao diện: login.ui)
        - _handle_login()     : KHỐI ĐĂNG NHẬP
        - _handle_register()  : KHỐI ĐĂNG KÝ
        - _handle_logout()    : KHỐI ĐĂNG XUẤT (quay về màn đăng nhập)

  2) SnackVibeMainWindow  → Cửa sổ CHÍNH 3 cột (giao diện: sontung_desktop.ui)
        Cột trái  : menu điều hướng (Trang chủ, Ưu đãi, Đơn hàng, Lịch sử, Cài đặt)
        Cột giữa  : danh sách món ăn, ô tìm kiếm, nút chọn danh mục
        Cột phải  : GIỎ HÀNG, ô nhập mã giảm giá, nút ĐẶT ĐƠN
        - _render_products()          : KHỐI HIỂN THỊ DANH SÁCH MÓN
        - _add_item_to_cart()         : KHỐI THÊM MÓN VÀO GIỎ
        - _render_cart()              : KHỐI TÍNH TIỀN & HIỂN THỊ GIỎ HÀNG
        - _apply_voucher_from_input() : KHỐI ÁP DỤNG MÃ GIẢM GIÁ
        - _place_order()              : KHỐI ĐẶT ĐƠN HÀNG

Ghi chú: Tên các nút như btn_login, input_username... được đặt trong file .ui
(Qt Designer). Lệnh uic.loadUi(...) sẽ biến chúng thành self.btn_login, self.input_username...

Từ khoá hay gặp:
  self      = "chính cửa sổ này" (dùng để lấy nút, biến của cửa sổ)
  return    = kết thúc hàm ngay tại đó, không chạy các dòng phía dưới nữa
  lambda    = một hàm ngắn viết trên 1 dòng, thường dùng khi gắn nút bấm
=====================================================================
"""

from __future__ import annotations   # Cho phép viết kiểu dữ liệu kiểu mới (vd "dict | None")

from pathlib import Path              # Xử lý đường dẫn file
from typing import Any                # "Any" = kiểu gì cũng được

from PyQt6 import uic                       # uic: dùng để nạp file giao diện .ui
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QMainWindow,     # Loại cửa sổ chính (có thể có menu, thanh trạng thái)
    QMessageBox,     # Hộp thông báo nhỏ bật lên (báo lỗi, báo thành công)
    QSizePolicy,     # Quy định thành phần được co giãn thế nào
    QSpacerItem,     # "Khoảng trống" dùng để đẩy các thành phần lên trên cho gọn
    QVBoxLayout,     # Bố cục xếp các thành phần theo chiều dọc
    QWidget,         # Thành phần giao diện cơ bản
)

from database import SnackItem, SnackVibeDB, VoucherItem, format_vnd          # Từ file database.py
from dialogs import ProductDetailDialog                                        # Từ file dialogs.py
from pages import DealsPage, HistoryPage, OrderTrackingPage, ProfilePage      # Từ file pages.py
from widgets import build_cart_item_card, build_product_card, clear_layout    # Từ file widgets.py


# =====================================================================
#   HÀM PHỤ: RÚT GỌN ĐỊA CHỈ
# =====================================================================
def _short_address(label: str) -> str:
    """Rút gọn địa chỉ để hiện trên thanh trên cùng.

    Ví dụ: "Nhà riêng: 123 Lê Duẩn, TP. Vinh"  →  "123 Lê Duẩn, TP. Vinh"
    (bỏ phần tên gợi nhớ đứng trước dấu hai chấm)
    """
    # Nếu có dấu ":" → cắt làm 2 phần, lấy phần SAU dấu ":" và bỏ dấu cách thừa
    # Nếu không có dấu ":" → giữ nguyên địa chỉ
    return label.split(":", 1)[1].strip() if ":" in label else label


# #####################################################################
#   PHẦN 1: CỬA SỔ ĐĂNG NHẬP / ĐĂNG KÝ
# #####################################################################
class LoginWindow(QWidget):
    """Cửa sổ đăng nhập & đăng ký, giao diện lấy từ file login.ui."""

    # =================================================================
    #   KHỐI KHỞI TẠO CỬA SỔ ĐĂNG NHẬP
    # =================================================================
    def __init__(self, db: SnackVibeDB) -> None:
        """Hàm khởi tạo: chạy 1 lần khi cửa sổ đăng nhập được tạo ra."""
        super().__init__()   # Gọi hàm khởi tạo của lớp cha (QWidget) — bắt buộc
        # Nạp giao diện từ file login.ui vào cửa sổ này
        uic.loadUi(str(Path(__file__).resolve().parent / "login.ui"), self)
        self.db = db                                        # Giữ lại cơ sở dữ liệu để dùng
        self.main_window: SnackVibeMainWindow | None = None  # Cửa sổ chính (chưa mở nên = None)

        # Điền sẵn tài khoản demo cho tiện thử nghiệm
        self.input_username.setText("0912345678")   # Ô tài khoản
        self.input_password.setText("123456")       # Ô mật khẩu

        # ----- GẮN NÚT BẤM VỚI HÀM XỬ LÝ -----
        # Cú pháp: nút.clicked.connect(hàm)  → khi bấm nút thì gọi hàm đó.
        # auth_stack là "chồng trang": trang 0 = form Đăng nhập, trang 1 = form Đăng ký
        self.btn_tab_login.clicked.connect(lambda: self.auth_stack.setCurrentIndex(0))     # Tab Đăng nhập
        self.btn_tab_register.clicked.connect(lambda: self.auth_stack.setCurrentIndex(1))  # Tab Đăng ký
        self.btn_login.clicked.connect(self._handle_login)        # Nút "Đăng nhập"
        self.btn_register.clicked.connect(self._handle_register)  # Nút "Đăng ký"
        # Nút "Quên mật khẩu": chỉ hiện thông báo tài khoản demo
        self.btn_forgot_password.clicked.connect(
            lambda: QMessageBox.information(
                self,                                                     # Cửa sổ cha
                "Khôi phục mật khẩu",                                     # Tiêu đề hộp thông báo
                "Tài khoản demo:\n• SĐT: 0912345678\n• Mật khẩu: 123456",  # Nội dung (\n = xuống dòng)
            )
        )
        # Bấm phím Enter trong ô mật khẩu cũng sẽ đăng nhập luôn
        self.input_password.returnPressed.connect(self._handle_login)

    # =================================================================
    #   KHỐI ĐĂNG NHẬP
    # =================================================================
    def _handle_login(self) -> None:
        """Chạy khi bấm nút Đăng nhập."""
        # Lấy chữ người dùng gõ vào 2 ô, nhờ database kiểm tra có đúng không.
        # Nếu đúng → trả về thông tin người dùng; sai → trả về None.
        user = self.db.authenticate(self.input_username.text(), self.input_password.text())
        if not user:   # NẾU sai tài khoản hoặc mật khẩu (user là None)...
            QMessageBox.warning(   # ...hiện hộp cảnh báo màu vàng
                self,
                "Đăng nhập thất bại",
                "Email/SĐT hoặc mật khẩu chưa đúng.\nThử demo: 0912345678 / 123456",
            )
            return     # ...và DỪNG hàm, không mở cửa sổ chính
        # Tới được đây nghĩa là đăng nhập ĐÚNG → mở cửa sổ chính
        self._open_dashboard(user)

    # =================================================================
    #   KHỐI ĐĂNG KÝ TÀI KHOẢN MỚI
    # =================================================================
    def _handle_register(self) -> None:
        """Chạy khi bấm nút Đăng ký."""
        # Bước 1: Lấy 2 lần nhập mật khẩu
        pw = self.input_reg_password.text()                  # Mật khẩu
        confirm = self.input_reg_confirm_password.text()     # Nhập lại mật khẩu
        if pw != confirm:   # NẾU 2 lần nhập KHÁC nhau (!= nghĩa là "khác")...
            QMessageBox.warning(self, "Lỗi đăng ký", "Mật khẩu xác nhận không khớp.")   # ...báo lỗi
            return          # ...và dừng lại

        # Bước 2: Nhờ database tạo tài khoản. Hàm trả về 3 thứ:
        #   ok   : True/False  (thành công hay không)
        #   msg  : câu thông báo
        #   user : thông tin người dùng mới (nếu thành công)
        ok, msg, user = self.db.register_user(
            self.input_reg_fullname.text(),   # Họ tên
            self.input_reg_phone.text(),      # Số điện thoại
            pw,                               # Mật khẩu
        )
        if not ok or user is None:   # NẾU tạo tài khoản thất bại (vd SĐT đã có người dùng)...
            QMessageBox.warning(self, "Lỗi đăng ký", msg)   # ...hiện lý do lỗi
            return                   # ...và dừng lại

        # Bước 3: Thành công → chào mừng và vào thẳng cửa sổ chính
        QMessageBox.information(self, "Chào mừng đến SnackVibe!", msg)
        self._open_dashboard(user)

    # =================================================================
    #   KHỐI MỞ CỬA SỔ CHÍNH (sau khi đăng nhập/đăng ký thành công)
    # =================================================================
    def _open_dashboard(self, user: dict[str, Any]) -> None:
        # Tạo cửa sổ chính, đưa kèm hàm _handle_logout để khi bấm Đăng xuất thì gọi lại
        self.main_window = SnackVibeMainWindow(self.db, user, on_logout_cb=self._handle_logout)
        self.main_window.show()   # Hiện cửa sổ chính
        self.hide()               # Ẩn cửa sổ đăng nhập

    # =================================================================
    #   KHỐI ĐĂNG XUẤT
    # =================================================================
    def _handle_logout(self) -> None:
        """Đóng cửa sổ chính và hiện lại cửa sổ đăng nhập."""
        if self.main_window is not None:   # NẾU cửa sổ chính đang mở...
            self.main_window.close()       # ...thì đóng nó
            self.main_window = None        # ...và quên nó đi
        self.show()                        # Hiện lại cửa sổ đăng nhập


# #####################################################################
#   PHẦN 2: CỬA SỔ CHÍNH (3 CỘT)
# #####################################################################
class SnackVibeMainWindow(QMainWindow):
    """Cửa sổ chính 3 cột, giao diện lấy từ file sontung_desktop.ui."""

    # Bảng tra: tên nút danh mục (trong file .ui)  →  tên danh mục trong database
    CATEGORY_MAP = {
        "btn_cat_all": "Tất cả",
        "btn_cat_trasua": "Trà sữa",
        "btn_cat_banhtrang": "Bánh tráng",
        "btn_cat_garan": "Gà rán",
        "btn_cat_xienque": "Xiên que",
        "btn_cat_dongot": "Đồ ngọt",
    }

    # =================================================================
    #   KHỐI KHỞI TẠO CỬA SỔ CHÍNH
    # =================================================================
    def __init__(  # Hàm khởi tạo: chạy 1 lần khi cửa sổ chính được tạo
        self,
        db: SnackVibeDB,
        user: dict[str, Any],          # Thông tin người đang đăng nhập
        on_logout_cb: Any = None,      # Hàm sẽ gọi khi bấm Đăng xuất
    ) -> None:
        super().__init__()   # Gọi hàm khởi tạo của lớp cha (QMainWindow)
        # Nạp giao diện từ file sontung_desktop.ui
        uic.loadUi(str(Path(__file__).resolve().parent / "sontung_desktop.ui"), self)
        self.db = db                      # Giữ lại database
        self.user = user                  # Giữ lại thông tin người dùng
        self.on_logout_cb = on_logout_cb  # Giữ lại hàm đăng xuất

        # ----- CÁC BIẾN GHI NHỚ TRẠNG THÁI -----
        self.current_category = "Tất cả"                  # Danh mục món đang chọn
        self.active_voucher: VoucherItem | None = None    # Mã giảm giá đang áp dụng (chưa có = None)

        # GIỎ HÀNG: là một danh sách (list), mỗi món là một từ điển (dict) gồm:
        #   product_id : mã món      name : tên món      emoji : hình minh hoạ
        #   note       : ghi chú (size, độ cay...)       unit_price : giá 1 phần
        #   qty        : số lượng
        # Ở đây cho sẵn 3 món mẫu để giỏ hàng không bị trống khi mới mở.
        self.cart_items: list[dict[str, Any]] = [
            {   # Món mẫu 1
                "product_id": 1,
                "name": "Bánh Tráng Trộn Đặc Biệt",
                "emoji": "🥙",
                "note": "Size Vừa • Cay vừa",
                "unit_price": 35000,
                "qty": 1,
            },
            {   # Món mẫu 2
                "product_id": 2,
                "name": "Trà Sữa Đường Đen",
                "emoji": "🧋",
                "note": "50% đường • Trân châu trắng",
                "unit_price": 32000,
                "qty": 1,
            },
            {   # Món mẫu 3
                "product_id": 4,
                "name": "Xiên Que Thập Cẩm",
                "emoji": "🍢",
                "note": "Sốt me cay • Nóng giòn",
                "unit_price": 28000,
                "qty": 1,
            },
        ]

        # ----- CÁC BƯỚC CHUẨN BỊ CỬA SỔ -----
        self._embed_subpages()    # 1. Gắn 4 trang phụ (Ưu đãi, Đơn hàng, Lịch sử, Hồ sơ)
        self._connect_signals()   # 2. Gắn các nút bấm với hàm xử lý
        self._sync_user_header()  # 3. Hiện tên, điểm thưởng, địa chỉ của người dùng
        self._render_products()   # 4. Vẽ danh sách món ăn
        self._render_cart()       # 5. Vẽ giỏ hàng và tính tiền

    # =================================================================
    #   KHỐI GẮN 4 TRANG PHỤ VÀO CỬA SỔ CHÍNH
    # =================================================================
    def _embed_subpages(self) -> None:
        """Tạo 4 trang phụ (code ở file pages.py) rồi đặt chúng vào đúng chỗ."""
        # Mỗi trang được đưa kèm một hàm "gọi ngược" (callback) để báo lại cho cửa sổ chính.
        # Ví dụ: ở trang Ưu đãi bấm "Dùng ngay" → gọi _apply_voucher_from_deals.
        self.deals_page = DealsPage(self.db, self._apply_voucher_from_deals, self)       # Trang Ưu đãi
        self.tracking_page = OrderTrackingPage(self.db, self._on_tracking_completed, self)  # Trang Theo dõi đơn
        self.history_page = HistoryPage(self.db, self.user["id"], self._reorder_items, self)  # Trang Lịch sử
        self.profile_page = ProfilePage(                                                  # Trang Hồ sơ
            self.db,
            self.user,
            on_profile_updated=self._on_profile_updated,   # Gọi khi lưu hồ sơ
            on_address_changed=self._on_address_changed,   # Gọi khi đổi địa chỉ
            on_logout=self._handle_logout,                 # Gọi khi bấm đăng xuất
            parent=self,
        )

        # Đặt từng trang vào ô tương ứng trong stackedWidget (chồng trang)
        self._mount_into_page(self.page_deals, self.deals_page)        # Ô số 1
        self._mount_into_page(self.page_orders, self.tracking_page)    # Ô số 2
        self._mount_into_page(self.page_history, self.history_page)    # Ô số 3
        self._mount_into_page(self.page_settings, self.profile_page)   # Ô số 4

    @staticmethod  # Hàm "tĩnh": không cần dùng self
    def _mount_into_page(container: QWidget, child: QWidget) -> None:
        """Xoá nội dung cũ trong 'container' rồi đặt 'child' vào thay thế."""
        layout = container.layout()          # Lấy bố cục hiện có của ô chứa
        if layout is None:                   # NẾU ô chứa chưa có bố cục...
            layout = QVBoxLayout(container)  # ...thì tạo mới một bố cục dọc
        clear_layout(layout)                 # Xoá hết nội dung cũ
        layout.setContentsMargins(0, 0, 0, 0)  # Bỏ lề cho trang phụ phủ kín
        layout.addWidget(child)              # Đặt trang phụ vào

    # =================================================================
    #   KHỐI GẮN CÁC NÚT BẤM VỚI HÀM XỬ LÝ
    # =================================================================
    def _connect_signals(self) -> None:
        # --- Menu bên trái: mỗi nút ứng với 1 số thứ tự trang ---
        # 0 = Trang chủ, 1 = Ưu đãi, 2 = Đơn hàng, 3 = Lịch sử, 4 = Cài đặt/Hồ sơ
        nav_buttons = [
            (self.btn_nav_home, 0),
            (self.btn_nav_deals, 1),
            (self.btn_nav_orders, 2),
            (self.btn_nav_history, 3),
            (self.btn_nav_settings, 4),
        ]
        for btn, page_idx in nav_buttons:   # LẶP qua từng cặp (nút, số trang)...
            # ...gắn nút đó với việc chuyển sang trang tương ứng.
            # Ghi chú: "idx=page_idx" giúp mỗi nút nhớ đúng số trang của riêng nó
            btn.clicked.connect(lambda _c, idx=page_idx: self._switch_page(idx))

        # --- Các nút danh mục món (Trà sữa, Gà rán...) ---
        for btn_name, cat_name in self.CATEGORY_MAP.items():   # LẶP qua bảng tra danh mục
            btn = getattr(self, btn_name)   # Lấy nút theo tên, ví dụ self.btn_cat_trasua
            btn.clicked.connect(lambda _c, cat=cat_name: self._select_category(cat))   # Bấm → chọn danh mục

        # --- Ô tìm kiếm: mỗi lần gõ chữ thì vẽ lại danh sách món ---
        self.input_search.textChanged.connect(lambda _t: self._render_products())
        # --- Nút địa chỉ trên cùng: bấm thì chuyển sang trang Hồ sơ (trang 4) ---
        self.btn_address.clicked.connect(lambda: self._switch_page(4))
        # --- Nút chuông thông báo ---
        self.btn_notif.clicked.connect(
            lambda: QMessageBox.information(
                self,
                "Thông báo SnackVibe",
                "• Đơn #SV202688 đang được giao tới bạn!\n• Mã SNACK50 giảm tới 50% vẫn đang hiệu lực.",
            )
        )
        # --- Nút "Nhận ngay" trên banner khuyến mãi ---
        self.btn_hero_claim.clicked.connect(self._claim_hero_promo)

        # --- Các nút trong giỏ hàng ---
        self.btn_clear_cart.clicked.connect(self._clear_cart)                  # Xoá hết giỏ
        self.btn_apply_voucher.clicked.connect(self._apply_voucher_from_input)  # Áp mã giảm giá
        self.btn_checkout.clicked.connect(self._place_order)                   # Đặt đơn

    # =================================================================
    #   KHỐI CHUYỂN TRANG (khi bấm menu bên trái)
    # =================================================================
    def _switch_page(self, index: int) -> None:
        self.stackedWidget.setCurrentIndex(index)   # Hiện trang số "index"
        # Bảng tra: số trang → nút menu tương ứng
        nav_map = {
            0: self.btn_nav_home,
            1: self.btn_nav_deals,
            2: self.btn_nav_orders,
            3: self.btn_nav_history,
            4: self.btn_nav_settings,
        }
        if index in nav_map:                  # NẾU số trang có trong bảng tra...
            nav_map[index].setChecked(True)   # ...làm sáng nút menu tương ứng
        # Một số trang cần tải lại dữ liệu mới nhất mỗi khi mở
        if index == 1:                        # NẾU mở trang Ưu đãi...
            self.deals_page.refresh()         # ...tải lại danh sách voucher
        elif index == 3:                      # CÒN NẾU mở trang Lịch sử...
            self.history_page.refresh()       # ...tải lại danh sách đơn cũ

    # =================================================================
    #   KHỐI HIỆN THÔNG TIN NGƯỜI DÙNG (tên, điểm, địa chỉ mặc định)
    # =================================================================
    def _sync_user_header(self) -> None:
        self.lbl_user_name.setText(self.user["fullname"])          # Hiện họ tên
        pts = f"{self.user['points']:,}".replace(",", ".")         # Định dạng điểm: 1250 → "1.250"
        self.lbl_user_tier.setText(f"Member • {pts} điểm")         # Hiện số điểm

        addresses = self.db.get_addresses(self.user["id"])         # Lấy mọi địa chỉ của người dùng
        # Tìm địa chỉ đang là mặc định (is_default = 1); không có thì dùng địa chỉ dự phòng
        default_addr = next((a["label"] for a in addresses if a["is_default"]), "123 Lê Duẩn, TP. Vinh")
        self.btn_address.setText(f"📍 Giao tới: {_short_address(default_addr)} ▾")   # Hiện lên nút địa chỉ

    # =================================================================
    #   KHỐI CHỌN DANH MỤC
    # =================================================================
    def _select_category(self, category: str) -> None:
        """Bấm 1 nút danh mục → ghi nhớ danh mục đó → vẽ lại danh sách món."""
        self.current_category = category   # Ghi nhớ danh mục vừa chọn
        self._render_products()             # Vẽ lại danh sách món

    # =================================================================
    #   KHỐI HIỂN THỊ DANH SÁCH MÓN (lưới 3 cột)
    # =================================================================
    def _render_products(self) -> None:
        """Vẽ lưới các thẻ món ăn (mỗi hàng 3 món)."""
        clear_layout(self.grid_products)   # Xoá các thẻ cũ
        # Lấy danh sách món từ database, lọc theo danh mục và chữ trong ô tìm kiếm
        items = self.db.list_products(self.current_category, self.input_search.text())
        for idx, item in enumerate(items):   # LẶP qua từng món (idx = số thứ tự 0, 1, 2...)
            card = build_product_card(item, self._open_product_dialog)   # Tạo 1 thẻ món
            # Vị trí trong lưới: hàng = idx // 3 (chia lấy phần nguyên), cột = idx % 3 (chia lấy dư)
            # Ví dụ món thứ 4 (idx=4) → hàng 1, cột 1
            self.grid_products.addWidget(card, idx // 3, idx % 3)

        # Thêm khoảng trống ở cuối để các thẻ dồn lên trên, không bị kéo giãn
        row_end = (len(items) + 2) // 3   # Tính số hàng đã dùng (làm tròn lên)
        self.grid_products.addItem(
            QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding),
            row_end,   # Đặt khoảng trống ở hàng ngay sau hàng cuối
            0,         # Cột đầu tiên
        )

    # =================================================================
    #   KHỐI MỞ HỘP THOẠI CHỌN MÓN
    # =================================================================
    def _open_product_dialog(self, item: SnackItem) -> None:
        """Bấm vào 1 món → mở hộp thoại chọn size/topping (code ở dialogs.py)."""
        dlg = ProductDetailDialog(item, self)   # Tạo hộp thoại cho món này
        # dlg.exec() chờ người dùng đóng hộp thoại.
        if dlg.exec() and dlg.result_item:      # NẾU người dùng bấm "Thêm vào giỏ" (không bấm Huỷ)...
            self._add_item_to_cart(dlg.result_item)   # ...thì thêm món vào giỏ

    # =================================================================
    #   KHỐI THÊM MÓN VÀO GIỎ
    # =================================================================
    def _add_item_to_cart(self, new_item: dict[str, Any]) -> None:
        """Thêm 1 món vào giỏ.

        Nếu trong giỏ đã có ĐÚNG món đó (cùng món, cùng ghi chú, cùng giá)
        thì chỉ cộng thêm số lượng, không tạo dòng mới.
        """
        for existing in self.cart_items:   # LẶP qua từng món đang có trong giỏ
            if (                           # NẾU món này giống hệt món mới (cả 3 điều kiện)...
                existing["product_id"] == new_item["product_id"]   # cùng mã món
                and existing["note"] == new_item["note"]           # cùng ghi chú
                and existing["unit_price"] == new_item["unit_price"]   # cùng giá
            ):
                existing["qty"] += new_item["qty"]   # ...thì cộng dồn số lượng
                self._render_cart()                  # ...vẽ lại giỏ
                return                               # ...và dừng, không thêm dòng mới
        # Chạy hết vòng lặp mà không thấy món giống → thêm dòng mới (dict(...) để tạo bản sao)
        self.cart_items.append(dict(new_item))
        self._render_cart()   # Vẽ lại giỏ

    # =================================================================
    #   KHỐI ĐỔI SỐ LƯỢNG TRONG GIỎ (nút + / −)
    # =================================================================
    def _change_cart_qty(self, index: int, delta: int) -> None:
        """Bấm nút + hoặc − trong giỏ. delta = +1 hoặc -1."""
        if not (0 <= index < len(self.cart_items)):   # NẾU vị trí không hợp lệ (phòng lỗi)...
            return                                    # ...thì không làm gì cả
        self.cart_items[index]["qty"] += delta        # Cộng/trừ số lượng
        if self.cart_items[index]["qty"] <= 0:        # NẾU số lượng giảm về 0 (hoặc nhỏ hơn)...
            self.cart_items.pop(index)                # ...bỏ món đó khỏi giỏ
        self._render_cart()                           # Vẽ lại giỏ

    # =================================================================
    #   KHỐI XOÁ HẾT GIỎ HÀNG
    # =================================================================
    def _clear_cart(self) -> None:
        """Bấm nút Xoá giỏ hàng: xoá hết món và bỏ mã giảm giá."""
        self.cart_items.clear()      # Xoá hết món
        self.active_voucher = None   # Bỏ mã giảm giá
        self.input_voucher.clear()   # Xoá chữ trong ô nhập mã
        self._render_cart()          # Vẽ lại giỏ (giờ đã trống)

    # =================================================================
    #   KHỐI TÍNH TIỀN & VẼ GIỎ HÀNG
    # =================================================================
    def _render_cart(self) -> None:
        # --- Vẽ lại từng dòng món trong giỏ ---
        clear_layout(self.cart_items_layout)   # Xoá các dòng cũ
        for idx, item in enumerate(self.cart_items):   # LẶP qua từng món trong giỏ
            self.cart_items_layout.addWidget(build_cart_item_card(idx, item, self._change_cart_qty))   # Vẽ 1 dòng
        self.cart_items_layout.addItem(        # Khoảng trống cuối danh sách cho gọn
            QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        )

        # --- TÍNH TIỀN ---
        # Tạm tính = tổng (giá 1 phần × số lượng) của mọi món
        subtotal = sum(it["unit_price"] * it["qty"] for it in self.cart_items)
        # Tiền được giảm (do mã giảm giá) — cách tính nằm trong database.py
        discount = self.db.calculate_discount(self.active_voucher, subtotal)
        # Tổng phải trả = tạm tính − giảm giá (không cho âm, nhỏ nhất là 0)
        total = max(0, subtotal - discount)

        # --- Hiện các con số lên màn hình ---
        self.lbl_subtotal_val.setText(format_vnd(subtotal))   # Hiện tạm tính
        if discount > 0 and self.active_voucher is not None:  # NẾU đang được giảm giá...
            self.lbl_shipping_val.setText(f"Giảm {format_vnd(discount)} ({self.active_voucher.code})")   # ...hiện số tiền giảm
        else:                                                 # NGƯỢC LẠI (không giảm)...
            self.lbl_shipping_val.setText("Miễn phí")         # ...hiện "Miễn phí"
        self.lbl_total_val.setText(format_vnd(total))         # Hiện tổng cộng
        self.btn_checkout.setText(f"Đặt Đơn Ngay • {format_vnd(total)}")   # Ghi tổng tiền lên nút đặt đơn

    # =================================================================
    #   KHỐI MÃ GIẢM GIÁ TỪ BANNER
    # =================================================================
    def _claim_hero_promo(self) -> None:
        """Bấm nút trên banner → tự điền mã SNACK50 và áp dụng."""
        self.input_voucher.setText("SNACK50")   # Điền mã vào ô
        self._apply_voucher_from_input()        # Áp dụng như khi bấm nút "Áp dụng"

    # =================================================================
    #   KHỐI MÃ GIẢM GIÁ TỪ TRANG ƯU ĐÃI
    # =================================================================
    def _apply_voucher_from_deals(self, voucher: VoucherItem) -> None:
        """Được gọi khi bấm 'Dùng ngay' ở trang Ưu đãi."""
        self.input_voucher.setText(voucher.code)   # Điền mã vào ô
        self.active_voucher = voucher              # Ghi nhớ mã đang dùng
        self._render_cart()                        # Tính lại tiền
        self._switch_page(0)                       # Quay về trang chủ để thấy giỏ hàng
        subtotal = sum(it["unit_price"] * it["qty"] for it in self.cart_items)   # Tính tạm tính
        if subtotal < voucher.min_order:           # NẾU đơn chưa đủ tiền tối thiểu...
            QMessageBox.information(               # ...nhắc mua thêm bao nhiêu
                self,
                "Đã chọn mã giảm giá",
                f"Đã chọn mã {voucher.code}. Mua thêm {format_vnd(voucher.min_order - subtotal)} để đủ điều kiện áp dụng!",
            )

    # =================================================================
    #   KHỐI ÁP DỤNG MÃ GIẢM GIÁ (gõ mã rồi bấm "Áp dụng")
    # =================================================================
    def _apply_voucher_from_input(self) -> None:
        """Bấm nút 'Áp dụng' sau khi gõ mã vào ô voucher."""
        # Kiểm tra 1: có gõ mã chưa?
        code = self.input_voucher.text().strip()   # Lấy mã, bỏ dấu cách thừa
        if not code:                               # NẾU ô trống...
            QMessageBox.warning(self, "Voucher", "Vui lòng nhập mã giảm giá.")   # ...báo lỗi
            return                                 # ...và dừng
        # Kiểm tra 2: mã có tồn tại trong database không?
        voucher = self.db.get_voucher_by_code(code)
        if not voucher:                            # NẾU không tìm thấy mã...
            QMessageBox.warning(self, "Không tìm thấy mã", f"Mã '{code}' không tồn tại hoặc đã hết hạn.")
            return                                 # ...báo lỗi và dừng
        # Kiểm tra 3: đơn hàng đã đủ số tiền tối thiểu chưa?
        subtotal = sum(it["unit_price"] * it["qty"] for it in self.cart_items)
        if subtotal < voucher.min_order:           # NẾU chưa đủ tiền...
            QMessageBox.information(
                self,
                "Chưa đủ điều kiện",
                f"Mã {voucher.code} áp dụng cho đơn từ {format_vnd(voucher.min_order)}.",
            )
            return                                 # ...báo và dừng
        # Qua hết các kiểm tra → áp dụng mã, tính lại tiền và báo thành công
        self.active_voucher = voucher                         # Ghi nhớ mã
        self._render_cart()                                   # Tính lại tiền
        discount = self.db.calculate_discount(voucher, subtotal)   # Tính số tiền được giảm
        QMessageBox.information(                              # Báo thành công
            self,
            "Áp dụng thành công!",
            f"Đã áp dụng mã {voucher.code} — Giảm {format_vnd(discount)}.",
        )

    # =================================================================
    #   KHỐI ĐẶT ĐƠN HÀNG
    # =================================================================
    def _place_order(self) -> None:
        """Bấm nút 'Đặt Đơn Ngay'."""
        # Bước 1: Giỏ trống thì không cho đặt
        if not self.cart_items:   # NẾU giỏ hàng trống...
            QMessageBox.warning(self, "Giỏ hàng trống", "Hãy chọn ít nhất 1 món ăn vặt trước khi đặt đơn!")
            return                # ...báo lỗi và dừng

        # Bước 2: Tính tiền lần cuối, lấy địa chỉ giao và cách thanh toán
        subtotal = sum(it["unit_price"] * it["qty"] for it in self.cart_items)   # Tạm tính
        discount = self.db.calculate_discount(self.active_voucher, subtotal)     # Tiền giảm
        total = max(0, subtotal - discount)                                      # Tổng phải trả
        # Lấy địa chỉ từ chữ trên nút, bỏ phần "📍 Giao tới:" và "▾"
        address_text = self.btn_address.text().replace("📍 Giao tới:", "").replace("▾", "").strip()
        payment_method = self.combo_payment.currentText()   # Cách thanh toán, vd "Ví MoMo"

        # Bước 3: Lưu đơn hàng vào database (đồng thời cộng điểm thưởng)
        order = self.db.create_order(
            self.user["id"],     # Ai đặt
            self.cart_items,     # Đặt những món gì
            address_text,        # Giao tới đâu
            payment_method,      # Trả tiền bằng gì
            subtotal,            # Tạm tính
            discount,            # Giảm giá
            total,               # Tổng cộng
        )
        # Bước 4: Đọc lại thông tin người dùng để cập nhật số điểm mới
        self.user = self.db.get_user(self.user["id"]) or self.user   # "or self.user": phòng khi đọc lỗi thì giữ thông tin cũ
        self._sync_user_header()               # Cập nhật thanh thông tin bên trái
        self.profile_page.load_user(self.user)  # Cập nhật trang Hồ sơ

        # Bước 5: Làm trống giỏ hàng
        self.cart_items.clear()
        self.active_voucher = None
        self.input_voucher.clear()
        self._render_cart()

        # Bước 6: Bắt đầu theo dõi đơn và chuyển sang trang Đơn hàng (trang 2)
        self.tracking_page.start_tracking_order(order)   # Bật mô phỏng giao hàng
        self.history_page.refresh()                      # Cập nhật trang Lịch sử
        self._switch_page(2)                             # Chuyển sang trang Theo dõi đơn

    # =================================================================
    #   CÁC HÀM "GỌI NGƯỢC" TỪ TRANG PHỤ
    # =================================================================
    def _on_tracking_completed(self) -> None:
        """Trang Theo dõi báo đơn đã giao xong → tải lại trang Lịch sử."""
        self.history_page.refresh()

    def _reorder_items(self, items: list[dict[str, Any]]) -> None:
        """Bấm 'Đặt lại' ở trang Lịch sử → thêm các món của đơn cũ vào giỏ."""
        for item in items:                 # LẶP qua từng món của đơn cũ...
            self._add_item_to_cart(item)   # ...thêm vào giỏ
        self._switch_page(0)               # Quay về trang chủ
        QMessageBox.information(self, "Đã thêm lại vào giỏ", "Các món từ đơn cũ đã được thêm vào giỏ hàng!")

    def _on_profile_updated(self, updated_user: dict[str, Any]) -> None:
        """Trang Hồ sơ báo đã lưu thông tin mới → cập nhật tên hiển thị."""
        self.user = updated_user   # Ghi nhớ thông tin mới
        self._sync_user_header()   # Cập nhật thanh thông tin

    def _on_address_changed(self, address_label: str) -> None:
        """Trang Hồ sơ báo đã đổi địa chỉ → cập nhật nút địa chỉ trên cùng."""
        self.btn_address.setText(f"📍 Giao tới: {_short_address(address_label)} ▾")

    # =================================================================
    #   KHỐI ĐĂNG XUẤT (từ cửa sổ chính)
    # =================================================================
    def _handle_logout(self) -> None:
        """Bấm Đăng xuất ở trang Hồ sơ."""
        if self.on_logout_cb:     # NẾU có màn đăng nhập (chạy bình thường)...
            self.on_logout_cb()   # ...gọi hàm đăng xuất của LoginWindow (hiện lại màn đăng nhập)
        else:                     # NGƯỢC LẠI (chạy bằng --skip-login, không có màn đăng nhập)...
            self.close()          # ...thì đóng luôn cửa sổ
