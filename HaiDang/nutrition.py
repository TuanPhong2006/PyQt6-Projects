"""Phần TÍNH TOÁN của HaiDang: BMI, BMR, TDEE, lượng calo mục tiêu và tạo thực đơn.

File này KHÔNG dùng giao diện, nên có thể kiểm tra (test) riêng.
Ghi chú: các phần như `: int`, `-> str` sau tên biến/hàm chỉ là GHI CHÚ KIỂU DỮ LIỆU
cho dễ đọc, Python không bắt buộc và không ảnh hưởng khi chạy.
"""

from dataclasses import dataclass
import random
import re

# ===================== CÁC HẰNG SỐ (giá trị cố định) =====================

# 4 bữa ăn trong ngày, theo đúng thứ tự hiển thị
MEAL_TYPES = ("Bữa sáng", "Bữa trưa", "Bữa phụ", "Bữa tối")

# Mỗi bữa chiếm bao nhiêu phần trăm tổng calo trong ngày (cộng lại = 100%)
MEAL_SHARES = {
    "Bữa sáng": 0.25,
    "Bữa trưa": 0.35,
    "Bữa phụ": 0.10,
    "Bữa tối": 0.30,
}

# Hệ số vận động: càng vận động nhiều thì cơ thể càng tiêu hao nhiều calo
ACTIVITY_FACTORS = {
    "làm việc văn phòng, ít tập": 1.2,
    "tập 1-3 buổi/tuần": 1.375,
    "tập 3-5 buổi/tuần": 1.55,
    "tập 6-7 buổi/tuần": 1.725,
    "lao động nặng, vận động viên": 1.9,
}

# Mục tiêu: giảm cân thì ăn bớt 400 kcal, tăng cân thì ăn thêm 400 kcal
GOAL_ADJUSTMENTS = {
    "Giảm cân": -400,
    "Giữ cân": 0,
    "Tăng cân": 400,
}

# Mẫu kiểm tra email: có chữ, rồi @, rồi tên miền, rồi dấu chấm và đuôi (vd: ten@gmail.com)
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


# ===================== CÁC "KHUÔN" LƯU DỮ LIỆU =====================
# @dataclass giúp tạo nhanh một kiểu dữ liệu gồm nhiều trường (giống một phiếu ghi).
# frozen=True nghĩa là tạo xong thì không sửa được nữa (tránh sửa nhầm).


@dataclass(frozen=True)
class CaloriePlan:
    """Kết quả tính toán: chỉ số cơ thể và lượng calo/dinh dưỡng nên ăn mỗi ngày."""

    bmi: float
    bmi_category: str
    bmr: int
    tdee: int
    target_calories: int
    protein_g: int
    carbs_g: int
    fat_g: int
    warning: str = ""  # Lời nhắc thêm (ví dụ cho người dưới 18 tuổi), rỗng nếu không có


@dataclass(frozen=True)
class MealSelection:
    """Một bữa ăn trong thực đơn: tên bữa, các món được chọn và tổng calo."""

    meal_type: str
    food_names: tuple
    calories: int

    @property
    def display_name(self) -> str:
        # Ghép tên các món bằng dấu " + " để hiển thị, vd: "Phở bò + Sữa chua"
        return " + ".join(self.food_names)


@dataclass(frozen=True)
class DailyMenu:
    """Thực đơn cả ngày gồm 4 bữa."""

    meals: tuple
    total_calories: int
    target_calories: int

    @property
    def signature(self) -> tuple:
        # "Chữ ký" của thực đơn: dùng để so sánh 2 thực đơn có giống hệt nhau không
        return tuple((m.meal_type, m.food_names) for m in self.meals)


# ===================== KIỂM TRA DỮ LIỆU NHẬP VÀO =====================


def normalize_meal_type(meal_type: str) -> str:
    """Chuẩn hoá tên bữa ăn, vd 'bữa tối' -> 'Bữa tối'. Sai tên thì báo lỗi."""
    cleaned = meal_type.strip().lower()
    for name in MEAL_TYPES:
        if name.lower() == cleaned:
            return name
    raise ValueError(f"Bữa ăn không hợp lệ: {meal_type}")


def validate_email(email: str) -> str:
    """Kiểm tra email đúng định dạng, trả về email đã bỏ khoảng trắng 2 đầu."""
    cleaned = email.strip()
    if not EMAIL_PATTERN.match(cleaned):
        raise ValueError("Email không đúng định dạng (ví dụ: ten@gmail.com).")
    return cleaned


