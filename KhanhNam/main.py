# ==========================================================
#   ỨNG DỤNG QUẢN LÝ PHIM - PyQt6 + Qt Designer
#   Gồm 3 màn hình: Đăng nhập, Đăng ký, Màn hình chính
#   Màn hình chính có 4 trang: Quản lý phim, Yêu thích,
#   Thống kê, Tài khoản
# ==========================================================
import sys
import os
import json
from PyQt6 import uic
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QApplication, QWidget, QMessageBox,
                             QTableWidgetItem, QHeaderView)

# ----- Đường dẫn tới các file (nằm cùng thư mục với main.py) -----
THU_MUC = os.path.dirname(os.path.abspath(__file__))
FILE_USERS = os.path.join(THU_MUC, "users.json")
FILE_MOVIES = os.path.join(THU_MUC, "movies.json")
FILE_FAV = os.path.join(THU_MUC, "favorites.json")   # Phim yêu thích của từng người

# Danh sách thể loại (đúng thứ tự với các thanh barTL0 ... barTL5 ở trang Thống kê)
THE_LOAI = ["Hành động", "Hài", "Tình cảm", "Kinh dị", "Hoạt hình", "Khoa học viễn tưởng"]


# ==================== HÀM ĐỌC / GHI JSON ====================
def ghi_json(ten_file, du_lieu):
    """Ghi dữ liệu vào file json."""
    with open(ten_file, "w", encoding="utf-8") as f:
        # ensure_ascii=False để lưu được tiếng Việt, indent=4 cho dễ đọc
        json.dump(du_lieu, f, ensure_ascii=False, indent=4)


def doc_json(ten_file, mac_dinh):
    """Đọc dữ liệu từ file json. Nếu file chưa có (hoặc rỗng) thì tự tạo."""
    if not os.path.exists(ten_file) or os.path.getsize(ten_file) == 0:
        ghi_json(ten_file, mac_dinh)
    with open(ten_file, "r", encoding="utf-8") as f:
        return json.load(f)


# ==================== CHUYỂN MÀN HÌNH ====================
cua_so_hien_tai = None   # Lưu cửa sổ đang mở


def mo_cua_so(cua_so_moi):
    """Đóng cửa sổ cũ và mở cửa sổ mới."""
    global cua_so_hien_tai
    if cua_so_hien_tai is not None:
        cua_so_hien_tai.close()
    cua_so_hien_tai = cua_so_moi
    cua_so_hien_tai.show()


# ==================== MÀN HÌNH ĐĂNG NHẬP ====================
class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(THU_MUC, "login.ui"), self)   # Nạp giao diện

        # Gắn sự kiện cho các nút
        self.btnLogin.clicked.connect(self.dang_nhap)
        self.btnGoRegister.clicked.connect(lambda: mo_cua_so(RegisterWindow()))
        self.txtPassword.returnPressed.connect(self.dang_nhap)  # Nhấn Enter

    def dang_nhap(self):
        ten = self.txtUsername.text().strip()
        mat_khau = self.txtPassword.text()

        if ten == "" or mat_khau == "":
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập đầy đủ thông tin!")
            return

        users = doc_json(FILE_USERS, {})   # users có dạng {"ten": "mat_khau"}
        if ten in users and users[ten] == mat_khau:
            QMessageBox.information(self, "Thành công", "Đăng nhập thành công!")
            mo_cua_so(MainWindow(ten))
        else:
            QMessageBox.warning(self, "Lỗi", "Sai tên đăng nhập hoặc mật khẩu!")


