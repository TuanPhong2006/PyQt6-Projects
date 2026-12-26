# HƯỚNG DẪN – ỨNG DỤNG QUẢN LÝ PHIM (PyQt6 + Qt Designer)

## 1. Cấu trúc thư mục

```
KhanhNam/
├── main.py        ← Code chính (3 class: LoginWindow, RegisterWindow, MainWindow)
├── login.ui       ← Giao diện Đăng nhập
├── register.ui    ← Giao diện Đăng ký
├── main.ui        ← Giao diện màn hình chính (4 trang)
├── users.json     ← Lưu tài khoản  (dạng {"tên": "mật khẩu"})
├── movies.json    ← Lưu danh sách phim (có sẵn 3 phim mẫu)
├── favorites.json ← Lưu phim yêu thích của từng người (dạng {"tên": ["P01", "P03"]})
└── HUONG_DAN.md   ← File bạn đang đọc
```

> Nếu lỡ xóa các file `.json`, chương trình sẽ **tự tạo lại**.

**Màn hình chính có 4 trang**, chuyển qua lại bằng menu trên thanh tiêu đề:

| Trang | Làm được gì |
|---|---|
| 🎬 Quản lý phim | Thêm / Sửa / Xóa / Tìm / Lọc phim, 4 thẻ thống kê nhanh, nút ❤️ thêm vào Yêu thích |
| ❤️ Yêu thích | Danh sách phim yêu thích **riêng của từng tài khoản**, nút 💔 Bỏ yêu thích |
| 📊 Thống kê | Biểu đồ thanh số phim theo thể loại, Top 5 phim điểm cao (🥇🥈🥉), phim mới nhất / cũ nhất / điểm thấp nhất |
| 👤 Tài khoản | Xem tên, số phim yêu thích, **đổi mật khẩu** |

---

## 2. Cài đặt

Mở PowerShell / CMD và gõ:

```
pip install PyQt6 pyqt6-tools
```

**Mở Qt Designer** (chọn 1 trong các cách):

- Cách 1: `pyqt6-tools designer`
- Cách 2 (nếu cách 1 lỗi – `pyqt6-tools` hay lỗi với Python mới): `pip install PySide6` rồi gõ `pyside6-designer`.
  File .ui tạo bằng PySide6 Designer vẫn dùng bình thường với PyQt6.
- Cách 3: Tải bản Qt Designer cài riêng tại trang *build-system.fman.io/qt-designer-download*.

---

## 3. Chạy chương trình

```
cd đường_dẫn_tới\KhanhNam
python main.py
```

Lần đầu chưa có tài khoản → bấm **"Chưa có tài khoản? Đăng ký ngay"** → đăng ký → đăng nhập.

---

## 4. Tự thiết kế bằng Qt Designer (kéo thả)

> Nếu không muốn tự kéo thả, bạn **dùng luôn 3 file .ui có sẵn** trong thư mục (đó chính là nội dung XML).
> Mở file .ui bằng Notepad sẽ thấy XML; mở bằng Qt Designer sẽ thấy giao diện.

### Thao tác chung
1. Mở Qt Designer → chọn **Widget** (không chọn Main Window) → **Create**.
2. Kéo widget từ hộp **Widget Box** (bên trái) thả vào form.
3. Chọn widget → ở **Property Editor** (bên phải) sửa:
   - `objectName` – tên để code gọi tới (**phải đặt đúng như bảng dưới**).
   - `text` – chữ hiển thị.
   - `placeholderText` – chữ mờ gợi ý trong ô nhập.
4. Thêm màu: chuột phải vào nền form → **Change styleSheet...** → dán CSS (xem mục 4.4).
5. `Ctrl + S` lưu file vào thư mục `KhanhNam` với đúng tên.

### 4.1. login.ui (form 420 × 500) – nền tím hồng, thẻ trắng ở giữa

