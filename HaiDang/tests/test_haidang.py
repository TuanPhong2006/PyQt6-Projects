"""Automated tests for HaiDang nutrition logic, SQLite persistence, and PyQt6 UI."""

from __future__ import annotations

import os
from pathlib import Path
import random
import sys

import pytest

# Ensure HaiDang project is importable regardless of test runner cwd
PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox  # noqa: E402

from database import Database  # noqa: E402
from login import Login  # noqa: E402
from nutrition import (  # noqa: E402
    MEAL_TYPES,
    calculate_bmi,
    calculate_bmr,
    calculate_calorie_plan,
    generate_meal_plan,
    normalize_meal_type,
    validate_metrics,
)
from screens import ForgotPasswordDialog, FoodBankWindow, MenuWindow, RegisterWindow  # noqa: E402


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture()
def db(tmp_path: Path) -> Database:
    return Database(tmp_path / "test_haidang.db")


# --- Nutrition tests ---


def test_validate_metrics_accepts_comma_and_valid_ranges() -> None:
    w, h, age = validate_metrics("65,5", "172", "24")
    assert w == 65.5
    assert h == 172.0
    assert age == 24


@pytest.mark.parametrize(
    "w,h,age",
    [
        ("abc", "170", "25"),
        ("65", "90", "25"),
        ("65", "170", "25.5"),
        ("15", "170", "25"),
    ],
)
def test_validate_metrics_rejects_invalid(w: str, h: str, age: str) -> None:
    with pytest.raises(ValueError):
        validate_metrics(w, h, age)


def test_calorie_plan_and_bmr() -> None:
    bmi, cat = calculate_bmi(68, 175)
    assert bmi == 22.2
    assert cat == "Bình thường"

    bmr_male = calculate_bmr(70, 175, 25, "Nam")
    bmr_female = calculate_bmr(70, 175, 25, "Nữ")
    assert bmr_male > bmr_female

    plan_lose = calculate_calorie_plan(70, 175, 25, "Nam", "tập 3-5 buổi/tuần", "Giảm cân")
    plan_gain = calculate_calorie_plan(70, 175, 25, "Nam", "tập 3-5 buổi/tuần", "Tăng cân")
    assert plan_lose.target_calories == plan_lose.tdee - 400
    assert plan_gain.target_calories == plan_gain.tdee + 400
    assert plan_lose.protein_g > 0 and plan_lose.carbs_g > 0 and plan_lose.fat_g > 0


def test_generate_meal_plan_covers_four_meals_and_varies(db: Database) -> None:
    foods = db.list_foods()
    menu1 = generate_meal_plan(foods, 2000, rng=random.Random(1))
    assert [m.meal_type for m in menu1.meals] == list(MEAL_TYPES)
    assert 1400 <= menu1.total_calories <= 2600

    menu2 = generate_meal_plan(foods, 2000, previous_signature=menu1.signature, rng=random.Random(2))
    assert menu2.signature != menu1.signature


def test_normalize_meal_type() -> None:
    assert normalize_meal_type("bữa tối") == "Bữa tối"


# --- Database tests ---


def test_user_auth_and_password_reset(db: Database) -> None:
    uid = db.register_user("minhanh", "minhanh@gmail.com", "pass123")
    assert uid > 0

    with pytest.raises(ValueError):
        db.register_user("MinhAnh", "other@gmail.com", "pass123")

    user = db.authenticate_user("minhanh", "pass123")
    assert user is not None and user["username"] == "minhanh"
    assert db.authenticate_user("minhanh", "wrong") is None

    code = db.create_recovery_code(uid)
    assert len(code) == 6 and code.isdigit()

    with pytest.raises(ValueError):
        db.reset_password("minhanh", "wrong@gmail.com", code, "newpass")
    # Đúng tên và Gmail nhưng sai mã khôi phục -> không được đổi
    wrong_code = "000000" if code != "000000" else "111111"
    with pytest.raises(ValueError):
        db.reset_password("minhanh", "minhanh@gmail.com", wrong_code, "newpass")

    db.reset_password("minhanh", "minhanh@gmail.com", code, "newpass")
    assert db.authenticate_user("minhanh", "pass123") is None
    assert db.authenticate_user("minhanh", "newpass") is not None