# ==================== MÀN HÌNH ĐĂNG KÝ ====================
class RegisterWindow(QWidget):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(THU_MUC, "register.ui"), self)

        self.btnRegister.clicked.connect(self.dang_ky)
        self.btnGoLogin.clicked.connect(lambda: mo_cua_so(LoginWindow()))

    def dang_ky(self):
        ten = self.txtUsername.text().strip()
        mat_khau = self.txtPassword.text()
        nhap_lai = self.txtConfirm.text()
        users = doc_json(FILE_USERS, {})

        # Kiểm tra lỗi
        if ten == "" or mat_khau == "" or nhap_lai == "":
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập đầy đủ thông tin!")
        elif mat_khau != nhap_lai:
            QMessageBox.warning(self, "Lỗi", "Mật khẩu nhập lại không khớp!")
        elif ten in users:
            QMessageBox.warning(self, "Lỗi", "Tên đăng nhập đã có người dùng!")
        else:
            # Hợp lệ -> lưu tài khoản mới
            users[ten] = mat_khau
            ghi_json(FILE_USERS, users)
            QMessageBox.information(self, "Thành công", "Đăng ký thành công! Mời bạn đăng nhập.")
            mo_cua_so(LoginWindow())


# ==================== MÀN HÌNH CHÍNH (4 TRANG) ====================
# Trang 0: Quản lý phim | Trang 1: Yêu thích | Trang 2: Thống kê | Trang 3: Tài khoản
class MainWindow(QWidget):
    def __init__(self, ten_nguoi_dung):
        super().__init__()
        uic.loadUi(os.path.join(THU_MUC, "main.ui"), self)
        self.ten_nguoi_dung = ten_nguoi_dung
        self.lblWelcome.setText(f"🎬 Xin chào, {ten_nguoi_dung}!")

        # Cho các cột của 3 bảng giãn đều và ẩn cột số thứ tự bên trái
        for bang in [self.tblPhim, self.tblYeuThich, self.tblTop]:
            bang.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            bang.verticalHeader().setVisible(False)

        # Đọc danh sách phim (mỗi phim là 1 dictionary)
        self.ds_phim = doc_json(FILE_MOVIES, [])
        self.ds_dang_hien = []     # Những phim đang hiện trên bảng (sau khi tìm/lọc)
        self.ds_yeu_thich = []     # Những phim đang hiện ở trang Yêu thích

        # Các nút menu chuyển trang (số = thứ tự trang trong stackTrang)
        self.nut_menu = [self.btnNavPhim, self.btnNavYeuThich, self.btnNavThongKe, self.btnNavTaiKhoan]
        self.btnNavPhim.clicked.connect(lambda: self.chuyen_trang(0))
        self.btnNavYeuThich.clicked.connect(lambda: self.chuyen_trang(1))
        self.btnNavThongKe.clicked.connect(lambda: self.chuyen_trang(2))
        self.btnNavTaiKhoan.clicked.connect(lambda: self.chuyen_trang(3))

        # Gắn sự kiện cho các nút ở từng trang
        self.btnYeuThich.clicked.connect(self.them_yeu_thich)
        self.btnBoThich.clicked.connect(self.bo_yeu_thich)
        self.btnDoiMk.clicked.connect(self.doi_mat_khau)
        self.btnThem.clicked.connect(self.them_phim)
        self.btnSua.clicked.connect(self.sua_phim)
        self.btnXoa.clicked.connect(self.xoa_phim)
        self.btnLamMoi.clicked.connect(self.lam_moi)
        self.btnTimKiem.clicked.connect(self.tim_kiem)
        self.txtTimKiem.returnPressed.connect(self.tim_kiem)
        self.cboLoc.currentTextChanged.connect(self.loc_va_tim)   # Đổi thể loại là lọc ngay
        self.btnLogout.clicked.connect(self.dang_xuat)
        self.tblPhim.cellClicked.connect(self.chon_dong)

        self.hien_thi_bang(self.ds_phim)
        self.cap_nhat_thong_ke()

    # ----- Chuyển sang trang khác -----
    def chuyen_trang(self, so_trang):
        self.stackTrang.setCurrentIndex(so_trang)   # Hiện trang số so_trang
        self.nut_menu[so_trang].setChecked(True)    # Tô sáng nút menu của trang đó
        # Mỗi lần mở trang thì cập nhật lại dữ liệu mới nhất
        if so_trang == 1:
            self.hien_yeu_thich()
        elif so_trang == 2:
            self.hien_thong_ke_chi_tiet()
        elif so_trang == 3:
            self.hien_tai_khoan()

    # ----- Điền dữ liệu vào 1 bảng bất kỳ (dùng chung cho cả 3 bảng) -----
    def dien_bang(self, bang, cac_dong, cot_diem, diem):
        """cac_dong: list, mỗi phần tử là list chữ của 1 dòng.
        cot_diem: số cột chứa điểm; diem: list điểm của từng dòng (để tô màu)."""
        bang.setRowCount(0)                  # Xóa hết dòng cũ
        for dong in range(len(cac_dong)):
            bang.insertRow(dong)             # Thêm 1 dòng mới
            for cot in range(len(cac_dong[dong])):
                o = QTableWidgetItem(str(cac_dong[dong][cot]))
                o.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                bang.setItem(dong, cot, o)
            # Tô màu ô điểm (màu tối cho hợp nền rạp phim): xanh = hay, vàng = được, đỏ = dở
            if diem[dong] >= 8:
                mau = "#1b5e20"
            elif diem[dong] >= 5:
                mau = "#7a5c00"
            else:
                mau = "#7f0000"
            bang.item(dong, cot_diem).setBackground(QColor(mau))

    # ----- Hiển thị một danh sách phim lên bảng chính -----
    def hien_thi_bang(self, danh_sach):
        self.ds_dang_hien = danh_sach
        cac_dong = []
        diem = []
        for phim in danh_sach:
            cac_dong.append([phim["ma"], phim["ten"], phim["the_loai"], phim["nam"],
                             phim["dao_dien"], f"⭐ {phim['danh_gia']}/10"])
            diem.append(phim["danh_gia"])
        self.dien_bang(self.tblPhim, cac_dong, 5, diem)

    # ----- CHỨC NĂNG MỚI 1: THỐNG KÊ -----
    def cap_nhat_thong_ke(self):
        tong = len(self.ds_phim)
        self.lblTongPhim.setText(str(tong))
        if tong == 0:
            self.lblDiemTB.setText("0")
            self.lblPhimHay.setText("---")
            self.lblTheLoaiNhieu.setText("---")
            return

        # Điểm trung bình = tổng điểm / số phim
        tong_diem = 0
        for phim in self.ds_phim:
            tong_diem += phim["danh_gia"]
        self.lblDiemTB.setText(f"{tong_diem / tong:.1f} / 10")

        # Phim hay nhất = phim có điểm cao nhất
        phim_hay = self.ds_phim[0]
        for phim in self.ds_phim:
            if phim["danh_gia"] > phim_hay["danh_gia"]:
                phim_hay = phim
        self.lblPhimHay.setText(phim_hay["ten"])

        # Thể loại nhiều nhất: đếm số phim của từng thể loại bằng dictionary
        dem = {}
        for phim in self.ds_phim:
            the_loai = phim["the_loai"]
            dem[the_loai] = dem.get(the_loai, 0) + 1
        nhieu_nhat = max(dem, key=dem.get)
        self.lblTheLoaiNhieu.setText(f"{nhieu_nhat} ({dem[nhieu_nhat]})")

    # ----- CHỨC NĂNG MỚI 2: LỌC THEO THỂ LOẠI (kết hợp với tìm kiếm) -----
    def loc_va_tim(self):
        tu_khoa = self.txtTimKiem.text().strip().lower()
        the_loai = self.cboLoc.currentText()
        ket_qua = []
        for phim in self.ds_phim:
            dung_ten = tu_khoa in phim["ten"].lower()          # Không phân biệt hoa/thường
            dung_loai = the_loai == "Tất cả" or phim["the_loai"] == the_loai
            if dung_ten and dung_loai:
                ket_qua.append(phim)
        self.hien_thi_bang(ket_qua)
        return ket_qua

    def tim_kiem(self):
        ket_qua = self.loc_va_tim()
        if len(ket_qua) == 0:
            QMessageBox.information(self, "Tìm kiếm", "😢 Không tìm thấy phim nào!")

    # ----- Lấy dữ liệu từ các ô nhập thành 1 dictionary -----
    def lay_o_nhap(self):
        return {
            "ma": self.txtMaPhim.text().strip(),
            "ten": self.txtTenPhim.text().strip(),
            "the_loai": self.cboTheLoai.currentText(),
            "nam": self.spnNam.value(),
            "dao_dien": self.txtDaoDien.text().strip(),
            "danh_gia": self.spnDanhGia.value(),
        }

    # ----- Tìm vị trí phim theo mã, không thấy thì trả về -1 -----
    def tim_vi_tri(self, ma):
        for i in range(len(self.ds_phim)):
            if self.ds_phim[i]["ma"] == ma:
                return i
        return -1

    # ----- Lưu file, vẽ lại bảng và cập nhật thống kê -----
    def luu_va_cap_nhat(self):
        ghi_json(FILE_MOVIES, self.ds_phim)
        self.loc_va_tim()
        self.cap_nhat_thong_ke()

    def them_phim(self):
        phim = self.lay_o_nhap()
        if phim["ma"] == "" or phim["ten"] == "":
            QMessageBox.warning(self, "Lỗi", "Mã phim và Tên phim không được bỏ trống!")
        elif self.tim_vi_tri(phim["ma"]) != -1:
            QMessageBox.warning(self, "Lỗi", "Mã phim đã tồn tại!")
        else:
            self.ds_phim.append(phim)
            self.luu_va_cap_nhat()
            self.lam_moi()
            QMessageBox.information(self, "Thông báo", "🎉 Đã thêm phim!")

    def sua_phim(self):
        phim = self.lay_o_nhap()
        vi_tri = self.tim_vi_tri(phim["ma"])
        if vi_tri == -1:
            QMessageBox.warning(self, "Lỗi", "Hãy chọn một phim trong bảng để sửa!")
        elif phim["ten"] == "":
            QMessageBox.warning(self, "Lỗi", "Tên phim không được bỏ trống!")
        else:
            self.ds_phim[vi_tri] = phim       # Thay phim cũ bằng phim mới
            self.luu_va_cap_nhat()
            QMessageBox.information(self, "Thông báo", "✅ Đã sửa phim!")

    def xoa_phim(self):
        ma = self.txtMaPhim.text().strip()
        vi_tri = self.tim_vi_tri(ma)
        if vi_tri == -1:
            QMessageBox.warning(self, "Lỗi", "Hãy chọn một phim trong bảng để xóa!")
            return
        # Hỏi xác nhận trước khi xóa
        tra_loi = QMessageBox.question(self, "Xác nhận",
                                       f"Bạn có chắc muốn xóa phim '{self.ds_phim[vi_tri]['ten']}'?")
        if tra_loi == QMessageBox.StandardButton.Yes:
            self.ds_phim.pop(vi_tri)
            self.luu_va_cap_nhat()
            self.lam_moi()

    def lam_moi(self):
        """Xóa trắng các ô nhập, bỏ tìm kiếm/lọc và hiện lại toàn bộ phim."""
        self.txtMaPhim.clear()
        self.txtTenPhim.clear()
        self.txtDaoDien.clear()
        self.txtTimKiem.clear()
        self.cboTheLoai.setCurrentIndex(0)
        self.cboLoc.setCurrentIndex(0)
        self.spnNam.setValue(2024)
        self.spnDanhGia.setValue(5)
        self.hien_thi_bang(self.ds_phim)
        self.txtMaPhim.setFocus()

    def chon_dong(self, dong, cot):
        """Bấm vào 1 dòng -> đưa thông tin phim lên các ô nhập."""
        phim = self.ds_dang_hien[dong]
        self.txtMaPhim.setText(phim["ma"])
        self.txtTenPhim.setText(phim["ten"])
        self.cboTheLoai.setCurrentText(phim["the_loai"])
        self.spnNam.setValue(phim["nam"])
        self.txtDaoDien.setText(phim["dao_dien"])
        self.spnDanhGia.setValue(phim["danh_gia"])

    def dang_xuat(self):
        tra_loi = QMessageBox.question(self, "Đăng xuất", "Bạn có muốn đăng xuất không?")
        if tra_loi == QMessageBox.StandardButton.Yes:
            mo_cua_so(LoginWindow())

    # =============== TRANG 1: PHIM YÊU THÍCH ===============
    # favorites.json có dạng {"tên người dùng": ["P01", "P03", ...]}
    def lay_yeu_thich(self):
        """Trả về list mã phim yêu thích của người đang đăng nhập."""
        tat_ca = doc_json(FILE_FAV, {})
        return tat_ca.get(self.ten_nguoi_dung, [])

    def luu_yeu_thich(self, ds_ma):
        tat_ca = doc_json(FILE_FAV, {})
        tat_ca[self.ten_nguoi_dung] = ds_ma
        ghi_json(FILE_FAV, tat_ca)

    def them_yeu_thich(self):
        """Nút ❤️ ở trang Quản lý phim: thêm phim đang chọn vào Yêu thích."""
        ma = self.txtMaPhim.text().strip()
        vi_tri = self.tim_vi_tri(ma)
        if vi_tri == -1:
            QMessageBox.warning(self, "Lỗi", "Hãy chọn một phim trong bảng trước!")
            return
        ds_ma = self.lay_yeu_thich()
        if ma in ds_ma:
            QMessageBox.information(self, "Yêu thích", "Phim này đã có trong danh sách yêu thích rồi!")
        else:
            ds_ma.append(ma)
            self.luu_yeu_thich(ds_ma)
            QMessageBox.information(self, "Yêu thích",
                                    f"❤️ Đã thêm '{self.ds_phim[vi_tri]['ten']}' vào Yêu thích!")

    def hien_yeu_thich(self):
        ds_ma = self.lay_yeu_thich()
        self.ds_yeu_thich = []
        for phim in self.ds_phim:          # Chỉ lấy phim còn tồn tại (phòng khi phim đã bị xóa)
            if phim["ma"] in ds_ma:
                self.ds_yeu_thich.append(phim)

        cac_dong = []
        diem = []
        for phim in self.ds_yeu_thich:
            cac_dong.append([phim["ma"], phim["ten"], phim["the_loai"], phim["nam"],
                             f"⭐ {phim['danh_gia']}/10"])
            diem.append(phim["danh_gia"])
        self.dien_bang(self.tblYeuThich, cac_dong, 4, diem)
        self.lblSoYT.setText(f"Tổng: {len(self.ds_yeu_thich)} phim")

    def bo_yeu_thich(self):
        dong = self.tblYeuThich.currentRow()     # Dòng đang được chọn (-1 nếu chưa chọn)
        if dong == -1:
            QMessageBox.warning(self, "Lỗi", "Hãy chọn một phim để bỏ yêu thích!")
            return
        phim = self.ds_yeu_thich[dong]
        ds_ma = self.lay_yeu_thich()
        ds_ma.remove(phim["ma"])
        self.luu_yeu_thich(ds_ma)
        self.hien_yeu_thich()

    # =============== TRANG 2: THỐNG KÊ CHI TIẾT ===============
    def hien_thong_ke_chi_tiet(self):
        tong = len(self.ds_phim)

        # --- Biểu đồ thanh: đếm số phim của từng thể loại ---
        cac_thanh = [self.barTL0, self.barTL1, self.barTL2, self.barTL3, self.barTL4, self.barTL5]
        for i in range(len(THE_LOAI)):
            dem = 0
            for phim in self.ds_phim:
                if phim["the_loai"] == THE_LOAI[i]:
                    dem += 1
            cac_thanh[i].setMaximum(max(tong, 1))   # Thanh đầy = tổng số phim
            cac_thanh[i].setValue(dem)
            cac_thanh[i].setFormat(f"{dem} phim")    # Chữ hiện trên thanh

        # --- Top 5: sắp xếp phim theo điểm từ cao xuống thấp ---
        xep_hang = sorted(self.ds_phim, key=lambda phim: phim["danh_gia"], reverse=True)
        top5 = xep_hang[:5]                          # Lấy 5 phim đầu
        huy_chuong = ["🥇", "🥈", "🥉", "4", "5"]
        cac_dong = []
        diem = []
        for i in range(len(top5)):
            cac_dong.append([huy_chuong[i], top5[i]["ten"], f"⭐ {top5[i]['danh_gia']}/10"])
            diem.append(top5[i]["danh_gia"])
        self.dien_bang(self.tblTop, cac_dong, 2, diem)

        # --- Thông tin thêm ---
        self.lblTKTong.setText(f"🎞️ Tổng số phim: {tong}")
        if tong == 0:
            self.lblMoiNhat.setText("🆕 Phim mới nhất: ---")
            self.lblCuNhat.setText("🕰️ Phim cũ nhất: ---")
            self.lblDiemThap.setText("😴 Phim điểm thấp nhất: ---")
            return
        moi_nhat = self.ds_phim[0]
        cu_nhat = self.ds_phim[0]
        for phim in self.ds_phim:
            if phim["nam"] > moi_nhat["nam"]:
                moi_nhat = phim
            if phim["nam"] < cu_nhat["nam"]:
                cu_nhat = phim
        diem_thap = xep_hang[-1]                     # Phim cuối danh sách xếp hạng
        self.lblMoiNhat.setText(f"🆕 Phim mới nhất: {moi_nhat['ten']} ({moi_nhat['nam']})")
        self.lblCuNhat.setText(f"🕰️ Phim cũ nhất: {cu_nhat['ten']} ({cu_nhat['nam']})")
        self.lblDiemThap.setText(f"😴 Phim điểm thấp nhất: {diem_thap['ten']} ({diem_thap['danh_gia']}/10)")

    # =============== TRANG 3: TÀI KHOẢN ===============
    def hien_tai_khoan(self):
        self.lblTenTK.setText(self.ten_nguoi_dung)
        self.lblThongTinTK.setText(f"❤️ {len(self.lay_yeu_thich())} phim yêu thích")

    def doi_mat_khau(self):
        mk_cu = self.txtMkCu.text()
        mk_moi = self.txtMkMoi.text()
        mk_moi2 = self.txtMkMoi2.text()
        users = doc_json(FILE_USERS, {})

        if mk_cu == "" or mk_moi == "" or mk_moi2 == "":
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập đầy đủ thông tin!")
        elif users.get(self.ten_nguoi_dung) != mk_cu:
            QMessageBox.warning(self, "Lỗi", "Mật khẩu cũ không đúng!")
        elif mk_moi != mk_moi2:
            QMessageBox.warning(self, "Lỗi", "Mật khẩu mới nhập lại không khớp!")
        else:
            users[self.ten_nguoi_dung] = mk_moi
            ghi_json(FILE_USERS, users)
            self.txtMkCu.clear()
            self.txtMkMoi.clear()
            self.txtMkMoi2.clear()
            QMessageBox.information(self, "Thành công", "🔑 Đã đổi mật khẩu!")


# ==================== CHẠY CHƯƠNG TRÌNH ====================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")       # Giao diện giống nhau trên mọi máy (kể cả chế độ tối)
    doc_json(FILE_USERS, {})     # Tạo file nếu chưa có
    doc_json(FILE_MOVIES, [])
    doc_json(FILE_FAV, {})
    mo_cua_so(LoginWindow())     # Màn hình đầu tiên là Đăng nhập
    sys.exit(app.exec())