1. Kéo một **Frame** vào giữa form, đặt objectName = `frmCard` (340 × 420). Đây là "tấm thẻ" màu trắng.
2. Kéo các widget dưới đây **thả vào bên trong** `frmCard`:

| Widget kéo vào | objectName | Thuộc tính cần sửa |
|---|---|---|
| Label | `lblIcon` | text = 🎬, alignment = AlignHCenter, font cỡ 38 |
| Label | `lblTitle` | text = ĐĂNG NHẬP, alignment = AlignHCenter |
| Label | `lblSub` | text = Chào mừng bạn đến với Movie Zone! |
| Label | `lblUsername` | text = 👤 Tên đăng nhập |
| Line Edit | `txtUsername` | placeholderText = Nhập tên đăng nhập |
| Label | `lblPassword` | text = 🔒 Mật khẩu |
| Line Edit | `txtPassword` | **echoMode = Password** (để hiện dấu ●) |
| Push Button | `btnLogin` | text = 🚀 ĐĂNG NHẬP |
| Push Button | `btnGoRegister` | text = Chưa có tài khoản? Đăng ký ngay |

> Mẹo gõ emoji: nhấn phím **Windows + .** (dấu chấm) để mở bảng emoji.

### 4.2. register.ui (form 420 × 570) – nền xanh lá chuyển vàng

Giống login.ui: Frame `frmCard` rồi thả vào trong:

| Widget | objectName | Thuộc tính |
|---|---|---|
| Label | `lblIcon` | text = 🍿 |
| Label | `lblTitle` | text = ĐĂNG KÝ |
| Line Edit | `txtUsername` | |
| Line Edit | `txtPassword` | echoMode = Password |
| Line Edit | `txtConfirm` | echoMode = Password |
| Push Button | `btnRegister` | text = ✨ ĐĂNG KÝ |
| Push Button | `btnGoLogin` | text = Đã có tài khoản? Đăng nhập |

(Thêm các Label "👤 Tên đăng nhập", "🔒 Mật khẩu", "🔁 Nhập lại mật khẩu" phía trên mỗi ô.)

### 4.3. main.ui (form 1100 × 720)

Màn hình gồm **thanh tiêu đề** ở trên và một **Stacked Widget** (chồng nhiều trang lên nhau, mỗi lúc chỉ hiện 1 trang) ở dưới.

**Thanh tiêu đề** – Frame `frmHeader` (rộng hết form, cao 70), bên trong có:

| Widget | objectName | Thuộc tính |
|---|---|---|
| Label | `lblWelcome` | text = 🎬 Xin chào, ... |
| Push Button | `btnNavPhim` | text = 🎬 Quản lý phim, **checkable ✔, checked ✔, autoExclusive ✔** |
| Push Button | `btnNavYeuThich` | text = ❤️ Yêu thích, checkable ✔, autoExclusive ✔ |
| Push Button | `btnNavThongKe` | text = 📊 Thống kê, checkable ✔, autoExclusive ✔ |
| Push Button | `btnNavTaiKhoan` | text = 👤 Tài khoản, checkable ✔, autoExclusive ✔ |
| Push Button | `btnLogout` | text = 🚪 Đăng xuất |

> `checkable` + `autoExclusive`: nút bấm vào thì "sáng" lên và các nút khác tự tắt, giống nút radio.

**Stacked Widget** – kéo **Stacked Widget** vào (x=0, y=70, 1100 × 650), objectName = `stackTrang`.
- Mặc định có 2 trang. Chuột phải vào nó → **Insert Page → After Current Page** để có đủ **4 trang**.
- Chuyển giữa các trang trong Designer bằng 2 mũi tên nhỏ ở góc trên phải của Stacked Widget.
- Đặt objectName cho 4 trang: `pageQuanLy`, `pageYeuThich`, `pageThongKe`, `pageTaiKhoan` (xem ở **Object Inspector**).

---

#### TRANG 0 – `pageQuanLy` (Quản lý phim)