def test_profile_foods_and_logs(db: Database) -> None:
    uid = db.register_user("tester", "tester@gmail.com", "secret")
    db.save_profile(uid, 62.5, 168.0, 23, "Nữ", "Giữ cân", "tập 1-3 buổi/tuần")
    prof = db.get_profile(uid)
    assert prof is not None and prof["weight_kg"] == 62.5

    initial_count = len(db.list_foods())
    assert initial_count >= 20

    food_id = db.add_food("Bánh cuốn nóng", "Bữa sáng", "350", user_id=uid)
    assert len(db.list_foods(keyword="Bánh cuốn")) == 1
    other_uid = db.register_user("other", "other@gmail.com", "secret")
    assert db.delete_food(food_id, other_uid) is False  # không xoá được món của người khác
    assert db.delete_food(food_id, uid) is True
    assert len(db.list_foods()) == initial_count

    log_id = db.add_daily_log(uid, "Bữa sáng", "Phở bò tái", 430)
    logs = db.get_daily_logs(uid)
    assert len(logs) == 1 and logs[0]["calories"] == 430
    assert db.delete_daily_log(log_id, uid) is True
    assert db.get_daily_logs(uid) == []


# --- PyQt6 UI smoke tests ---


def test_ui_screens_load_and_interact(qapp: QApplication, db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "question", lambda *args, **kwargs: QMessageBox.StandardButton.Yes)

    # Registration flow
    returned: list[str | None] = []
    reg = RegisterWindow(db, on_back=returned.append)
    assert not reg.lbl_hero_img.pixmap().isNull()
    reg.lineEdit_3.setText("gui@gmail.com")
    reg.lineEdit.setText("guiuser")
    reg.lineEdit_2.setText("123456")
    reg.lineEdit_confirm.setText("123456")
    reg.handle_register()
    assert returned == ["guiuser"]

    # Login screen
    login = Login(db=db)
    assert not login.lbl_hero_img.pixmap().isNull()
    login.lineEdit.setText("guiuser")
    login.lineEdit_2.setText("123456")
    login.handle_login()
    assert login.menu_window is not None

    menu_win: MenuWindow = login.menu_window
    menu_win.lineEdit.setText("65")
    menu_win.lineEdit_2.setText("172")
    menu_win.lineEdit_3.setText("24")
    menu_win.handle_calculate_and_generate()

    assert menu_win.current_plan is not None
    assert menu_win.current_menu is not None
    assert menu_win.table_menu.rowCount() == 4
    assert not menu_win.table_menu.item(0, 1).icon().isNull()
    first_sig = menu_win.current_menu.signature

    menu_win.handle_shuffle_menu()
    assert menu_win.current_menu.signature != first_sig

    # Log first meal row
    menu_win.table_menu.selectRow(0)
    menu_win.handle_log_selected_meal()
    assert menu_win.progress_daily.value() > 0

    # Food bank window
    food_win = FoodBankWindow(db, {"id": 1, "username": "guiuser"}, on_back=lambda: None)
    assert not food_win.lbl_meal_preview.pixmap().isNull()
    assert not food_win.table_foods.item(0, 0).icon().isNull()
    before_rows = food_win.table_foods.rowCount()
    food_win.lineEdit.setText("Sinh tố xoài")
    food_win.lineEdit_2.setText("210")
    food_win.handle_add_food()
    assert food_win.table_foods.rowCount() == before_rows + 1

    food_win.line_search.setText("Sinh tố xoài")
    assert food_win.table_foods.rowCount() == 1
    food_win.table_foods.selectRow(0)
    food_win.handle_delete_food()
    assert food_win.table_foods.rowCount() == 0

    menu_win.close()
    food_win.close()
    login.close()


