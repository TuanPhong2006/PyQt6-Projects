"""
=====================================================================
 THEME.PY - TRANG TRÍ GIAO DIỆN PHONG CÁCH THỂ THAO + ICON (emoji)
=====================================================================
 Muốn đổi màu / đổi icon cho cả chương trình thì CHỈ CẦN SỬA FILE NÀY.

 Cách hoạt động (rất đơn giản):
   - Mỗi màn hình đã có sẵn CSS (QSS) trong file .ui.
   - Hàm ap_dung(man_hinh) THÊM đoạn CSS bên dưới vào cuối.
     Trong CSS, quy tắc viết SAU sẽ ĐÈ quy tắc viết trước
     -> giao diện đổi sang màu mới mà không phải sửa file .ui.
   - Đồng thời gắn thêm icon (emoji) vào đầu chữ của nút / tiêu đề.

 Mục lục:
   1. Bảng màu
   2. Icon (emoji) cho từng nút / tiêu đề
   3. Các hàm tạo kiểu nút
   4. Đoạn CSS trang trí chính
   5. Hàm ap_dung()
   6. Hình minh họa (ảnh trong thư mục assets/illustrations)
=====================================================================
"""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QWidget


# =====================================================================
# 1. BẢNG MÀU PHONG CÁCH THỂ THAO  (đổi mã màu ở đây là cả chương trình đổi theo)
#    Ý tưởng: giống sân vận động buổi tối
#      - Xanh navy đậm  = màu sân / bảng tỉ số
#      - Cam lửa        = năng lượng, tốc độ (màu chính của các nút)
#      - Xanh chuối neon = màu áo / số trên bảng điện tử
#    Tra mã màu tại: https://tailwindcss.com/docs/colors
# =====================================================================
NAVY = "#0B1E3F"        # xanh navy đậm (menu, tiêu đề, bảng tỉ số)
NAVY_2 = "#1E3A8A"      # xanh navy sáng hơn (dùng để chuyển màu)
CAM = "#FF5A1F"         # cam lửa - màu chính
CAM_SANG = "#FF8A00"    # cam sáng
NEON = "#A3E635"        # xanh chuối neon
VANG = "#FACC15"        # vàng huy chương
XANH_DIEN = "#0EA5E9"   # xanh điện
XANH_LA = "#22C55E"     # xanh lá sân cỏ
DO = "#E11D48"          # đỏ
NEN = "#EEF2F7"         # màu nền các trang (xám xanh rất nhạt)
VIEN = "#DCE3EE"        # màu viền các khung