**② 4 thẻ thống kê** – 4 Frame `card1`, `card2`, `card3`, `card4` (mỗi thẻ 250 × 85). Trong mỗi thẻ có 1 Label tiêu đề (tên tùy ý) và 1 Label số liệu:

| Thẻ | Label tiêu đề | Label số liệu (objectName) |
|---|---|---|
| `card1` | 🎞️ Tổng số phim | `lblTongPhim` |
| `card2` | ⭐ Điểm trung bình | `lblDiemTB` |
| `card3` | 🏆 Phim hay nhất | `lblPhimHay` |
| `card4` | 🎭 Thể loại nhiều nhất | `lblTheLoaiNhieu` |

**③ Khung nhập** – Frame `frmNhap`, bên trong có:

| Widget | objectName | Thuộc tính |
|---|---|---|
| Line Edit | `txtMaPhim` | placeholderText = VD: P01 |
| Line Edit | `txtTenPhim` | |
| Combo Box | `cboTheLoai` | Nháy đúp → bấm **+** thêm: Hành động, Hài, Tình cảm, Kinh dị, Hoạt hình, Khoa học viễn tưởng |
| Spin Box | `spnNam` | minimum = 1900, maximum = 2100, value = 2024 |
| Line Edit | `txtDaoDien` | |
| Spin Box | `spnDanhGia` | minimum = 1, maximum = 10, value = 5, suffix = " ⭐" |
| Push Button | `btnThem` | text = ➕ Thêm |
| Push Button | `btnSua` | text = ✏️ Sửa |
| Push Button | `btnXoa` | text = 🗑️ Xóa |
| Push Button | `btnLamMoi` | text = 🔄 Làm mới |
| Push Button | `btnYeuThich` | text = ❤️ Yêu thích |

(Thêm các Label "Mã phim:", "Tên phim:"... bên cạnh mỗi ô nhập.)

**④ Tìm kiếm + Lọc**

| Widget | objectName | Thuộc tính |
|---|---|---|
| Line Edit | `txtTimKiem` | placeholderText = 🔍 Nhập tên phim cần tìm... |
| Push Button | `btnTimKiem` | text = 🔍 Tìm |
| Label | `lblLoc` | text = 🎭 Lọc theo thể loại: |
| Combo Box | `cboLoc` | Thêm: **Tất cả**, rồi 6 thể loại như trên |

**⑤ Bảng** – Table Widget `tblPhim`: nháy đúp → tab **Columns** → thêm 6 cột: Mã phim, Tên phim, Thể loại, Năm, Đạo diễn, Đánh giá. Sửa thêm: editTriggers = NoEditTriggers, selectionBehavior = SelectRows, selectionMode = SingleSelection, alternatingRowColors = ✔.

#### TRANG 1 – `pageYeuThich` (Phim yêu thích)

| Widget | objectName | Thuộc tính |
|---|---|---|
| Label | `lblYTTitle` | text = ❤️ Phim yêu thích của bạn |
| Label | `lblYTSub` | text = Mẹo: ở trang Quản lý phim... |
| Table Widget | `tblYeuThich` | 5 cột: Mã phim, Tên phim, Thể loại, Năm, Đánh giá (sửa giống `tblPhim`) |
| Push Button | `btnBoThich` | text = 💔 Bỏ yêu thích |
| Label | `lblSoYT` | text = Tổng: 0 phim |

#### TRANG 2 – `pageThongKe` (Thống kê)

- Frame `frmTheLoai` (bên trái): 6 cặp **Label + Progress Bar**:

| Label (text) | Progress Bar (objectName) |
|---|---|
| `lblTL0` = 💥 Hành động | `barTL0` |
| `lblTL1` = 😂 Hài | `barTL1` |
| `lblTL2` = 💕 Tình cảm | `barTL2` |
| `lblTL3` = 👻 Kinh dị | `barTL3` |
| `lblTL4` = 🧸 Hoạt hình | `barTL4` |
| `lblTL5` = 🚀 Khoa học viễn tưởng | `barTL5` |

  (Thứ tự phải giống list `THE_LOAI` trong main.py.)