def test_forgot_dialog_reset_logs_and_csv_export(
    qapp: QApplication, db: Database, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "question", lambda *args, **kwargs: QMessageBox.StandardButton.Yes)

    uid = db.register_user("csvuser", "csv@gmail.com", "oldpass")
    code = db.create_recovery_code(uid)
    dialog = ForgotPasswordDialog(db)
    dialog.input_username.setText("csvuser")
    dialog.input_email.setText("csv@gmail.com")
    dialog.input_code.setText(code)
    dialog.input_new_pw.setText("newpass123")
    dialog.input_confirm_pw.setText("newpass123")
    dialog._handle_submit()
    assert db.authenticate_user("csvuser", "newpass123") is not None

    menu_win = MenuWindow(db, {"id": uid, "username": "csvuser"}, on_logout=lambda: None)
    menu_win.lineEdit.setText("60")
    menu_win.lineEdit_2.setText("165")
    menu_win.lineEdit_3.setText("22")
    menu_win.handle_calculate_and_generate()

    menu_win.table_menu.selectRow(0)
    menu_win.handle_log_selected_meal()
    assert len(db.get_daily_logs(uid)) == 1
    menu_win.handle_reset_logs()
    assert db.get_daily_logs(uid) == []
    assert menu_win.progress_daily.value() == 0

    out_csv = tmp_path / "exported.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: (str(out_csv), "CSV Files (*.csv)"))
    menu_win.handle_export_csv()
    content = out_csv.read_text(encoding="utf-8-sig")
    assert "Bữa ăn,Món gợi ý,Calo (kcal)" in content
    assert "Tổng thực đơn" in content
    menu_win.close()


# --- Kiểm tra các lỗi đã sửa ---


def test_search_vietnamese_uppercase(db: Database) -> None:
    # "Đậu hũ..." phải tìm được bằng "đậu" (chữ thường có dấu)
    assert len(db.list_foods(keyword="đậu")) == 1
    assert len(db.list_foods(keyword="ĐẬU")) == 1


def test_duplicate_food_vietnamese_case(db: Database) -> None:
    with pytest.raises(ValueError):
        db.add_food("đậu hũ sốt cà chua, canh rau ngót & 1 chén cơm", "Bữa tối", "400")


def test_cannot_delete_default_food(db: Database) -> None:
    uid = db.register_user("tester", "tester@gmail.com", "secret")
    default_food = db.list_foods()[0]
    assert db.delete_food(default_food["id"], uid) is False


def test_default_foods_not_reseeded(tmp_path: Path) -> None:
    path = tmp_path / "seed.db"
    db = Database(path)
    uid = db.register_user("tester", "tester@gmail.com", "secret")
    with db._connect() as conn:
        conn.execute("DELETE FROM foods")
    # Mở lại database: món mặc định không được tự thêm lại
    assert Database(path).list_foods() == []


def test_empty_meal_cannot_be_logged(db: Database) -> None:
    uid = db.register_user("tester", "tester@gmail.com", "secret")
    with pytest.raises(ValueError):
        db.add_daily_log(uid, "Bữa sáng", "Chưa có món trong kho", 0)


def test_clear_daily_logs(db: Database) -> None:
    uid = db.register_user("tester", "tester@gmail.com", "secret")
    db.add_daily_log(uid, "Bữa sáng", "Phở bò tái", 430)
    db.add_daily_log(uid, "Bữa trưa", "Bún chả Hà Nội", 580)
    assert db.clear_daily_logs(uid) == 2
    assert db.get_daily_logs(uid) == []


def test_teen_plan_has_warning_and_no_deficit() -> None:
    plan = calculate_calorie_plan(60, 165, 15, "Nữ", "tập 1-3 buổi/tuần", "Giảm cân")
    assert plan.warning != ""
    assert plan.target_calories == plan.tdee  # không trừ 400 kcal
    assert plan.protein_g == 60  # 1 g đạm cho mỗi kg cân nặng

    adult = calculate_calorie_plan(60, 165, 25, "Nữ", "tập 1-3 buổi/tuần", "Giữ cân")
    assert adult.warning == ""
    # Tổng calo của đạm + tinh bột + béo xấp xỉ calo mục tiêu
    total = adult.protein_g * 4 + adult.carbs_g * 4 + adult.fat_g * 9
    assert abs(total - adult.target_calories) <= 10


def test_age_error_message() -> None:
    with pytest.raises(ValueError, match="số nguyên"):
        validate_metrics("60", "165", "15.5")


def test_ui_empty_meal_does_not_crash(qapp: QApplication, db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    warnings: list = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args[1]))
    uid = db.register_user("tester", "tester@gmail.com", "secret")
    with db._connect() as conn:
        conn.execute("DELETE FROM foods WHERE meal_type = 'Bữa sáng'")

    win = MenuWindow(db, {"id": uid, "username": "tester"}, on_logout=lambda: None)
    win.lineEdit.setText("60")
    win.lineEdit_2.setText("165")
    win.lineEdit_3.setText("20")
    win.handle_calculate_and_generate()
    win.table_menu.selectRow(0)  # dòng Bữa sáng đang trống
    win.handle_log_selected_meal()
    assert db.get_daily_logs(uid) == []
    assert warnings == ["Bữa chưa có món"]
    win.close()