def validate_metrics(weight_raw, height_raw, age_raw) -> tuple:
    """Đổi cân nặng, chiều cao, tuổi từ chữ sang số và kiểm tra có hợp lý không."""
    # --- Cân nặng: cho phép gõ dấu phẩy (65,5) hoặc dấu chấm (65.5) ---
    try:
        weight = float(str(weight_raw).strip().replace(",", "."))
    except ValueError:
        raise ValueError("Cân nặng phải là một số hợp lệ (kg).")

    # --- Chiều cao ---
    try:
        height = float(str(height_raw).strip().replace(",", "."))
    except ValueError:
        raise ValueError("Chiều cao phải là một số hợp lệ (cm).")

    # --- Tuổi: chỉ chấp nhận số nguyên, isdigit() = "toàn chữ số" ---
    age_text = str(age_raw).strip()
    if not age_text.isdigit():
        raise ValueError("Tuổi phải là số nguyên (ví dụ: 15).")
    age = int(age_text)

    # --- Kiểm tra giới hạn hợp lý ---
    if not (20 <= weight <= 300):
        raise ValueError("Cân nặng phải nằm trong khoảng 20 - 300 kg.")
    if not (100 <= height <= 250):
        raise ValueError("Chiều cao phải nằm trong khoảng 100 - 250 cm.")
    if not (10 <= age <= 100):
        raise ValueError("Tuổi phải nằm trong khoảng 10 - 100.")

    return weight, height, age


# ===================== CÁC CÔNG THỨC TÍNH =====================


def calculate_bmi(weight_kg: float, height_cm: float) -> tuple:
    """Tính BMI = cân nặng / (chiều cao tính bằng mét)^2, kèm phân loại."""
    height_m = height_cm / 100
    bmi = round(weight_kg / (height_m * height_m), 1)

    # Phân loại theo bảng BMI của người lớn
    if bmi < 18.5:
        category = "Thiếu cân"
    elif bmi < 25:
        category = "Bình thường"
    elif bmi < 30:
        category = "Thừa cân"
    else:
        category = "Béo phì"
    return bmi, category


def calculate_bmr(weight_kg: float, height_cm: float, age: int, gender: str) -> float:
    """Tính BMR (calo cơ thể đốt khi nằm nghỉ) theo công thức Mifflin-St Jeor."""
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    gender = gender.strip().lower()
    if gender == "nam":
        return base + 5
    if gender == "nữ":
        return base - 161
    raise ValueError(f"Giới tính không hợp lệ: {gender}")


def calculate_calorie_plan(weight_kg, height_cm, age, gender, activity, goal) -> CaloriePlan:
    """Tính toàn bộ kế hoạch: BMI, BMR, TDEE, calo mục tiêu và lượng đạm/tinh bột/chất béo."""
    activity = activity.strip()
    goal = goal.strip()
    if activity not in ACTIVITY_FACTORS:
        raise ValueError(f"Mức độ vận động không hợp lệ: {activity}")
    if goal not in GOAL_ADJUSTMENTS:
        raise ValueError(f"Mục tiêu không hợp lệ: {goal}")

    # Bước 1: tính BMI, BMR và TDEE (TDEE = BMR x hệ số vận động)
    bmi, bmi_category = calculate_bmi(weight_kg, height_cm)
    bmr = calculate_bmr(weight_kg, height_cm, age, gender)
    tdee = bmr * ACTIVITY_FACTORS[activity]

    # Bước 2: điều chỉnh theo mục tiêu.
    # Người dưới 18 tuổi đang lớn, KHÔNG tự ý ăn bớt calo nên bỏ phần "-400".
    adjustment = GOAL_ADJUSTMENTS[goal]
    warning = ""
    if age < 18:
        warning = (
            "Bạn dưới 18 tuổi: công thức này dành cho người lớn nên kết quả chỉ để tham khảo. "
            "Hãy hỏi ý kiến bố mẹ hoặc bác sĩ trước khi thay đổi chế độ ăn."
        )
        if goal == "Giảm cân":
            adjustment = 0
            warning += " App không giảm calo cho người dưới 18 tuổi."

    # Bước 3: calo mục tiêu không được thấp hơn mức tối thiểu an toàn
    if gender.strip().lower() == "nam":
        min_calories = 1500
    else:
        min_calories = 1200
    target = max(min_calories, round(tdee + adjustment))

    # Bước 4: chia dinh dưỡng
    #  - Đạm (protein) tính theo cân nặng: dưới 18 tuổi 1.0 g/kg, từ 18 tuổi 1.2 g/kg
    #  - Chất béo (fat) chiếm 25% calo, 1 g chất béo = 9 kcal
    #  - Tinh bột (carb) là phần calo còn lại, 1 g đạm hoặc tinh bột = 4 kcal
    if age < 18:
        protein_g = round(weight_kg * 1.0)
    else:
        protein_g = round(weight_kg * 1.2)
    fat_g = round(target * 0.25 / 9)
    carbs_g = round((target - protein_g * 4 - fat_g * 9) / 4)

    return CaloriePlan(
        bmi=bmi,
        bmi_category=bmi_category,
        bmr=round(bmr),
        tdee=round(tdee),
        target_calories=target,
        protein_g=protein_g,
        carbs_g=carbs_g,
        fat_g=fat_g,
        warning=warning,
    )