# =====================================================================
# 2. ICON (EMOJI) GẮN VÀO ĐẦU CHỮ
#    Dạng:  "tên thành phần trong file .ui": "emoji"
#    Tên thành phần xem trong Qt Designer (ô objectName).
#    Muốn đổi icon: thay emoji. Muốn bỏ icon: xóa dòng đó.
#    (Bấm phím Windows + . để mở bảng chọn emoji)
# =====================================================================
ICON = {
    # --- Màn hình đăng nhập ---
    "lbl_auth_heading": "🏆",
    "lbl_portal_badge": "⭐",
    "lbl_role": "🎭",
    "lbl_username": "👤",
    "lbl_password": "🔒",
    "btn_login": "⚡",
    "btn_forgot_password": "🤔",
    "lbl_feature_pill_1": "⚡",
    "lbl_feature_pill_2": "📦",
    # --- Menu bên trái ---
    "lbl_nav_section": "🔥",
    "btn_nav_dashboard": "📊",
    "btn_nav_sales": "🛍️",
    "btn_nav_products": "📦",
    "btn_nav_orders": "📋",
    "btn_nav_customers": "👥",
    "btn_logout": "🚪",
    # --- Trang Tổng quan ---
    "lbl_page_title": "📊",
    "btn_quick_pos": "🔥",
    "lbl_kpi_orders_title": "📈",
    "lbl_kpi_low_stock_title": "⚠️",
    "lbl_kpi_customers_title": "🎉",
    "lbl_top_products_title": "🏆",
    "lbl_top_products_meta": "⚡",
    "lbl_low_stock_title": "🚨",
    # --- Trang Bán hàng ---
    "lbl_pos_title": "🛍️",
    "btn_cat_all": "🏅",
    "btn_cat_shoes": "👟",
    "btn_cat_apparel": "👕",
    "btn_cat_racket_ball": "🏸",
    "btn_cat_accessories": "🎒",
    "lbl_invoice_title": "🏁",
    "btn_clear_invoice": "🧹",
    "lbl_discount_title": "🎁",
    "lbl_subtotal_title": "🧮",
    "lbl_payment_title": "💳",
    "btn_complete_sale": "💳",
    # --- Trang Kho sản phẩm ---
    "lbl_products_title": "📦",
    "btn_import_stock": "📥",
    "btn_add_product": "✨",
    "btn_edit_product": "✏️",
    "btn_delete_product": "🗑️",
    # --- Hộp thoại sản phẩm ---
    "btn_select_image": "🖼️",
    "lbl_sku": "🏷️",
    "lbl_brand": "⭐",
    "lbl_product_name": "📝",
    "lbl_category": "📂",
    "lbl_size": "📏",
    "lbl_color": "🎨",
    "lbl_stock": "📦",
    "lbl_cost_price": "💵",
    "lbl_sell_price": "💰",
    "lbl_description": "📄",
    "btn_cancel": "❌",
    "btn_save_product": "💾",
    # --- Trang Đơn hàng ---
    "lbl_orders_page_title": "📋",
    "lbl_orders_list_title": "📑",
    "btn_reprint_invoice": "🖨️",
    "btn_refund_order": "↩️",
    # --- Trang Khách hàng ---
    "lbl_customers_title": "👥",
    "btn_add_customer": "✨",
    "btn_edit_customer": "✏️",
    "btn_delete_customer": "🗑️",
}


# =====================================================================
# 3. CÁC HÀM TẠO KIỂU NÚT
# =====================================================================
def chuyen_mau(mau1: str, mau2: str) -> str:
    """Màu chuyển dần từ mau1 (góc trên trái) sang mau2 (góc dưới phải)."""
    return f"qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {mau1}, stop:1 {mau2})"


def nut_mau(ten_nut: list[str], mau1: str, mau2: str) -> str:
    """Nút nền màu chuyển, chữ trắng in đậm. ten_nut là danh sách tên các nút."""
    chon = ", ".join(f"QPushButton#{t}" for t in ten_nut)
    di_chuot = ", ".join(f"QPushButton#{t}:hover" for t in ten_nut)
    return f"""
    {chon} {{
        background: {chuyen_mau(mau1, mau2)};
        color: #FFFFFF; border: none; border-radius: 10px;
        font-weight: 900; padding: 8px 16px;
    }}
    {di_chuot} {{ background: {mau2}; }}
    """


def nut_vien(ten_nut: list[str], mau: str) -> str:
    """Nút nền trắng, viền màu."""
    chon = ", ".join(f"QPushButton#{t}" for t in ten_nut)
    di_chuot = ", ".join(f"QPushButton#{t}:hover" for t in ten_nut)
    return f"""
    {chon} {{
        background-color: #FFFFFF; color: {mau};
        border: 2px solid {mau}; border-radius: 10px;
        font-weight: 800; padding: 6px 14px;
    }}
    {di_chuot} {{ background-color: {NEN}; }}
    """


def nut_danh_muc(ten_nut: str, mau: str) -> str:
    """Nút danh mục ở trang Bán hàng: viền màu, khi được chọn thì tô đầy màu."""
    return f"""
    QPushButton#{ten_nut} {{
        background-color: #FFFFFF; color: {mau};
        border: 2px solid {mau}; border-radius: 8px;
        font-weight: 900; padding: 5px 14px;
    }}
    QPushButton#{ten_nut}:hover {{ background-color: {NEN}; }}
    QPushButton#{ten_nut}:checked {{ background-color: {mau}; color: #FFFFFF; }}
    """


