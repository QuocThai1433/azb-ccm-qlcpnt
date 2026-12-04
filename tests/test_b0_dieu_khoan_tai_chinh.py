"""B0: điều khoản tài chính của hợp đồng theo mẫu Bravo (tỷ lệ hoàn ứng, giữ lại, giữ lại bảo hành, thanh toán, tạm ứng)."""
import pytest

from tests.test_003_b0 import contract, get

TERMS = {"refund": "15", "retention": "5", "warranty_retention": "2,5", "payment": "80", "advance_value": 53_460_000_000}


def test_luu_va_doc_lai_cac_dieu_khoan(biz):
    dt = biz.as_("dt")
    r = contract(dt, biz, **TERMS)
    assert r.status_code == 200, r.text
    c = get(dt, biz)["contract"]
    assert (c["refund"], c["retention"], c["warranty_retention"], c["payment"]) == (15.0, 5.0, 2.5, 80.0)
    assert c["advance_value"] == 53_460_000_000


def test_de_trong_thi_tra_ve_none(biz):
    dt = biz.as_("dt")
    assert contract(dt, biz).status_code == 200
    c = get(dt, biz)["contract"]
    assert all(c[k] is None for k in ("refund", "retention", "warranty_retention", "payment", "advance_value"))


def test_sua_roi_xoa_trang_dieu_khoan(biz):
    dt = biz.as_("dt")
    assert contract(dt, biz, **TERMS).status_code == 200
    c = get(dt, biz)["contract"]
    r = dt.patch(biz.url("/contract"), headers=dt.csrf, json={"refund": "", "advance_value": None, "payment": "100", "version": c["version"]})
    assert r.status_code == 200, r.text
    c = get(dt, biz)["contract"]
    assert c["refund"] is None and c["advance_value"] is None and c["payment"] == 100.0 and c["retention"] == 5.0


@pytest.mark.parametrize("field, value", [("refund", "101"), ("retention", "-1"), ("warranty_retention", "abc"), ("payment", "1.234")])
def test_ty_le_sai_bi_chan(biz, field, value):
    dt = biz.as_("dt")
    r = contract(dt, biz, **{field: value})
    assert r.status_code == 422 and field in r.json()["fields"], r.text


def test_tam_ung_am_bi_chan(biz):
    dt = biz.as_("dt")
    r = contract(dt, biz, advance_value=-5)
    assert r.status_code == 422, r.text


def test_ba_ngay_ket_thuc_thanh_ly_bao_lanh(biz):
    dt = biz.as_("dt")
    r = contract(dt, biz, contract_end_date="2027-06-30", liquidation_date="2027-09-01", guarantee_end_date="2028-06-30")
    assert r.status_code == 200, r.text
    c = get(dt, biz)["contract"]
    assert (c["contract_end_date"], c["liquidation_date"], c["guarantee_end_date"]) == ("2027-06-30", "2027-09-01", "2028-06-30")
    r = dt.patch(biz.url("/contract"), headers=dt.csrf, json={"liquidation_date": None, "version": c["version"]})
    assert r.status_code == 200, r.text
    c = get(dt, biz)["contract"]
    assert c["liquidation_date"] is None and c["contract_end_date"] == "2027-06-30"
