"""Quản lý người dùng, phòng ban, vai trò (spec 001 mục 2–3; TC6, TC9, TC10, TC17).

Quy tắc chính:
- Không có tự đăng ký. QT tạo tài khoản; hệ thống sinh **mật khẩu tạm dùng một lần**, chỉ hiện đúng một
  lần cho QT, không lưu bản gốc ở đâu và không đưa vào nhật ký.
- Không xoá người dùng, chỉ vô hiệu. Không xoá phòng ban, chỉ ngừng dùng. Gỡ vai trò là đặt `revoked_at`.
- Luôn còn ít nhất một QT đang hoạt động (TC17).
"""
import re
import secrets

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .. import clock
from .. import roles as R
from ..errors import AppError
from ..models import Department, Project, RoleAssignment, User, UserDepartment, normalize_email
from ..pagination import PageParams, like_pattern, paginate
from ..security import passwords, sessions
from . import audit

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# Bỏ các ký tự dễ nhầm (0/O, 1/l/I) để người dùng gõ mật khẩu tạm không bị nhầm.
TEMP_ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_temp_password(length: int = 14) -> str:
    return "".join(secrets.choice(TEMP_ALPHABET) for _ in range(length))


def _check_version(obj, expected: int | None) -> None:
    """Khoá lạc quan giữa các yêu cầu (R9): người dùng gửi kèm số phiên bản họ đã đọc."""
    if expected is not None and obj.version != expected:
        raise AppError.from_key("conflict", status=409)


# ---------- hiển thị ----------

def user_out(db: Session, user: User) -> dict:
    depts = db.execute(
        select(Department.id, Department.code, Department.name)
        .join(UserDepartment, UserDepartment.department_id == Department.id)
        .where(UserDepartment.user_id == user.id, UserDepartment.removed_at.is_(None))
        .order_by(Department.sort_order, Department.code)
    ).all()
    assigns = db.execute(
        select(RoleAssignment.id, RoleAssignment.role, RoleAssignment.project_id, Project.code, Project.name)
        .outerjoin(Project, Project.id == RoleAssignment.project_id)
        .where(RoleAssignment.user_id == user.id, RoleAssignment.revoked_at.is_(None))
        .order_by(RoleAssignment.id)
    ).all()
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "must_change_password": user.must_change_password,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "version": user.version,
        "departments": [{"id": d[0], "code": d[1], "name": d[2]} for d in depts],
        "roles": [{"id": a[0], "role": a[1], "role_name": R.ROLE_NAMES.get(a[1], a[1]),
                   "project_id": a[2], "project_code": a[3], "project_name": a[4]} for a in assigns],
    }


def department_out(dept: Department) -> dict:
    return {"id": dept.id, "code": dept.code, "name": dept.name, "is_active": dept.is_active,
            "sort_order": dept.sort_order, "version": dept.version}


def _audit_snapshot(user: User) -> dict:
    # Cố ý KHÔNG có password_hash.
    return {"email": user.email, "full_name": user.full_name, "is_active": user.is_active}


# ---------- người dùng ----------

def list_users(db: Session, params: PageParams, q: str | None):
    stmt = select(User).where(User.deleted_at.is_(None))
    if q and q.strip():
        like = like_pattern(q.strip())
        stmt = stmt.where(or_(User.email.ilike(like, escape="\\"), User.full_name.ilike(like, escape="\\")))
    rows, total = paginate(db, stmt.order_by(User.full_name, User.id), params)
    return [user_out(db, u) for u in rows], total


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise AppError.from_key("not_found", status=404)
    return user


def _valid_departments(db: Session, department_ids: list[int]) -> list[Department]:
    ids = sorted(set(department_ids))
    if not ids:
        return []
    depts = db.scalars(select(Department).where(Department.id.in_(ids), Department.is_active.is_(True))).all()
    if len(depts) != len(ids):
        raise AppError.from_key("department_invalid", status=422, fields={"department_ids": "Có phòng ban không hợp lệ."})
    return list(depts)


def _sync_departments(db: Session, user: User, department_ids: list[int]) -> None:
    wanted = {d.id for d in _valid_departments(db, department_ids)}
    rows = db.scalars(select(UserDepartment).where(UserDepartment.user_id == user.id)).all()
    seen = set()
    now = clock.now()
    for row in rows:
        seen.add(row.department_id)
        if row.department_id in wanted:
            row.removed_at = None
        elif row.removed_at is None:
            row.removed_at = now
    for dept_id in wanted - seen:
        db.add(UserDepartment(user_id=user.id, department_id=dept_id))