def bang(ten_bang: str) -> str:
    """Kiểu cho 1 bảng: tiêu đề cột nền navy chữ trắng (giống bảng xếp hạng), dòng chọn màu cam nhạt."""
    return f"""
    QTableWidget#{ten_bang} {{
        background-color: #FFFFFF; alternate-background-color: #F8FAFC;
        border: none; gridline-color: {VIEN};
        selection-background-color: #FFEDD5; selection-color: #0F172A;
    }}
    QTableWidget#{ten_bang}::item:selected {{ background-color: #FFEDD5; color: #0F172A; }}
    QTableWidget#{ten_bang} QHeaderView::section {{
        background-color: {NAVY}; color: #FFFFFF;
        font-weight: 800; border: none; padding: 8px 6px;
    }}
    """


def the_ti_so(ten_the: str, mau_so: str) -> str:
    """Thẻ số liệu kiểu BẢNG TỈ SỐ: nền navy, chữ trắng, con số màu neon, gạch chân màu."""
    return f"""
    QFrame#{ten_the} {{
        background: {chuyen_mau(NAVY, NAVY_2)};
        border: none; border-bottom: 5px solid {mau_so}; border-radius: 14px;
    }}
    QFrame#{ten_the} QLabel {{ color: #CBD5E1; background: transparent; }}
    """