def test_windows_fit_small_screen(qapp: QApplication, db: Database) -> None:
    # Màn hình laptop 1366x768 chỉ còn khoảng 720px chiều cao sau khi trừ taskbar và thanh tiêu đề
    uid = db.register_user("tester", "tester@gmail.com", "secret")
    user = {"id": uid, "username": "tester"}
    for win in (Login(db=db), MenuWindow(db, user, lambda: None), FoodBankWindow(db, user, lambda: None)):
        assert win.height() <= 720
        win.close()


# --- Trang Lịch sử ăn uống và Theo dõi cân nặng ---


def test_daily_totals_last_7_days(db: Database) -> None:
    from datetime import date, timedelta

    uid = db.register_user("tester", "tester@gmail.com", "secret")
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    db.add_daily_log(uid, "Bữa sáng", "Phở bò tái", 430)
    db.add_daily_log(uid, "Bữa trưa", "Bún chả Hà Nội", 580, log_date=yesterday)
    db.add_daily_log(uid, "Bữa tối", "Bún riêu cua thanh đạm", 430, log_date=yesterday)

    totals = db.get_daily_totals(uid, days=7)
    assert len(totals) == 7
    assert totals[0] == {"date": date.today().isoformat(), "calories": 430}
    assert totals[1] == {"date": yesterday, "calories": 1010}
    assert totals[2]["calories"] == 0


def test_weight_logs_one_per_day_and_update_profile(db: Database) -> None:
    uid = db.register_user("tester", "tester@gmail.com", "secret")
    db.save_profile(uid, 60, 165, 15, "Nữ", "Giữ cân", "tập 1-3 buổi/tuần")

    db.save_weight(uid, "59,5", log_date="2026-12-01")
    db.save_weight(uid, "59", log_date="2026-12-08")
    db.save_weight(uid, "58.8", log_date="2026-12-08")  # cùng ngày -> ghi đè
    logs = db.get_weight_logs(uid)
    assert [log["weight_kg"] for log in logs] == [59.5, 58.8]
    assert db.get_profile(uid)["weight_kg"] == 58.8

    with pytest.raises(ValueError):
        db.save_weight(uid, "abc")
    with pytest.raises(ValueError):
        db.save_weight(uid, "5")

    assert db.delete_weight_log(logs[0]["id"], uid) is True
    assert len(db.get_weight_logs(uid)) == 1


def test_ui_history_and_weight_pages(qapp: QApplication, db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    from screens import HistoryWindow, WeightWindow

    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "question", lambda *args, **kwargs: QMessageBox.StandardButton.Yes)
    uid = db.register_user("tester", "tester@gmail.com", "secret")
    user = {"id": uid, "username": "tester"}
    db.save_profile(uid, 60, 165, 15, "Nữ", "Giữ cân", "tập 1-3 buổi/tuần")
    db.add_daily_log(uid, "Bữa sáng", "Phở bò tái", 430)

    # Trang lịch sử: hôm nay có 1 bữa, xoá đi thì còn 0
    history = HistoryWindow(db, user, 1900, on_back=lambda: None)
    assert history.table_days.rowCount() == 7
    assert history.table_days.item(0, 2).text() == "Ăn thiếu"
    assert history.table_detail.rowCount() == 1
    history.table_detail.selectRow(0)
    history.handle_delete_log()
    assert history.table_detail.rowCount() == 0
    assert db.get_daily_logs(uid) == []
    history.close()

    # Trang cân nặng: lưu cân nặng, bảng và ô tổng kết cập nhật
    weight = WeightWindow(db, user, on_back=lambda: None)
    weight.lineEdit_weight.setText("58,5")
    weight.handle_save_weight()
    assert weight.table_weights.rowCount() == 1
    assert "58.5" in weight.lbl_latest.text()  # "Gần nhất: 58.5 kg, ..."
    assert "Bình thường" in weight.lbl_bmi_now.text()

    # Quay về menu chính: ô cân nặng tự cập nhật số mới
    menu = MenuWindow(db, user, on_logout=lambda: None)
    menu.open_weight()
    menu.child_window.btn_back.click()
    assert menu.lineEdit.text() == "58.5"
    weight.close()
    menu.close()