- Frame `frmTop` (bên phải):

| Widget | objectName | Thuộc tính |
|---|---|---|
| Table Widget | `tblTop` | 3 cột: Hạng, Tên phim, Đánh giá; selectionMode = NoSelection |
| Label | `lblTKTong` | text = 🎞️ Tổng số phim: 0 |
| Label | `lblMoiNhat` | text = 🆕 Phim mới nhất: --- |
| Label | `lblCuNhat` | text = 🕰️ Phim cũ nhất: --- |
| Label | `lblDiemThap` | text = 😴 Phim điểm thấp nhất: --- |

#### TRANG 3 – `pageTaiKhoan` (Tài khoản)

Frame `frmTaiKhoan` ở giữa trang, bên trong:

| Widget | objectName | Thuộc tính |
|---|---|---|
| Label | `lblAvatar` | text = 😎 (font cỡ 46) |
| Label | `lblTenTK` | tên người dùng |
| Label | `lblThongTinTK` | text = ❤️ 0 phim yêu thích |
| Line Edit | `txtMkCu` | echoMode = Password |
| Line Edit | `txtMkMoi` | echoMode = Password |
| Line Edit | `txtMkMoi2` | echoMode = Password |
| Push Button | `btnDoiMk` | text = 💾 Lưu mật khẩu mới |

### 4.4. StyleSheet – bí quyết làm giao diện màu mè

Chuột phải vào nền form → **Change styleSheet...**. Toàn bộ styleSheet đầy đủ nằm sẵn trong các file .ui; mở file .ui bằng Designer là thấy. Vài "chiêu" chính:

```css
/* Chỉ tô màu cho đúng 1 widget: dùng dấu # + objectName */
#frmCard { background-color: #121212; border: 3px solid #d4af37; border-radius: 22px; }

/* Màu chuyển (gradient) vàng kim cho nút */
#btnLogin { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f9d976, stop:1 #e6a817); }

/* RÈM NHUNG ĐỎ của rạp phim: xen kẽ đỏ đậm – đỏ sáng nhiều lần (stop:0 → stop:1)
   sẽ tạo ra các nếp gấp như rèm sân khấu */
#LoginForm { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
    stop:0 #3d0000, stop:0.08 #8b0000, stop:0.16 #3d0000, stop:0.24 #8b0000, stop:0.32 #3d0000,
    stop:0.40 #8b0000, stop:0.48 #3d0000, stop:0.56 #8b0000, stop:0.64 #3d0000, stop:0.72 #8b0000,
    stop:0.80 #3d0000, stop:0.88 #8b0000, stop:1 #3d0000); }

/* Ô nhập đổi màu viền khi đang gõ */
QLineEdit:focus { border: 2px solid #ffd54f; }

/* Nút đổi màu khi rê chuột vào */
#btnLogin:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff6a88, stop:1 #6a11cb); }

/* Chữ trên mọi Label bên trong thẻ card1 có màu trắng */
#card1 QLabel { color: white; }
```

Muốn tìm màu gradient đẹp: tìm Google "uigradients" hoặc "webgradients" rồi chép 2 mã màu.

**Bảng màu "rạp chiếu phim" đang dùng:** nền đen `#0d0d0d` / `#161616` (phòng chiếu tối), đỏ nhung `#8b0000` (rèm, ghế), vàng kim `#d4af37` / `#ffd54f` (viền, chữ tiêu đề, nút chính), chữ kem `#f5e6c8` (như ánh đèn vàng).

Muốn nút có màu riêng (vd. nút Xóa màu đỏ): chuột phải vào nút → Change styleSheet → `background-color: #c62828;`

---

## 5. Giải thích code (để thuyết trình)