# =====================================================================
# 4. ĐOẠN CSS TRANG TRÍ CHÍNH
# =====================================================================
CSS_TRANG_TRI = f"""
/* ---------- Nền các trang ---------- */
QWidget#centralwidget, QWidget#ProductsPageWidget, QWidget#PosSalesPageWidget,
QWidget#OrdersHistoryPageWidget, QWidget#CustomersPageWidget {{
    background-color: {NEN};
}}

/* ---------- Thanh tiêu đề trên cùng: nền trắng, sọc cam bên dưới ---------- */
QFrame#top_header_bar, QFrame#pos_header_bar, QFrame#products_header_bar,
QFrame#orders_header_bar, QFrame#customers_header_bar {{
    background-color: #FFFFFF;
    border: none; border-bottom: 4px solid {CAM};
}}
/* Tiêu đề trang: chữ nghiêng đậm như chữ trên áo đấu */
QLabel#lbl_page_title, QLabel#lbl_pos_title, QLabel#lbl_products_title,
QLabel#lbl_orders_page_title, QLabel#lbl_customers_title {{
    color: {NAVY}; font-size: 21px; font-weight: 900; font-style: italic;
}}

/* ---------- Menu bên trái: nền navy như sân vận động buổi tối ---------- */
QFrame#sidebar_frame {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {NAVY}, stop:1 {NAVY_2});
    border: none;
}}
QFrame#sidebar_logo_dot {{ background-color: {CAM}; border-radius: 10px; }}
QLabel#lbl_logo_mark {{ color: #FFFFFF; font-weight: 900; font-style: italic; }}
QLabel#lbl_app_title {{ color: #FFFFFF; font-style: italic; }}
QLabel#lbl_app_tagline {{ color: {NEON}; }}
QLabel#lbl_nav_section {{ color: {NEON}; font-weight: 900; }}
QFrame#sidebar_divider {{ background-color: rgba(255, 255, 255, 50); }}
QFrame#user_badge_frame {{
    background-color: rgba(255, 255, 255, 25);
    border: 1px solid rgba(255, 255, 255, 70); border-radius: 10px;
}}
QLabel#lbl_user_badge {{ color: #FFFFFF; font-weight: 700; }}

/* Các nút menu: chữ trắng, nút đang chọn thì nền cam (giống áo đội nhà) */
QPushButton#btn_nav_dashboard, QPushButton#btn_nav_sales, QPushButton#btn_nav_products,
QPushButton#btn_nav_orders, QPushButton#btn_nav_customers {{
    background-color: transparent; color: #E2E8F0;
    border: none; border-radius: 10px;
    text-align: left; padding: 10px 14px;
    font-size: 14px; font-weight: 700;
}}
QPushButton#btn_nav_dashboard:hover, QPushButton#btn_nav_sales:hover, QPushButton#btn_nav_products:hover,
QPushButton#btn_nav_orders:hover, QPushButton#btn_nav_customers:hover {{
    background-color: rgba(255, 255, 255, 30); color: #FFFFFF;
}}
QPushButton#btn_nav_dashboard:checked, QPushButton#btn_nav_sales:checked, QPushButton#btn_nav_products:checked,
QPushButton#btn_nav_orders:checked, QPushButton#btn_nav_customers:checked {{
    background: {chuyen_mau(CAM_SANG, CAM)}; color: #FFFFFF; border: none;
    font-weight: 900; font-style: italic;
}}
QPushButton#btn_logout {{
    background-color: transparent; color: #FFFFFF;
    border: 2px solid rgba(255, 255, 255, 120); border-radius: 10px; font-weight: 800;
}}
QPushButton#btn_logout:hover {{ background-color: {DO}; border-color: {DO}; }}

/* ---------- 4 thẻ số liệu: kiểu BẢNG TỈ SỐ, mỗi thẻ 1 màu số ---------- */
{the_ti_so("kpi_card_revenue", NEON)}
{the_ti_so("kpi_card_orders", XANH_DIEN)}
{the_ti_so("kpi_card_low_stock", CAM)}
{the_ti_so("kpi_card_new_customers", VANG)}
QFrame#kpi_card_revenue QLabel#lbl_kpi_revenue_value {{ color: {NEON}; font-style: italic; }}
QFrame#kpi_card_orders QLabel#lbl_kpi_orders_value {{ color: {XANH_DIEN}; font-style: italic; }}
QFrame#kpi_card_low_stock QLabel#lbl_kpi_low_stock_value {{ color: {CAM}; font-style: italic; }}
QFrame#kpi_card_new_customers QLabel#lbl_kpi_customers_value {{ color: {VANG}; font-style: italic; }}
QFrame#kpi_card_revenue QLabel#lbl_revenue_badge {{ background-color: {NEON}; color: {NAVY}; }}
QFrame#kpi_card_orders QLabel#lbl_orders_badge {{ background-color: {XANH_DIEN}; color: #FFFFFF; }}
QFrame#kpi_card_low_stock QLabel#lbl_stock_alert_tag {{ background-color: {CAM}; color: #FFFFFF; }}
QFrame#kpi_card_new_customers QLabel#lbl_customers_badge {{ background-color: {VANG}; color: {NAVY}; }}

/* ---------- Các khung trắng: bo góc vừa, viền xám xanh ---------- */
QFrame#card_top_products, QFrame#card_low_stock, QFrame#invoice_panel,
QFrame#card_orders_list, QFrame#order_detail_panel, QFrame#table_card_wrapper,
QFrame#customers_table_wrapper, QFrame#toolbar_card, QFrame#customers_toolbar_card,
QFrame#orders_filter_bar, QFrame#bottom_action_bar, QFrame#customers_bottom_bar {{
    background-color: #FFFFFF; border: 2px solid {VIEN}; border-radius: 14px;
}}
/* Ô tổng tiền: nền cam rất nhạt, viền nét đứt màu cam */
QFrame#invoice_summary_box, QFrame#detail_summary_box {{
    background-color: #FFF7ED; border: 2px dashed #FDBA74; border-radius: 12px;
}}
QLabel#lbl_final_total {{ color: {CAM}; font-size: 18px; font-weight: 900; font-style: italic; }}
QLabel#lbl_detail_total_value {{ color: {CAM}; }}

/* ---------- Màn hình đăng nhập ---------- */
QFrame#left_brand_column {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {NAVY}, stop:0.65 {NAVY_2}, stop:1 {CAM});
    border: none;
}}
QFrame#emblem_badge {{ background-color: {CAM}; border-radius: 10px; }}
QLabel#lbl_brand_title {{ font-style: italic; }}
/* Khung ảnh minh họa: nền trong suốt để thấy hình cúp + bóng */
QFrame#brand_visual_card, QLabel#brand_visual_placeholder {{
    background-color: transparent; border: none;
}}
QLabel#lbl_brand_subtitle, QLabel#lbl_version_tag {{ color: #CBD5E1; }}
QLabel#lbl_feature_pill_1, QLabel#lbl_feature_pill_2 {{
    background-color: rgba(255, 255, 255, 30); color: #FFFFFF;
    border: 1px solid {NEON}; border-radius: 10px;
}}
QLabel#lbl_portal_badge {{ background-color: #FFEDD5; color: {CAM}; border-radius: 8px; }}
QLabel#lbl_auth_heading {{ color: {NAVY}; font-style: italic; }}
QPushButton#btn_forgot_password {{ color: {CAM}; font-weight: 800; }}

/* ---------- Hộp thoại thêm / sửa sản phẩm ---------- */
QFrame#left_image_column {{ background-color: #F8FAFC; border: 2px dashed #94A3B8; border-radius: 14px; }}
QFrame#dialog_footer_bar {{ background-color: {NEN}; border: none; border-top: 3px solid {CAM}; }}

/* ---------- Nút bấm ---------- */
{nut_mau(["btn_login", "btn_quick_pos", "btn_save_product", "btn_reprint_invoice"], CAM_SANG, CAM)}
{nut_mau(["btn_add_product", "btn_add_customer", "btn_complete_sale"], XANH_LA, "#15803D")}
{nut_mau(["btn_edit_product", "btn_edit_customer", "btn_import_stock"], XANH_DIEN, "#2563EB")}
{nut_mau(["btn_delete_product", "btn_delete_customer"], "#F43F5E", DO)}
{nut_vien(["btn_refund_order"], DO)}
{nut_vien(["btn_clear_invoice", "btn_cancel", "btn_select_image"], NAVY)}
QPushButton#btn_complete_sale, QPushButton#btn_login {{ font-size: 16px; font-style: italic; }}

/* Nút danh mục ở trang Bán hàng: mỗi nút 1 màu như áo các đội */
{nut_danh_muc("btn_cat_all", NAVY)}
{nut_danh_muc("btn_cat_shoes", XANH_DIEN)}
{nut_danh_muc("btn_cat_apparel", DO)}
{nut_danh_muc("btn_cat_racket_ball", XANH_LA)}
{nut_danh_muc("btn_cat_accessories", CAM)}

/* ---------- Bảng ---------- */
{bang("table_products")}
{bang("table_pos_cart")}
{bang("table_orders")}
{bang("table_order_items")}
{bang("table_customers")}
{bang("table_top_products")}
"""


