"""Tự đăng ký, chờ Quản trị viên duyệt (spec 009).

Nguyên tắc:
- Yêu cầu nằm ở bảng `registration_requests`; chỉ khi duyệt mới tạo `User` (chưa có vai trò nào).
- Phản hồi nộp form luôn **cùng một câu** khi email đã có tài khoản hay đã có yêu cầu, để không lộ email nào
  có trong hệ thống. Mật khẩu luôn được băm **trước** khi tra email nên thời gian cũng không khác nhau.
- Mật khẩu chỉ lưu dạng mã băm, không bao giờ vào nhật ký hay phản hồi.
"""
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import clock
from ..config import Settings
from ..errors import AppError
from ..models import Department, RegistrationRequest, User, UserDepartment, normalize_email
from ..models.registration import APPROVED, PENDING, REJECTED
from ..pagination import PageParams, like_pattern, paginate
from ..security import passwords, rate_limit
from . import audit, inbox
from .users import EMAIL_RE

SUBMITTED_MESSAGE = "Yêu cầu đã gửi. Quản trị viên sẽ duyệt, bạn đăng nhập được sau khi được duyệt."
INBOX_LINK = "/quan-tri/yeu-cau-dang-ky"


# ---------- nộp đăng ký ----------

def public_options(db: Session, settings: Settings) -> dict:
    """Những gì form đăng ký cần biết khi chưa đăng nhập: chỉ id và tên phòng đang hoạt động."""
    depts = db.execute(select(Department.id, Department.name).where(Department.is_active.is_(True))
                       .order_by(Department.sort_order, Department.code)).all()
    return {"enabled": settings.register_enabled, "domain": settings.register_email_domain,
            "password_min_length": settings.password_min_length,
            "departments": [{"id": d[0], "name": d[1]} for d in depts]}


def _validate(db: Session, settings: Settings, email: str, full_name: str, department_id: int | None,
              password: str, password_confirm: str) -> tuple[str, str]:
    """Kiểm từng ô, gom lỗi theo ô. Các lỗi này không nói gì về việc email có tồn tại hay không."""
    fields: dict[str, str] = {}
    key = normalize_email(email)
    name = full_name.strip()
    if not name:
        fields["full_name"] = "Họ tên là bắt buộc."
    if not EMAIL_RE.match(key) or len(key) > 254:
        fields["email"] = "Email chưa đúng dạng. Nhập email công ty, ví dụ ten@" + settings.register_email_domain + "."
    elif not key.endswith("@" + settings.register_email_domain):
        fields["email"] = f"Chỉ nhận email công ty đúng tên miền {settings.register_email_domain}."
    dept = db.get(Department, department_id) if department_id else None
    if dept is None or not dept.is_active:
        fields["department_id"] = "Chọn phòng ban trong danh sách."
    problems = passwords.validate_policy(password, key, settings.password_min_length)
    if problems:
        fields["password"] = " ".join(problems)
    if password != password_confirm:
        fields["password_confirm"] = "Hai lần nhập mật khẩu chưa giống nhau."
    if fields:
        raise AppError.from_key("validation", status=422, fields=fields)
    return key, name


def submit(db: Session, settings: Settings, *, email: str, full_name: str, department_id: int | None,
           password: str, password_confirm: str, ip: str | None = None) -> None:
    """Nhận một yêu cầu đăng ký. Kết quả không phân biệt email mới hay email đã có."""
    rate_limit.check_and_record(db, ip, settings.register_max_per_hour)
    key, name = _validate(db, settings, email, full_name, department_id, password, password_confirm)
    password_hash = passwords.hash_password(password)   # băm trước khi tra email: thời gian không lộ gì

    exists = (db.scalar(select(User.id).where(User.email == key)) is not None
              or db.scalar(select(RegistrationRequest.id).where(RegistrationRequest.email == key)) is not None)
    if not exists:
        db.add(RegistrationRequest(email=key, full_name=name, department_id=department_id,
                                   password_hash=password_hash, status=PENDING, ip=ip))
        try:
            db.flush()
            audit.record(db, action="registration.submit", email=key, object_type="registration",
                         after={"email": key, "full_name": name, "department_id": department_id},
                         ip=ip, summary=f"Yêu cầu đăng ký của {key}")
            db.commit()
            return
        except IntegrityError:   # hai yêu cầu cùng email nộp đúng một lúc
            db.rollback()
    audit.record(db, action="registration.duplicate", email=key, object_type="registration", ip=ip,
                 summary=f"Đăng ký trùng email {key}")
    db.commit()


# ---------- đăng nhập khi chưa có tài khoản thật ----------

