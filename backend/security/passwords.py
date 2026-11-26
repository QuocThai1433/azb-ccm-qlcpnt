"""Băm và kiểm tra mật khẩu bằng scrypt của thư viện chuẩn (không thêm phụ thuộc).

Tham số theo khuyến nghị OWASP: N=2^15, r=8, p=3 (khoảng 32 MiB bộ nhớ). Chuỗi lưu có dạng
    scrypt$N$r$p$muối(hex)$băm(hex)
nên sau này nâng tham số thì mật khẩu cũ vẫn kiểm được, và `needs_rehash()` báo cần băm lại.
"""
import hashlib
import hmac
import re
import secrets
from functools import lru_cache
from pathlib import Path

# Đặt ở mức module (không phải hằng số cứng trong hàm) để test hạ thấp cho chạy nhanh.
SCRYPT_N = 2 ** 15
SCRYPT_R = 8
SCRYPT_P = 3
SALT_BYTES = 16
KEY_BYTES = 32

COMMON_FILE = Path(__file__).with_name("common_passwords.txt")


def _maxmem(n: int, r: int, p: int) -> int:
    return 2 * 128 * n * r + 128 * r * p + (1 << 20)


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p,
                          maxmem=_maxmem(n, r, p), dklen=KEY_BYTES)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(SALT_BYTES)
    digest = _scrypt(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def _parse(stored: str):
    parts = stored.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return None
    try:
        return int(parts[1]), int(parts[2]), int(parts[3]), bytes.fromhex(parts[4]), bytes.fromhex(parts[5])
    except ValueError:
        return None


def verify_password(password: str, stored: str) -> bool:
    parsed = _parse(stored)
    if parsed is None:
        return False
    n, r, p, salt, expected = parsed
    actual = _scrypt(password, salt, n, r, p)
    return hmac.compare_digest(actual, expected)  # so sánh thời gian không đổi


def needs_rehash(stored: str) -> bool:
    parsed = _parse(stored)
    if parsed is None:
        return True
    n, r, p, _salt, _digest = parsed
    return (n, r, p) != (SCRYPT_N, SCRYPT_R, SCRYPT_P)


_dummy_hash: dict[tuple, str] = {}


def verify_dummy(password: str) -> None:
    """Tốn đúng thời gian của một lần kiểm mật khẩu thật, dùng khi email không tồn tại.

    Nhờ vậy kẻ thử đăng nhập không đoán được email có trong hệ thống từ thời gian phản hồi (TC1).
    """
    key = (SCRYPT_N, SCRYPT_R, SCRYPT_P)
    if key not in _dummy_hash:
        _dummy_hash[key] = hash_password(secrets.token_hex(8))
    verify_password(password, _dummy_hash[key])


# ---------- chính sách mật khẩu (spec 001 mục 4) ----------

def _squash(text: str) -> str:
    """Chữ thường, bỏ mọi ký tự không phải chữ hoặc số (để 'Password@123' khớp 'password123')."""
    return re.sub(r"[^0-9a-z]", "", text.lower())


@lru_cache(maxsize=1)
def _common_set() -> frozenset[str]:
    words = set()
    for line in COMMON_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            words.add(_squash(line))
    return frozenset(words)


_SEQUENCES = ("01234567890123456789", "abcdefghijklmnopqrstuvwxyz", "qwertyuiop", "asdfghjkl", "zxcvbnm")


def _is_sequence(text: str) -> bool:
    low = text.lower()
    return any(low in seq or low[::-1] in seq for seq in _SEQUENCES)


def validate_policy(password: str, email: str, min_length: int) -> list[str]:
    """Trả về danh sách lý do mật khẩu không đạt (rỗng nghĩa là đạt). Thông báo tiếng Việt."""
    problems: list[str] = []
    if len(password) < min_length:
        problems.append(f"Mật khẩu cần ít nhất {min_length} ký tự.")
    email_low = email.strip().lower()
    local_part = email_low.split("@")[0]
    if password.strip().lower() in (email_low, local_part):
        problems.append("Mật khẩu không được trùng với email.")
    if len(set(password)) == 1:
        problems.append("Mật khẩu không được toàn ký tự giống nhau.")
    elif _is_sequence(password):
        problems.append("Mật khẩu không được là dãy liên tiếp (ví dụ 1234567890 hoặc abcdefghij).")
    if _squash(password) in _common_set():
        problems.append("Mật khẩu này quá phổ biến, hãy chọn mật khẩu khác.")
    return problems