# =====================================================================
# 5. HÀM ÁP DỤNG TRANG TRÍ CHO 1 MÀN HÌNH
#    Gọi ngay sau khi nạp file .ui, ví dụ: theme.ap_dung(self)
# =====================================================================
def ap_dung(man_hinh: QWidget) -> None:
    # Bước 1: thêm CSS trang trí vào cuối CSS có sẵn của màn hình
    man_hinh.setStyleSheet(man_hinh.styleSheet() + CSS_TRANG_TRI)

    # Bước 2: gắn emoji vào đầu chữ của các nút / nhãn có trong màn hình này
    for ten, emoji in ICON.items():
        thanh_phan = man_hinh.findChild(QWidget, ten)
        if thanh_phan is None:
            continue  # màn hình này không có thành phần đó -> bỏ qua
        chu_cu = thanh_phan.text().lstrip("+").strip()  # bỏ dấu "+" ở đầu (vd: "+ Thêm")
        thanh_phan.setText(f"{emoji}  {chu_cu}")
        if hasattr(thanh_phan, "setIcon"):
            thanh_phan.setIcon(QIcon())  # bỏ icon hình cũ, chỉ dùng emoji


# =====================================================================
# 6. HÌNH MINH HỌA
#    Các ảnh nằm trong thư mục assets/illustrations:
#      login_hero.png     : cúp + bóng ở màn hình đăng nhập
#      sidebar_mascot.png : bạn nhỏ chạy bộ ở menu bên trái
#      banner_art.png     : hình trang trí ở khung "Xin chào" trang Tổng quan
#      empty_cart.png     : giỏ hàng trống ở trang Bán hàng
#      no_photo.png       : sản phẩm chưa có ảnh
#    Muốn đổi hình: thay file ảnh khác nhưng GIỮ NGUYÊN TÊN FILE.
# =====================================================================
THU_MUC_HINH = Path(__file__).resolve().parent / "assets" / "illustrations"


def hinh(ten_file: str, rong: int, cao: int) -> QPixmap:
    """Mở 1 hình minh họa và thu nhỏ cho vừa khung rong x cao (giữ đúng tỉ lệ)."""
    anh = QPixmap(str(THU_MUC_HINH / ten_file))
    return anh.scaled(rong, cao, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
