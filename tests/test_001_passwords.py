"""Mật khẩu: băm, kiểm, chính sách (spec 001 mục 4; TC3 phần chính sách)."""
import time

import pytest

from backend.security import passwords

EMAIL = "thanh.vien@azb.test"


def test_hash_roundtrip_and_unique_salt():
    h1 = passwords.hash_password("Mat-khau-du-manh-1")
    h2 = passwords.hash_password("Mat-khau-du-manh-1")
    assert h1 != h2  # muối ngẫu nhiên
    assert passwords.verify_password("Mat-khau-du-manh-1", h1)
    assert not passwords.verify_password("Mat-khau-du-manh-2", h1)
    assert "Mat-khau" not in h1


def test_verify_rejects_garbage_stored_values():
    for bad in ("", "abc", "scrypt$x$y$z$q$w", "bcrypt$1$2$3$aa$bb"):
        assert passwords.verify_password("x", bad) is False


def test_needs_rehash_when_parameters_change(monkeypatch):
    stored = passwords.hash_password("Mat-khau-du-manh-1")
    assert passwords.needs_rehash(stored) is False
    monkeypatch.setattr(passwords, "SCRYPT_N", passwords.SCRYPT_N * 2)
    assert passwords.needs_rehash(stored) is True
    assert passwords.verify_password("Mat-khau-du-manh-1", stored)  # mật khẩu cũ vẫn kiểm được
    assert passwords.needs_rehash("khong-phai-hash") is True


@pytest.mark.real_scrypt
def test_real_parameters_and_cost():
    started = time.perf_counter()
    stored = passwords.hash_password("Mat-khau-du-manh-1")
    elapsed = time.perf_counter() - started
    assert stored.startswith("scrypt$32768$8$3$")
    assert passwords.verify_password("Mat-khau-du-manh-1", stored)
    assert elapsed < 2.0, f"Băm mật khẩu mất {elapsed:.2f}s, quá chậm"
    print(f"\n[đo] một lần băm scrypt thật: {elapsed * 1000:.0f} ms")


@pytest.mark.parametrize("password, expected", [
    ("Ngan1!a", "ít nhất 10 ký tự"),
    ("thanh.vien@azb.test", "trùng với email"),
    ("thanh.vien", "trùng với email"),
    ("aaaaaaaaaaaa", "toàn ký tự giống nhau"),
    ("1234567890", "dãy liên tiếp"),
    ("abcdefghijkl", "dãy liên tiếp"),
    ("0987654321", "dãy liên tiếp"),
    ("qwertyuiop", "dãy liên tiếp"),
    ("password123", "quá phổ biến"),
    ("Password@123", "quá phổ biến"),
    ("Matkhau@123", "quá phổ biến"),
    ("AZB@12345", "quá phổ biến"),
])
def test_tc3_password_policy_rejects(password, expected):
    problems = passwords.validate_policy(password, EMAIL, min_length=10)
    assert any(expected in p for p in problems), problems


def test_tc3_password_policy_accepts_strong_password():
    assert passwords.validate_policy("Tr0ng-Cong-Truong-2026", EMAIL, min_length=10) == []


def test_policy_uses_configured_minimum_length():
    assert passwords.validate_policy("Abcd-1234-x", EMAIL, min_length=12)  # 11 ký tự < 12
    assert passwords.validate_policy("Abcd-1234-xy", EMAIL, min_length=12) == []


def test_dummy_verification_does_not_raise():
    passwords.verify_dummy("bat-ky-gi")
