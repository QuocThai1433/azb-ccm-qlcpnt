"""Công thức tự lập trong bảng khối lượng và kiểm số thứ tự (spec 013, sổ tay mục 12.1).

Cú pháp: bắt đầu bằng "=", gồm số (dấu chấm thập phân), chỉ tiêu trong ngoặc vuông (`[1]`, `[1.2]`, `[A]`), các
phép `+ - * /`, dấu trừ đơn và ngoặc tròn. Ví dụ: `=[1]*0.07+[2]*0.07`, `=[A]*0.05`.
Tự viết bộ phân tích, **không dùng `eval`**: công thức do người dùng gõ nên không được chạy như mã. Tính bằng `Decimal`.
Hàm ở đây là hàm thuần, không đụng CSDL; lỗi ném `FormulaError` (câu tiếng Việt nêu cách sửa).
"""
import re
from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

MAX_LENGTH = 300
_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|\[([^\[\]\s]+)\]|(.))")
_SEQ = re.compile(r"^[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*$")


class FormulaError(ValueError):
    """Công thức hoặc số thứ tự không hợp lệ."""


# ---------- số thứ tự ----------

def validate_seq(seq: str) -> bool:
    """Số thứ tự hợp lệ: chữ hoặc số, các cấp cách nhau đúng một dấu chấm (`1`, `1.2.3`, `A`, `A.1`)."""
    return bool(seq) and len(seq) <= 30 and bool(_SEQ.match(seq))


def seq_key(seq: str) -> tuple:
    """Khoá sắp xếp: so từng cấp, số theo giá trị (1.2 trước 1.10), chữ sau số."""
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p.upper()) for p in seq.split("."))


# ---------- phân tích cú pháp ----------

def _tokenize(text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    pos = 0
    body = text
    while pos < len(body):
        m = _TOKEN.match(body, pos)
        if not m:
            break
        pos = m.end()
        num, ref, ch = m.groups()
        if num is not None:
            out.append(("num", num))
        elif ref is not None:
            if not validate_seq(ref):
                raise FormulaError(f"Chỉ tiêu [{ref}] không hợp lệ.",)
            out.append(("ref", ref))
        elif ch.strip():
            if ch not in "+-*/()":
                raise FormulaError(f"Công thức có ký tự không được dùng: '{ch}'. Chỉ dùng số, [chỉ tiêu], + - * / và ngoặc ( ).")
            out.append(("op", ch))
    return out


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]]):
        self.t, self.i = tokens, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expr(self):
        node = self.term()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            node = (op, node, self.term())
        return node

    def term(self):
        node = self.factor()
        while self.peek() in (("op", "*"), ("op", "/")):
            op = self.take()[1]
            node = (op, node, self.factor())
        return node

    def factor(self):
        kind, val = self.take()
        if kind == "num":
            return ("num", Decimal(val))
        if kind == "ref":
            return ("ref", val)
        if (kind, val) == ("op", "-"):
            return ("neg", self.factor())
        if (kind, val) == ("op", "("):
            node = self.expr()
            if self.take() != ("op", ")"):
                raise FormulaError("Thiếu dấu đóng ngoặc ).")
            return node
        raise FormulaError("Công thức chưa đầy đủ hoặc sai cú pháp. Ví dụ đúng: =[1]*0.07+[2]*0.07")


def parse(formula: str):
    text = (formula or "").strip()
    if not text.startswith("="):
        raise FormulaError("Công thức phải bắt đầu bằng dấu =.")
    if len(text) > MAX_LENGTH:
        raise FormulaError(f"Công thức dài quá {MAX_LENGTH} ký tự.")
    body = text[1:]
    if not body.strip():
        raise FormulaError("Công thức trống sau dấu =.")
    p = _Parser(_tokenize(body))
    node = p.expr()
    if p.i != len(p.t):
        raise FormulaError("Công thức có phần thừa hoặc thiếu phép tính. Ví dụ đúng: =[1]*0.07+[2]*0.07")
    return node


def _collect(node, acc: set[str]) -> set[str]:
    if node[0] == "ref":
        acc.add(node[1])
    elif node[0] == "neg":
        _collect(node[1], acc)
    elif node[0] in "+-*/":
        _collect(node[1], acc)
        _collect(node[2], acc)
    return acc


def refs_of(formula: str) -> set[str]:
    """Các chỉ tiêu (STT) mà công thức tham chiếu."""
    return _collect(parse(formula), set())


# ---------- tính ----------

def _eval(node, values: Mapping[str, Decimal]) -> Decimal:
    kind = node[0]
    if kind == "num":
        return node[1]
    if kind == "ref":
        if node[1] not in values:
            raise FormulaError(f"Không có chỉ tiêu [{node[1]}] trong bảng. Kiểm tra lại số thứ tự.")
        return values[node[1]]
    if kind == "neg":
        return -_eval(node[1], values)
    a, b = _eval(node[1], values), _eval(node[2], values)
    if kind == "+":
        return a + b
    if kind == "-":
        return a - b
    if kind == "*":
        return a * b
    if b == 0:
        raise FormulaError("Công thức chia cho 0.")
    return a / b


def evaluate(formula: str, values: Mapping[str, Decimal | int]) -> Decimal:
    """Tính công thức với giá trị các chỉ tiêu cho sẵn."""
    dec = {k: Decimal(v) for k, v in values.items()}
    try:
        return _eval(parse(formula), dec)
    except InvalidOperation as exc:       # tràn số
        raise FormulaError("Kết quả công thức quá lớn hoặc không tính được.") from exc


def round_vnd(value: Decimal) -> int:
    """Thành tiền làm tròn, không thập phân (sổ tay mục 12.2)."""
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def evaluate_rows(rows: list[dict]) -> dict[str, Decimal]:
    """Tính cả bảng. Mỗi dòng: `{"seq": "1.2", "value": số hoặc None, "formula": "=..." hoặc None}`.

    Dòng có `formula` lấy giá trị từ công thức (có thể tham chiếu dòng khác, kể cả dòng công thức); dòng không có
    thì dùng `value` (None coi là 0). Phát hiện tham chiếu vòng. Trả về `{seq: giá trị}`.
    """
    by_seq: dict[str, dict] = {}
    for r in rows:
        seq = r["seq"]
        if not validate_seq(seq):
            raise FormulaError(f"Số thứ tự '{seq}' không hợp lệ. Chỉ dùng chữ và số, cách nhau bằng dấu chấm.")
        if seq in by_seq:
            raise FormulaError(f"Số thứ tự '{seq}' bị trùng.")
        by_seq[seq] = r
    done: dict[str, Decimal] = {}
    visiting: list[str] = []

    def value_of(seq: str) -> Decimal:
        if seq in done:
            return done[seq]
        row = by_seq.get(seq)
        if row is None:
            raise FormulaError(f"Không có chỉ tiêu [{seq}] trong bảng. Kiểm tra lại số thứ tự.")
        if not row.get("formula"):
            done[seq] = Decimal(row.get("value") or 0)
            return done[seq]
        if seq in visiting:
            chain = " → ".join([*visiting[visiting.index(seq):], seq])
            raise FormulaError(f"Công thức tham chiếu vòng: {chain}.")
        visiting.append(seq)
        try:
            tree = parse(row["formula"])
            deps = {ref: value_of(ref) for ref in _collect(tree, set())}
            done[seq] = _eval(tree, deps)
        finally:
            visiting.pop()
        return done[seq]

    for seq in by_seq:
        value_of(seq)
    return done