### Phần 1 – Thư viện và đường dẫn
- `uic.loadUi("login.ui", self)`: đọc file .ui và **dựng giao diện lên cửa sổ `self`**. Sau dòng này có thể gọi `self.txtUsername`, `self.btnLogin`... chính là các `objectName` đã đặt trong Designer.
- `THU_MUC`: thư mục chứa `main.py`, giúp chạy ở đâu cũng tìm thấy file .ui và .json.

### Phần 2 – Hàm đọc / ghi JSON
- `ghi_json(ten_file, du_lieu)`: dùng `json.dump` ghi dữ liệu ra file. `ensure_ascii=False` để giữ chữ tiếng Việt.
- `doc_json(ten_file, mac_dinh)`: nếu file chưa có thì **tạo mới** với giá trị mặc định (`{}` cho users, `[]` cho movies), rồi đọc bằng `json.load`.

### Phần 3 – Chuyển màn hình
- Hàm `mo_cua_so(cua_so_moi)`: đóng cửa sổ đang mở, mở cửa sổ mới. Biến toàn cục `cua_so_hien_tai` giữ cửa sổ để nó không bị Python tự xóa.

### Phần 4 – `LoginWindow` (Đăng nhập)
- `.clicked.connect(ham)`: khi bấm nút thì chạy hàm (gọi là **signal – slot**).
- `dang_nhap()`: lấy chữ trong ô bằng `.text()`, kiểm tra trống → kiểm tra `ten in users and users[ten] == mat_khau` → đúng thì mở `MainWindow`, sai thì báo lỗi bằng `QMessageBox.warning`.

### Phần 5 – `RegisterWindow` (Đăng ký)
- Kiểm tra 3 lỗi theo thứ tự bằng `if / elif`: bỏ trống → mật khẩu không khớp → tên đã tồn tại.
- Hợp lệ thì `users[ten] = mat_khau`, ghi file, quay về đăng nhập.

### Phần 6 – `MainWindow` (Quản lý phim)
- Mỗi phim là 1 **dictionary**: `{"ma", "ten", "the_loai", "nam", "dao_dien", "danh_gia"}`; tất cả phim nằm trong **list** `self.ds_phim`.
- `hien_thi_bang(danh_sach)`: xóa bảng, rồi với mỗi phim thêm 1 dòng (`insertRow`) và điền 6 ô (`setItem`). Ô Đánh giá được **tô màu** bằng `setBackground(QColor(...))`: xanh (≥ 8 điểm), vàng (5–7), đỏ (< 5).
- `tim_vi_tri(ma)`: duyệt list tìm phim có mã trùng, trả về vị trí, không thấy trả về -1.
- **Thêm**: kiểm tra trống, kiểm tra trùng mã → `append` → lưu file.
- **Sửa**: tìm vị trí theo mã → thay phim cũ bằng phim mới.
- **Xóa**: hỏi `QMessageBox.question`, nếu chọn Yes thì `pop(vi_tri)`.
- **Làm mới**: xóa trắng các ô nhập, hiện lại toàn bộ phim.
- **Tìm kiếm + Lọc theo thể loại** (`loc_va_tim`) – *chức năng mới*: một phim được hiện khi thỏa **cả 2 điều kiện**: tên có chứa từ khóa (đã đổi về chữ thường bằng `.lower()`) **và** thể loại đúng với ô Lọc (hoặc chọn "Tất cả"). Đổi ô Lọc là bảng tự lọc ngay nhờ sự kiện `currentTextChanged`.
- **Thống kê** (`cap_nhat_thong_ke`) – *chức năng mới*: tự cập nhật mỗi khi thêm/sửa/xóa:
  - Tổng số phim = `len(self.ds_phim)`.
  - Điểm trung bình = cộng dồn điểm bằng vòng `for` rồi chia cho số phim.
  - Phim hay nhất = duyệt list, giữ lại phim có điểm cao nhất (giống bài tìm số lớn nhất).
  - Thể loại nhiều nhất = dùng **dictionary đếm**: `dem[the_loai] = dem.get(the_loai, 0) + 1`, rồi lấy thể loại có số đếm lớn nhất.