def create_user(db: Session, actor: User, email: str, full_name: str, department_ids: list[int],
                ip: str | None = None) -> tuple[User, str]:
    key = normalize_email(email)
    if not EMAIL_RE.match(key) or len(key) > 254:
        raise AppError.from_key("email_invalid", status=422, fields={"email": "Email chưa đúng dạng."})
    name = full_name.strip()
    if not name:
        raise AppError.from_key("validation", status=422, fields={"full_name": "Ô này là bắt buộc."})
    if db.scalar(select(User.id).where(User.email == key)) is not None:
        raise AppError.from_key("email_taken", status=409, fields={"email": "Email này đã có tài khoản."})
    temp = generate_temp_password()
    user = User(email=key, full_name=name, password_hash=passwords.hash_password(temp),
                must_change_password=True, is_active=True, created_by=actor.id, updated_by=actor.id)
    db.add(user)
    db.flush()
    _sync_departments(db, user, department_ids)
    audit.record(db, action="user.create", user_id=actor.id, email=actor.email, object_type="user",
                 object_id=user.id, after=_audit_snapshot(user), ip=ip, summary=f"Tạo tài khoản {user.email}")
    db.commit()
    return user, temp


def update_user(db: Session, actor: User, user_id: int, full_name: str | None,
                department_ids: list[int] | None, version: int | None, ip: str | None = None) -> User:
    user = get_user(db, user_id)
    _check_version(user, version)
    before = _audit_snapshot(user)
    if full_name is not None:
        name = full_name.strip()
        if not name:
            raise AppError.from_key("validation", status=422, fields={"full_name": "Ô này là bắt buộc."})
        user.full_name = name
    if department_ids is not None:
        _sync_departments(db, user, department_ids)
    user.updated_by = actor.id
    audit.record(db, action="user.update", user_id=actor.id, email=actor.email, object_type="user",
                 object_id=user.id, before=before, after=_audit_snapshot(user), ip=ip,
                 summary=f"Sửa tài khoản {user.email}")
    db.commit()
    return user


def reset_password(db: Session, actor: User, user_id: int, ip: str | None = None) -> tuple[User, str]:
    user = get_user(db, user_id)
    temp = generate_temp_password()
    user.password_hash = passwords.hash_password(temp)
    user.must_change_password = True
    user.updated_by = actor.id
    sessions.revoke_all_for_user(db, user.id)  # đặt lại mật khẩu thì mọi phiên của người đó phải đăng nhập lại
    audit.record(db, action="user.reset_password", user_id=actor.id, email=actor.email, object_type="user",
                 object_id=user.id, ip=ip, summary=f"Đặt lại mật khẩu cho {user.email}")  # không ghi mật khẩu
    db.commit()
    return user, temp


def active_admin_ids(db: Session) -> set[int]:
    rows = db.scalars(
        select(RoleAssignment.user_id)
        .join(User, User.id == RoleAssignment.user_id)
        .where(RoleAssignment.role == R.QT, RoleAssignment.revoked_at.is_(None), User.is_active.is_(True))
    ).all()
    return set(rows)


def _guard_last_admin(db: Session, affected_user_id: int) -> None:
    admins = active_admin_ids(db)
    if affected_user_id in admins and not (admins - {affected_user_id}):
        raise AppError.from_key("last_admin", status=409)


def set_active(db: Session, actor: User, user_id: int, active: bool, ip: str | None = None) -> User:
    user = get_user(db, user_id)
    if not active:
        _guard_last_admin(db, user.id)
    before = _audit_snapshot(user)
    user.is_active = active
    user.updated_by = actor.id
    if not active:
        sessions.revoke_all_for_user(db, user.id)
    audit.record(db, action="user.activate" if active else "user.deactivate", user_id=actor.id,
                 email=actor.email, object_type="user", object_id=user.id, before=before,
                 after=_audit_snapshot(user), ip=ip,
                 summary=("Kích hoạt lại " if active else "Vô hiệu hoá ") + user.email)
    db.commit()
    return user


# ---------- vai trò ----------