def login_state(db: Session, key: str, password: str) -> str | None:
    """Gọi khi email không có `User`. Trả "pending"/"rejected" nếu email có yêu cầu **và mật khẩu đúng**.

    Mọi trường hợp khác trả None (email lạ, mật khẩu sai) và vẫn tốn đúng một lần băm, để người ngoài không
    phân biệt được email có yêu cầu hay không."""
    row = db.scalar(select(RegistrationRequest).where(RegistrationRequest.email == key))
    if row is None:
        passwords.verify_dummy(password)
        return None
    if passwords.verify_password(password, row.password_hash) and row.status in (PENDING, REJECTED):
        return row.status
    return None


# ---------- xem, duyệt, từ chối (Quản trị viên) ----------

def request_out(db: Session, row: RegistrationRequest) -> dict:
    dept = db.get(Department, row.department_id)
    return {"id": row.id, "email": row.email, "full_name": row.full_name, "status": row.status,
            "department": {"id": dept.id, "name": dept.name} if dept else None,
            "created_at": row.created_at.isoformat(),
            "decided_at": row.decided_at.isoformat() if row.decided_at else None,
            "reject_reason": row.reject_reason, "user_id": row.user_id}


def list_requests(db: Session, params: PageParams, status: str, q: str | None):
    stmt = select(RegistrationRequest).where(RegistrationRequest.status == status)
    if q and q.strip():
        like = like_pattern(q.strip())
        stmt = stmt.where(RegistrationRequest.email.ilike(like, escape="\\")
                          | RegistrationRequest.full_name.ilike(like, escape="\\"))
    if status == PENDING:   # chờ lâu nhất lên đầu
        stmt = stmt.order_by(RegistrationRequest.created_at, RegistrationRequest.id)
    else:                   # đã xử lý: mới nhất lên đầu
        stmt = stmt.order_by(RegistrationRequest.decided_at.desc(), RegistrationRequest.id.desc())
    rows, total = paginate(db, stmt, params)
    return [request_out(db, r) for r in rows], total


def pending_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(RegistrationRequest)
                     .where(RegistrationRequest.status == PENDING)) or 0


def _load_pending(db: Session, request_id: int) -> RegistrationRequest:
    row = db.get(RegistrationRequest, request_id)
    if row is None:
        raise AppError.from_key("not_found", status=404)
    if row.status != PENDING:
        raise AppError.from_key("registration_decided", status=409)
    return row


def _claim(db: Session, row: RegistrationRequest, actor: User, new_status: str, reason: str | None = None) -> None:
    """Đổi trạng thái bằng một lệnh có điều kiện: hai Quản trị viên bấm cùng lúc thì chỉ một người thắng."""
    result = db.execute(update(RegistrationRequest)
                        .where(RegistrationRequest.id == row.id, RegistrationRequest.status == PENDING)
                        .values(status=new_status, decided_by=actor.id, decided_at=clock.now(), reject_reason=reason))
    if result.rowcount != 1:
        db.rollback()
        raise AppError.from_key("registration_decided", status=409)
    db.refresh(row)


def approve(db: Session, actor: User, request_id: int, ip: str | None = None) -> User:
    row = _load_pending(db, request_id)
    if db.scalar(select(User.id).where(User.email == row.email)) is not None:
        raise AppError.from_key("email_taken", status=409)   # đã có tài khoản tạo từ nơi khác
    _claim(db, row, actor, APPROVED)
    user = User(email=row.email, full_name=row.full_name, password_hash=row.password_hash,
                must_change_password=False, is_active=True, created_by=actor.id, updated_by=actor.id)
    db.add(user)
    db.flush()
    dept = db.get(Department, row.department_id)
    if dept is not None and dept.is_active:
        db.add(UserDepartment(user_id=user.id, department_id=dept.id))
    row.user_id = user.id
    audit.record(db, action="registration.approve", user_id=actor.id, email=actor.email,
                 object_type="registration", object_id=row.id,
                 after={"email": row.email, "full_name": row.full_name, "status": APPROVED, "user_id": user.id},
                 ip=ip, summary=f"Duyệt đăng ký của {row.email}")
    db.commit()
    return user


def reject(db: Session, actor: User, request_id: int, reason: str | None = None, ip: str | None = None) -> RegistrationRequest:
    row = _load_pending(db, request_id)
    text = (reason or "").strip()[:300] or None
    _claim(db, row, actor, REJECTED, text)
    audit.record(db, action="registration.reject", user_id=actor.id, email=actor.email,
                 object_type="registration", object_id=row.id,
                 after={"email": row.email, "status": REJECTED, "reason": text},
                 ip=ip, summary=f"Từ chối đăng ký của {row.email}")
    db.commit()
    return row


# ---------- Việc chờ tôi ----------

def _inbox_provider(db: Session, access, user: User) -> list[inbox.InboxItem]:
    if not access.is_admin:
        return []
    rows = db.scalars(select(RegistrationRequest).where(RegistrationRequest.status == PENDING)
                      .order_by(RegistrationRequest.created_at).limit(100)).all()
    return [inbox.InboxItem("registration", f"Duyệt đăng ký của {r.full_name}", r.created_at, INBOX_LINK)
            for r in rows]


inbox.register_provider("registration", _inbox_provider)