- **Bấm vào dòng**: sự kiện `cellClicked` cho biết số dòng → lấy phim ở vị trí đó trong `self.ds_dang_hien` (danh sách đang hiện trên bảng) đưa lên các ô nhập.
- **Đăng xuất**: hỏi xác nhận rồi mở lại `LoginWindow`.
- `dien_bang(bang, cac_dong, cot_diem, diem)`: hàm **dùng chung** để điền dữ liệu và tô màu ô điểm cho cả 3 bảng (`tblPhim`, `tblYeuThich`, `tblTop`) – viết 1 lần, dùng nhiều lần, đỡ phải chép code.

### Phần 6b – Chuyển trang (`chuyen_trang`)
- `self.stackTrang.setCurrentIndex(so)` → hiện trang số `so` (0, 1, 2, 3) của Stacked Widget.
- 4 nút menu nối bằng `lambda: self.chuyen_trang(1)`... – `lambda` là cách viết **hàm ngắn 1 dòng**, ở đây dùng để "gửi kèm" số trang khi bấm nút.
- Mỗi lần mở trang thì gọi hàm cập nhật của trang đó, để dữ liệu luôn mới nhất.

### Phần 6c – Trang ❤️ Yêu thích
- `favorites.json` là dictionary: **khóa** = tên người dùng, **giá trị** = list mã phim → mỗi tài khoản có danh sách riêng.
- `lay_yeu_thich()` / `luu_yeu_thich()`: đọc / ghi list mã phim của người đang đăng nhập (`dict.get(ten, [])` trả về list rỗng nếu chưa có).
- `them_yeu_thich()`: kiểm tra đã chọn phim chưa, đã có trong list chưa → `append` → lưu.
- `bo_yeu_thich()`: `currentRow()` cho biết dòng đang chọn → `remove` mã phim đó → lưu → hiện lại.
- Khi hiện danh sách chỉ lấy phim **còn tồn tại** trong `ds_phim`, nên xóa phim ở trang chính thì trang Yêu thích cũng tự mất phim đó.

### Phần 6d – Trang 📊 Thống kê
- **Biểu đồ thanh**: với mỗi thể loại trong `THE_LOAI`, đếm số phim bằng vòng `for`, rồi `setMaximum(tổng số phim)` và `setValue(số đếm)` cho Progress Bar → thanh càng dài là càng nhiều phim.
- **Top 5**: `sorted(ds, key=lambda phim: phim["danh_gia"], reverse=True)` sắp xếp phim theo điểm **từ cao xuống thấp**, `[:5]` lấy 5 phim đầu. Phim cuối danh sách (`[-1]`) là phim điểm thấp nhất.
- **Mới nhất / cũ nhất**: duyệt list, so sánh năm – giống bài tìm số lớn nhất / nhỏ nhất.

### Phần 6e – Trang 👤 Tài khoản
- `doi_mat_khau()`: kiểm tra lần lượt: bỏ trống → mật khẩu cũ sai → mật khẩu mới nhập lại không khớp → hợp lệ thì ghi mật khẩu mới vào `users.json`.

### Phần 7 – Chạy chương trình
- `QApplication`: bắt buộc phải có trong mọi ứng dụng PyQt.
- `app.setStyle("Fusion")`: giao diện giống nhau trên mọi máy (kể cả máy bật chế độ tối).
- `app.exec()`: vòng lặp chờ người dùng thao tác cho đến khi tắt chương trình.

---

## 6. Lưu ý
- Mật khẩu đang lưu dạng chữ thường trong `users.json` cho dễ hiểu. Ứng dụng thật sẽ mã hóa mật khẩu (ví dụ dùng `hashlib`) – có thể nêu ý này khi thuyết trình như "hướng phát triển".
- Muốn đổi danh sách thể loại: sửa trong Qt Designer (nháy đúp vào ComboBox).
