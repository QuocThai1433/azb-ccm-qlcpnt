"""Tiền và khối lượng bằng số nguyên (spec 000 R1, R2): không dùng số thực.

- Tiền VND: số nguyên đồng.
- Khối lượng: tối đa 3 chữ số thập phân, lưu bằng số nguyên "phần nghìn" (1,5 → 1500).
- Phần trăm: so sánh bằng số nguyên (nhân chéo), hiển thị bằng `Fraction`/`Decimal`.
"""
import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Any

from .errors import AppError


def _bad(field: str, text: str, status: int = 422) -> AppError:
    return AppError.from_key("validation", status=status, fields={field: text})


def parse_vnd(value: Any, field: str, allow_negative: bool = False) -> int:
    """Số tiền VND nguyên đồng. Chấp nhận số nguyên hoặc chuỗi chỉ có chữ số (có thể có dấu chấm ngăn nghìn)."""
    if isinstance(value, bool) or value is None:
        raise _bad(field, "Nhập số tiền, ví dụ 1500000.")
    if isinstance(value, int):
        number = value
    elif isinstance(value, float):
        if not value.is_integer():
            raise _bad(field, "Số tiền phải là số nguyên đồng, không có phần lẻ.")
        number = int(value)
    else:
        text = str(value).strip().replace(" ", "")
        if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", text):     # dấu chấm ngăn nghìn kiểu 1.234.567
            text = text.replace(".", "")
        elif "," in text and "." not in text:
            text = text.replace(",", ".")
        try:
            d = Decimal(text)
        except InvalidOperation:
            raise _bad(field, "Số tiền chưa đúng. Nhập số, ví dụ 1500000.") from None
        if d != d.to_integral_value():
            raise _bad(field, "Số tiền phải là số nguyên đồng, không có phần lẻ.")
        number = int(d)
    if number < 0 and not allow_negative:
        raise _bad(field, "Số tiền không được âm.")
    if abs(number) > 10 ** 15:
        raise _bad(field, "Số tiền quá lớn.")
    return number


def parse_milli(value: Any, field: str, allow_negative: bool = False) -> int:
    """Khối lượng tối đa 3 chữ số thập phân → số nguyên phần nghìn."""
    if value is None or isinstance(value, bool):
        raise _bad(field, "Nhập số, ví dụ 12,5.")
    try:
        d = Decimal(str(value).strip().replace(",", "."))
    except InvalidOperation:
        raise _bad(field, "Nhập số, ví dụ 12,5.") from None
    if not d.is_finite():
        raise _bad(field, "Nhập số, ví dụ 12,5.")
    if d != d.quantize(Decimal("0.001")):
        raise _bad(field, "Tối đa 3 chữ số thập phân.")
    if d < 0 and not allow_negative:
        raise _bad(field, "Giá trị không được âm.")
    milli = int(d * 1000)
    if abs(milli) > 10 ** 15:
        raise _bad(field, "Giá trị quá lớn.")
    return milli


def milli_to_str(milli: int) -> str:
    """1500 → '1,5'; 12000 → '12'."""
    sign = "-" if milli < 0 else ""
    whole, frac = divmod(abs(milli), 1000)
    return f"{sign}{whole}" + (f",{frac:03d}".rstrip("0") if frac else "")


def amount_of(qty_milli: int, unit_price: int) -> int:
    """Thành tiền = khối lượng × đơn giá, làm tròn đến đồng (nửa lên, đúng với số dương)."""
    prod = qty_milli * unit_price
    if prod >= 0:
        return (prod + 500) // 1000
    return -((-prod + 500) // 1000)


def split_even(total: int, parts: int) -> list[int]:
    """Chia đều `total` cho `parts` phần; phần dư đồng dồn vào phần cuối (tổng luôn đúng bằng `total`)."""
    if parts <= 0:
        raise ValueError("parts phải > 0")
    base = total // parts
    out = [base] * parts
    out[-1] += total - base * parts
    return out


def split_percent(total: int, percents_bp: list[int]) -> list[int]:
    """Chia theo phần trăm (phần vạn, tổng phải 10000). Làm tròn xuống từng phần, dư dồn vào phần cuối."""
    if sum(percents_bp) != 10000:
        raise ValueError("Tổng phần trăm phải bằng 100")
    out = [total * bp // 10000 for bp in percents_bp]
    out[-1] += total - sum(out)
    return out


def percent_str(numer: int, denom: int, digits: int = 2) -> str:
    """Phần trăm numer/denom hiển thị 2 chữ số, làm tròn nửa ra xa số 0; dùng số chính xác, không số thực."""
    if denom == 0:
        return "0,00"
    f = Fraction(numer * 100, denom)
    scale = 10 ** digits
    scaled = f * scale
    rounded = int(scaled + Fraction(1, 2)) if scaled >= 0 else -int(-scaled + Fraction(1, 2))
    sign = "-" if rounded < 0 else ""
    whole, frac = divmod(abs(rounded), scale)
    return f"{sign}{whole},{frac:0{digits}d}"