def grant_role(db: Session, actor: User, user_id: int, role: str, project_id: int | None,
               ip: str | None = None) -> RoleAssignment:
    user = get_user(db, user_id)
    if role not in R.ROLE_NAMES:
        raise AppError.from_key("invalid_role", status=422, fields={"role": "Vai trò không hợp lệ."})
    if role in R.SYSTEM_ROLES:
        if project_id is not None:
            raise AppError.from_key("project_forbidden", status=422, fields={"project_id": "Không gán theo dự án."})
    else:
        if project_id is None:
            raise AppError.from_key("project_required", status=422, fields={"project_id": "Chọn dự án."})
        project = db.get(Project, project_id)
        if project is None or project.deleted_at is not None:
            raise AppError.from_key("not_found", status=404)
    dup = db.scalar(select(RoleAssignment.id).where(
        RoleAssignment.user_id == user.id, RoleAssignment.role == role, RoleAssignment.revoked_at.is_(None),
        RoleAssignment.project_id.is_(None) if project_id is None else RoleAssignment.project_id == project_id))
    if dup is not None:
        raise AppError.from_key("duplicate_role", status=409)
    row = RoleAssignment(user_id=user.id, project_id=project_id, role=role, granted_by=actor.id)
    db.add(row)
    db.flush()
    audit.record(db, action="role.grant", user_id=actor.id, email=actor.email, object_type="role_assignment",
                 object_id=row.id, project_id=project_id, after={"user_id": user.id, "role": role},
                 ip=ip, summary=f"Gán vai trò {role} cho {user.email}")
    db.commit()
    return row


def revoke_role(db: Session, actor: User, user_id: int, assignment_id: int, ip: str | None = None) -> RoleAssignment:
    user = get_user(db, user_id)
    row = db.get(RoleAssignment, assignment_id)
    if row is None or row.user_id != user.id or row.revoked_at is not None:
        raise AppError.from_key("not_found", status=404)
    if row.role == R.QT:
        _guard_last_admin(db, user.id)
    row.revoked_at = clock.now()
    row.revoked_by = actor.id
    audit.record(db, action="role.revoke", user_id=actor.id, email=actor.email, object_type="role_assignment",
                 object_id=row.id, project_id=row.project_id, before={"user_id": user.id, "role": row.role},
                 ip=ip, summary=f"Gỡ vai trò {row.role} của {user.email}")
    db.commit()
    return row


# ---------- phòng ban ----------

def list_departments(db: Session) -> list[dict]:
    rows = db.scalars(select(Department).where(Department.deleted_at.is_(None))
                      .order_by(Department.sort_order, Department.code)).all()
    return [department_out(d) for d in rows]


def create_department(db: Session, actor: User, code: str, name: str, ip: str | None = None) -> Department:
    code = code.strip().upper()
    name = name.strip()
    if not re.match(r"^[A-Z0-9_]{2,30}$", code):
        raise AppError.from_key("validation", status=422,
                                fields={"code": "Mã gồm 2 đến 30 chữ hoa, số hoặc dấu gạch dưới."})
    if not name:
        raise AppError.from_key("validation", status=422, fields={"name": "Ô này là bắt buộc."})
    if db.scalar(select(Department.id).where(Department.code == code)) is not None:
        raise AppError.from_key("code_taken", status=409, fields={"code": "Mã này đã được dùng."})
    last = db.scalar(select(func.max(Department.sort_order))) or 0
    dept = Department(code=code, name=name, is_active=True, sort_order=last + 10, created_by=actor.id)
    db.add(dept)
    db.flush()
    audit.record(db, action="department.create", user_id=actor.id, email=actor.email,
                 object_type="department", object_id=dept.id, after=department_out(dept), ip=ip,
                 summary=f"Thêm phòng ban {code}")
    db.commit()
    return dept


def update_department(db: Session, actor: User, dept_id: int, name: str | None, is_active: bool | None,
                      sort_order: int | None, version: int | None, ip: str | None = None) -> Department:
    dept = db.get(Department, dept_id)
    if dept is None or dept.deleted_at is not None:
        raise AppError.from_key("not_found", status=404)
    _check_version(dept, version)
    before = department_out(dept)
    if name is not None:
        if not name.strip():
            raise AppError.from_key("validation", status=422, fields={"name": "Ô này là bắt buộc."})
        dept.name = name.strip()
    if is_active is not None:
        dept.is_active = is_active
    if sort_order is not None:
        dept.sort_order = sort_order
    dept.updated_by = actor.id
    audit.record(db, action="department.update", user_id=actor.id, email=actor.email,
                 object_type="department", object_id=dept.id, before=before, after=department_out(dept),
                 ip=ip, summary=f"Sửa phòng ban {dept.code}")
    db.commit()
    return dept
