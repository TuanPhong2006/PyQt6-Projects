"""
=====================================================================
 FILE test_sontung.py  —  CHƯƠNG TRÌNH TỰ KIỂM TRA (TEST)
=====================================================================
File này KHÔNG phải là app. Nó tự động "bấm thử" các chức năng
và kiểm tra kết quả có đúng như mong đợi không.

Cách chạy:   python test_sontung.py
Nếu mọi thứ đúng sẽ in ra: ALL SNACKVIBE PYQT6 + SQLITE TESTS PASSED!

Từ khoá quan trọng:  assert <điều kiện>
  → "Tôi khẳng định điều kiện này ĐÚNG". Nếu sai, chương trình dừng
    và báo lỗi ngay tại dòng đó, giúp ta biết chức năng nào bị hỏng.

Test dùng 1 database TẠM (tự xoá sau khi chạy) nên không làm
ảnh hưởng tới dữ liệu thật trong sontung.db.
=====================================================================
"""

from __future__ import annotations

import os
import sys
import tempfile    # Tạo thư mục tạm, tự xoá sau khi dùng
from pathlib import Path

# "offscreen" = chạy giao diện ngầm, KHÔNG hiện cửa sổ lên màn hình
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:   # Thêm thư mục code vào danh sách tìm kiếm của Python
    sys.path.insert(0, str(APP_DIR))

from PyQt6 import uic
from PyQt6.QtWidgets import QApplication, QWidget

from app import LoginWindow, SnackVibeMainWindow
from database import SnackVibeDB
from dialogs import ProductDetailDialog


# =====================================================================
#   TEST 1: Tất cả file giao diện .ui đều mở được
# =====================================================================
def test_all_ui_files_load(qt_app: QApplication) -> None:
    ui_files = sorted(p.name for p in APP_DIR.glob("*.ui"))   # Tìm mọi file .ui
    assert ui_files, "No .ui files found"
    for name in ui_files:   # LẶP qua từng file .ui → thử mở
        widget = uic.loadUi(str(APP_DIR / name))
        assert isinstance(widget, QWidget), f"Failed to load {name}"
        widget.close()