# ===================== TẠO THỰC ĐƠN =====================


def _meal_options(foods: list, meal_target: float) -> list:
    """Liệt kê các lựa chọn cho 1 bữa: ăn 1 món, hoặc ghép 2 món khác nhau.

    foods là danh sách các cặp (tên món, calo). Kết quả được sắp xếp:
    lựa chọn nào có calo gần mức cần ăn của bữa đó nhất thì đứng đầu.
    """
    # Nếu bữa này chưa có món nào trong kho -> trả về 1 dòng báo trống (0 kcal)
    if not foods:
        return [(("Chưa có món trong kho",), 0)]

    # Mỗi món đứng riêng là một lựa chọn
    options = []
    for name, cal in foods:
        options.append(((name,), cal))

    # Ghép 2 món khác nhau, nhưng không vượt quá 145% mức calo của bữa
    for i in range(len(foods)):
        for j in range(i + 1, len(foods)):
            name1, cal1 = foods[i]
            name2, cal2 = foods[j]
            if cal1 + cal2 <= meal_target * 1.45:
                options.append(((name1, name2), cal1 + cal2))

    # Sắp xếp theo độ chênh lệch so với mức calo cần ăn (càng nhỏ càng tốt)
    options.sort(key=lambda option: abs(option[1] - meal_target))
    return options


def generate_meal_plan(foods, target_calories, previous_signature=None, rng=None) -> DailyMenu:
    """Tạo thực đơn 4 bữa có tổng calo gần với target_calories nhất.

    - previous_signature: chữ ký thực đơn cũ, để khi bấm "Đổi thực đơn" không ra lại y hệt.
    - rng: bộ sinh số ngẫu nhiên (chỉ dùng khi test cần kết quả cố định).
    """
    if rng is None:
        rng = random.Random()

    # Bước 1: chia các món trong kho theo từng bữa
    foods_by_meal = {meal: [] for meal in MEAL_TYPES}
    for food in foods:
        meal = normalize_meal_type(food["meal_type"])
        foods_by_meal[meal].append((food["name"], int(food["calories"])))

    # Bước 2: với mỗi bữa, giữ lại 5 lựa chọn có calo gần mức cần nhất
    best_options = {}
    for meal in MEAL_TYPES:
        meal_target = target_calories * MEAL_SHARES[meal]
        best_options[meal] = _meal_options(foods_by_meal[meal], meal_target)[:5]

    # Bước 3: thử ngẫu nhiên 120 lần, giữ lại thực đơn có tổng calo gần mục tiêu nhất
    best_menu = None
    first_menu = None
    for _ in range(120):
        meals = []
        total = 0
        for meal in MEAL_TYPES:
            names, cal = rng.choice(best_options[meal])
            meals.append(MealSelection(meal_type=meal, food_names=names, calories=cal))
            total += cal
        menu = DailyMenu(meals=tuple(meals), total_calories=total, target_calories=target_calories)

        if first_menu is None:
            first_menu = menu
        # Bỏ qua nếu trùng y hệt thực đơn cũ
        if previous_signature is not None and menu.signature == previous_signature:
            continue
        # Giữ lại thực đơn tốt hơn
        if best_menu is None or abs(total - target_calories) < abs(best_menu.total_calories - target_calories):
            best_menu = menu

    # Nếu kho quá ít món nên lần nào cũng trùng thực đơn cũ -> đành dùng thực đơn đầu tiên
    if best_menu is None:
        return first_menu
    return best_menu
