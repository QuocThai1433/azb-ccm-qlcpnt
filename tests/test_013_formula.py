"""013: công thức tự lập và số thứ tự (TC9, TC10)."""
from decimal import Decimal

import pytest

from backend.services import formula as f


def test_tc9_formula_from_manual_examples():
    vals = {"1": 1000, "2": 2000, "A": 100000}
    assert f.evaluate("=[1]*0.07+[2]*0.07", vals) == Decimal("210")        # ví dụ ở sổ tay mục 12.1
    assert f.evaluate("=[A]*0.05", vals) == Decimal("5000")
    assert f.evaluate("= -([1]+[2]) / 2", vals) == Decimal("-1500")
    assert f.evaluate("=2*(3+4)", {}) == Decimal("14")


def test_tc9_rounding_has_no_decimals():
    assert f.round_vnd(Decimal("1234.5")) == 1235
    assert f.round_vnd(Decimal("1234.49")) == 1234
    assert f.round_vnd(Decimal("-0.4")) == 0


@pytest.mark.parametrize("text", [
    "[1]*2", "=", "=  ", "=1+", "=*2", "=(1+2", "=1+2)", "=1 2", "=__import__('os')", "=abs(1)", "=[1]**2",
    "=1,5*2", "=[ ]", "=[1.]*2", "=2^3", "=" + "1+" * 200 + "1",
])
def test_tc9_rejects_bad_syntax(text):
    with pytest.raises(f.FormulaError):
        f.evaluate(text, {"1": 1})


def test_tc9_division_by_zero_and_missing_ref():
    with pytest.raises(f.FormulaError, match="chia cho 0"):
        f.evaluate("=[1]/0", {"1": 5})
    with pytest.raises(f.FormulaError, match=r"\[9\]"):
        f.evaluate("=[9]*2", {"1": 5})


def test_tc9_evaluate_rows_with_chain():
    rows = [{"seq": "1", "value": 1000}, {"seq": "2", "value": 2000},
            {"seq": "3", "formula": "=[1]*0.07+[2]*0.07"},
            {"seq": "A", "formula": "=[3]*10+[1]"}]
    out = f.evaluate_rows(rows)
    assert out["3"] == Decimal("210") and out["A"] == Decimal("3100")


def test_tc9_circular_and_duplicate_refs():
    with pytest.raises(f.FormulaError, match="vòng"):
        f.evaluate_rows([{"seq": "1", "formula": "=[2]+1"}, {"seq": "2", "formula": "=[1]+1"}])
    with pytest.raises(f.FormulaError, match="vòng"):
        f.evaluate_rows([{"seq": "1", "formula": "=[1]+1"}])
    with pytest.raises(f.FormulaError, match="trùng"):
        f.evaluate_rows([{"seq": "1", "value": 1}, {"seq": "1", "value": 2}])
    with pytest.raises(f.FormulaError, match="không hợp lệ"):
        f.evaluate_rows([{"seq": "1,2", "value": 1}])


def test_tc9_refs_of_and_no_eval_in_source():
    assert f.refs_of("=[1]*0.07+[1.2]*[A]") == {"1", "1.2", "A"}
    from pathlib import Path
    src = Path(f.__file__).read_text(encoding="utf-8")
    code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith(("#", '"""')) and "`eval`" not in l)
    assert "eval(" not in code.replace("_eval(", "").replace("evaluate(", "").replace("evaluate_rows(", "")


def test_tc10_seq_validation():
    for ok in ("1", "1.2", "1.2.3", "A", "A.1", "I.10"):
        assert f.validate_seq(ok), ok
    for bad in ("", "1..2", ".1", "1.", "1,2", "1 2", "1-2", "1/2", "a b", "1." * 20):
        assert not f.validate_seq(bad), bad


def test_tc10_seq_sort_numeric_not_text():
    seqs = ["1.10", "1.2", "1", "2", "A", "1.2.1", "B"]
    assert sorted(seqs, key=f.seq_key) == ["1", "1.2", "1.2.1", "1.10", "2", "A", "B"]