# =====================================================================
#   TEST 2: Kiểm tra toàn bộ luồng sử dụng app từ đầu đến cuối
# =====================================================================
def test_database_and_app_flow(qt_app: QApplication) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:   # Tạo thư mục tạm, chạy xong tự xoá
        db = SnackVibeDB(Path(tmpdir) / "test_sontung.db")   # Database tạm

        # 1. Auth & Registration  — KIỂM TRA ĐĂNG NHẬP & ĐĂNG KÝ
        assert db.authenticate("0912345678", "wrong") is None       # Sai mật khẩu → không vào được
        demo_user = db.authenticate("0912345678", "123456")         # Đúng mật khẩu → vào được
        assert demo_user is not None
        assert demo_user["fullname"] == "Sơn Tùng"

        ok, _, new_user = db.register_user("Tester Snack", "0988777666", "abcd1234")   # Đăng ký mới
        assert ok and new_user is not None
        assert db.authenticate("0988777666", "abcd1234") is not None                  # Đăng nhập bằng tk mới

        # 2. LoginWindow tab switching  — KIỂM TRA CHUYỂN TAB Đăng nhập ↔ Đăng ký
        login_win = LoginWindow(db)
        assert login_win.auth_stack.currentIndex() == 0
        login_win.btn_tab_register.click()          # Giả lập bấm nút
        assert login_win.auth_stack.currentIndex() == 1
        login_win.btn_tab_login.click()
        assert login_win.auth_stack.currentIndex() == 0
        login_win.close()

        # 3. Main Dashboard + embedded pages + navigation  — KIỂM TRA MENU CHUYỂN TRANG
        dash = SnackVibeMainWindow(db, demo_user)
        assert dash.stackedWidget.currentIndex() == 0
        for idx, btn in enumerate(   # LẶP qua 5 nút menu và bấm thử từng nút
            [
                dash.btn_nav_home,
                dash.btn_nav_deals,
                dash.btn_nav_orders,
                dash.btn_nav_history,
                dash.btn_nav_settings,
            ]
        ):
            btn.click()
            assert dash.stackedWidget.currentIndex() == idx   # Bấm nút thứ idx → hiện trang thứ idx

        # 4. Product filtering & search  — KIỂM TRA LỌC DANH MỤC & TÌM KIẾM
        dash.btn_nav_home.click()
        dash.btn_cat_trasua.click()
        assert dash.grid_products.count() >= 2
        dash.btn_cat_all.click()
        dash.input_search.setText("Gà Rán")
        assert len(db.list_products("Tất cả", "Gà Rán")) >= 1
        dash.input_search.clear()

        # 5. ProductDetailDialog pricing & cart addition  — KIỂM TRA TÍNH GIÁ & THÊM VÀO GIỎ
        product = db.list_products()[2]  # Gà Rán Sốt Cay Phô Mai (35.000đ)
        dlg = ProductDetailDialog(product, dash)
        dlg.rb_size_m.setChecked(True)  # +10.000đ
        dlg.cb_cheese.setChecked(True)  # +8.000đ
        dlg.btn_plus.click()            # qty = 2
        assert dlg.compute_unit_price() == 53000          # 35.000 + 10.000 + 8.000
        assert "106.000đ" in dlg.btn_confirm_add.text()   # 53.000 × 2
        dlg._confirm_selection()
        assert dlg.result_item is not None
        dash._add_item_to_cart(dlg.result_item)
        # Giỏ có sẵn 3 món mẫu (35k + 32k + 28k = 95k) + 106k = 201k
        assert dash.lbl_total_val.text() == "201.000đ"

        # 6. Voucher discount calculation  — KIỂM TRA MÃ GIẢM GIÁ
        dash.input_voucher.setText("GIAM30K")
        voucher = db.get_voucher_by_code("GIAM30K")
        assert voucher is not None
        dash.active_voucher = voucher
        dash._render_cart()
        assert dash.lbl_total_val.text() == "171.000đ"    # 201.000 − 30.000

        # 7. Order creation -> switches to tracking page & saves to history
        #    — KIỂM TRA ĐẶT ĐƠN: chuyển sang trang theo dõi, giỏ trống, có thêm 1 đơn
        initial_orders = len(db.list_orders(demo_user["id"]))
        dash._place_order()
        assert dash.stackedWidget.currentIndex() == 2
        assert len(dash.cart_items) == 0
        assert len(db.list_orders(demo_user["id"])) == initial_orders + 1
        dash.tracking_page.sim_timer.stop()

        # 8. Profile & address update + Deals + History reorder
        #    — KIỂM TRA THÊM ĐỊA CHỈ, LƯU VOUCHER, LỌC LỊCH SỬ
        new_addr = db.add_address(demo_user["id"], "Ký túc xá: 45 Bạch Liêu")
        dash.profile_page._reload_addresses()
        dash._on_address_changed(new_addr["label"])
        assert "45 Bạch Liêu" in dash.btn_address.text()

        dash.btn_nav_deals.click()
        ok_save, _ = db.save_voucher_code("VIBE99")
        assert ok_save
        dash.deals_page.refresh()
        assert db.get_voucher_by_code("VIBE99") is not None

        dash.btn_nav_history.click()
        past_orders = db.list_orders(demo_user["id"])
        assert len(past_orders) >= 2
        dash.history_page.combo_status_filter.setCurrentText("Hoàn thành")
        assert all(o["status"] == "Hoàn thành" for o in db.list_orders(demo_user["id"], "Hoàn thành"))

        dash.close()
        db.close()


# Chạy trực tiếp "python test_sontung.py" thì chạy lần lượt 2 bài test
if __name__ == "__main__":
    app = QApplication(sys.argv)
    test_all_ui_files_load(app)
    test_database_and_app_flow(app)
    print("ALL SNACKVIBE PYQT6 + SQLITE TESTS PASSED!")
