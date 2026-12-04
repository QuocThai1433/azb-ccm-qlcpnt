"""Ma trận quyền (spec 000 mục 7) và các hàm kiểm quyền.

Quyền được **tính lại ở mỗi yêu cầu** từ bảng `role_assignments` và `user_departments`, không lưu
trong phiên, nên gỡ quyền có hiệu lực ngay (TC9). Mọi hàm kiểm quyền ở đây là hàm thuần trên
`Access` (ảnh chụp quyền của một người), dễ test mà không cần dựng web.
"""
from dataclasses import dataclass, field

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import roles as R
from .auth_deps import AuthContext, require_user
from .deps import get_db
from .errors import AppError
from .models import Department, Project, RoleAssignment, User, UserDepartment


@dataclass(frozen=True)
class Permission:
    roles: frozenset[str]                       # vai trò được phép làm hành động này
    scope: str                                  # "system" hoặc "project"
    code_scoped: bool = False                   # dấu * ở spec: TP/NV/CT chỉ trên code của phòng mình
    ccm_only_roles: frozenset[str] = frozenset()  # vai trò chỉ được nếu thuộc phòng CCM
    # Ba cờ dành cho quyền phạm vi "system" nhưng không gắn dự án (spec 012 thư viện mẫu):
    anywhere_roles: frozenset[str] = frozenset()  # vai trò theo dự án, chỉ cần có ở BẤT KỲ dự án nào
    ccm_members: bool = False                     # mọi người thuộc phòng CCM đều được (không cần vai trò)
    any_role: bool = False                        # mọi người có ít nhất một vai trò (hệ thống hoặc dự án)


def _p(*roles: str, scope: str = "project", code_scoped: bool = False, ccm_only: tuple[str, ...] = (),
       anywhere: tuple[str, ...] = (), ccm_members: bool = False, any_role: bool = False) -> Permission:
    return Permission(frozenset(roles), scope, code_scoped, frozenset(ccm_only), frozenset(anywhere),
                      ccm_members, any_role)


# Mỗi dòng của bảng ở specs/000-tong-quan/spec.md mục 7. Sửa quyền = sửa spec trước, rồi sửa ở đây.
PERMISSIONS: dict[str, Permission] = {
    "users.manage": _p(R.QT, scope="system"),            # quản lý người dùng, phòng ban, vai trò
    "projects.create": _p(R.QT, scope="system"),
    "projects.edit": _p(R.QT, R.PM),                     # sửa thông tin dự án, ngưỡng, kỳ
    "catalog.edit": _p(R.QT, scope="system", ccm_only=(R.TP, R.NV)),  # sửa danh mục mã chuẩn của công ty (không gồm QS)
    "codes.edit": _p(R.QT, R.QS, ccm_only=(R.TP, R.NV)),  # sửa cây mã chi phí của dự án, ánh xạ mã
    "b0.edit": _p(R.DT),                                 # nhập hồ sơ hợp đồng, gửi bàn giao
    "b0.accept": _p(R.PM),                               # nhận hoặc trả lại bàn giao
    "b1.draft": _p(R.QS),                                # lập Rev, gửi lấy ý kiến
    "b1.confirm": _p(R.TP, code_scoped=True),            # trưởng phòng xác nhận phần code của phòng
    "b1.approve_pm": _p(R.PM),
    "b1.approve_final": _p(R.TGD),
    "b5.draft": _p(R.QS),                                # lập, sửa, gửi phiếu đổi ngân sách (spec 010)
    "b5.approve_pm": _p(R.PM),
    "b5.approve_final": _p(R.TGD),
    "b7.draft": _p(R.QS, R.KT),                          # hồ sơ quyết toán và đóng dự án (spec 011)
    "b7.approve_pm": _p(R.PM),
    "b7.approve_final": _p(R.TGD),
    "b2.edit": _p(R.QS, R.CHT, R.PM),                    # lập, sửa, gửi duyệt B2 và B6
    "b2.approve": _p(R.PM, R.TGD),                       # PM/SM duyệt; TGĐ thay khi PM/SM là người lập
    "b3.enter": _p(R.CT, R.KT, R.MH, R.CHT, R.QS, code_scoped=True),
    "b3.import": _p(R.KT, R.QS),
    "b3.verify": _p(R.TP, R.NV, code_scoped=True),
    "period.close": _p(R.QS),
    "reports.view": _p(R.QS, R.PM, R.CHT, R.TP, R.NV, R.TGD, code_scoped=True),
    "ncr.explain": _p(R.TP, R.NV, code_scoped=True),
    "ncr.close": _p(R.PM),
    "contract_value.view": _p(R.DT, R.QS, R.PM, R.TGD, ccm_only=(R.TP, R.NV)),   # giá trị hợp đồng
    "profit.view": _p(R.QS, R.PM, R.TGD, ccm_only=(R.TP, R.NV)),                  # lãi dự kiến
    "cashflow.view": _p(R.QS, R.PM, R.TGD, ccm_only=(R.TP, R.NV)),   # kế hoạch dòng tiền toàn dự án (spec 023)
    "cashflow.edit": _p(R.QS, R.PM),                                  # nhập tệp BOQ + tiến độ, xoá bản (spec 023)
    "audit.view": _p(R.QT, R.PM),                        # QT thấy toàn hệ thống, PM/SM trong dự án mình
    # Thư viện mẫu dùng chung cả hệ thống (spec 012, lão đại chốt 27/11/2026)
    "library.view": _p(R.QT, scope="system", ccm_members=True, any_role=True),
    "library.edit": _p(R.QT, scope="system", ccm_members=True, anywhere=(R.DT,)),
    # Mô-đun QLTC: hợp đồng thầu phụ và thanh toán (spec 013, lão đại duyệt 01/12/2026)
    "qltc.view": _p(R.QT, scope="system", ccm_members=True, any_role=True),         # xem đối tác, danh mục, quy trình
    "qltc.edit": _p(R.QT, scope="system", ccm_members=True, anywhere=(R.QS,)),      # sửa đối tác, danh mục
    "approval.config": _p(R.QT, scope="system", ccm_members=True),                  # cấu hình quy trình duyệt
    # Kế hoạch ký kết hợp đồng (spec 014, sổ tay mục 1 và bảng phân quyền mục 11)
    "khkk.view": _p(R.QS, R.CHT, R.PM, R.TGD, R.GS, R.TK, R.CTDA, ccm_only=(R.TP, R.NV)),   # CCM xem để đính kèm bản đã ký
    "khkk.edit": _p(R.CTDA, R.QS, R.CHT),                # lập, sửa; chỉ sửa hồ sơ do mình lập và chưa gửi duyệt
    "khkk.submit": _p(R.CHT, R.CTDA),                    # CHT kiểm tra rồi gửi duyệt
    "khkk.attach": _p(ccm_only=(R.TP, R.NV)),            # phòng CCM scan và đính kèm bản đã ký
    # Hợp đồng và phụ lục hợp đồng thầu phụ (spec 016, sổ tay mục 3, 4 và bảng phân quyền mục 11)
    "contract.view": _p(R.QS, R.CHT, R.PM, R.TGD, R.GS, R.TK, R.CTDA, R.TP, R.NV),
    "contract.edit": _p(R.QS, R.CHT, R.CTDA, R.TP, R.NV),   # chỉ sửa hồ sơ do mình lập và chưa gửi duyệt
    "contract.submit": _p(R.QS, R.CHT, R.CTDA),
    "contract.attach": _p(ccm_only=(R.TP, R.NV)),            # phòng CCM nhập trường 27–33 và đính kèm bản đã ký
    # Thanh toán (spec 017, sổ tay mục 5–8 và bảng phân quyền mục 11)
    "payment.view": _p(R.QS, R.CHT, R.PM, R.TGD, R.GS, R.TK, R.CTDA, R.TP, R.NV, R.KT, R.MH),
    "payment.edit": _p(R.QS, R.CHT, R.CTDA, R.GS, R.TK, R.TP, R.NV),   # thanh toán có hợp đồng và chi phí BCH; chỉ sửa hồ sơ do mình lập
    "payment.submit": _p(R.QS, R.CTDA, R.NV),                          # gửi duyệt; đính kèm bản scan Thông báo thanh toán
    "payment.mh": _p(R.MH),                                            # thanh toán mua hàng tập trung: lập, sửa, gửi duyệt
}


@dataclass(frozen=True)
class Access:
    """Ảnh chụp quyền của một người tại thời điểm yêu cầu."""

    user_id: int
    system_roles: frozenset[str] = frozenset()
    project_roles: dict[int, frozenset[str]] = field(default_factory=dict)
    department_ids: frozenset[int] = frozenset()
    department_codes: frozenset[str] = frozenset()

    @property
    def is_admin(self) -> bool:
        return R.QT in self.system_roles

    def roles_in(self, project_id: int | None) -> frozenset[str]:
        if project_id is None:
            return self.system_roles
        return self.system_roles | self.project_roles.get(project_id, frozenset())

    @property
    def in_ccm(self) -> bool:
        return R.CCM_DEPARTMENT_CODE in self.department_codes


@dataclass(frozen=True)
class Scope:
    """Phạm vi code của một người trong một dự án (dùng từ spec 002 để lọc cây mã)."""

    roles: frozenset[str]
    department_ids: frozenset[int]
    all_codes: bool


def load_access(db: Session, user: User) -> Access:
    system_roles: set[str] = set()
    project_roles: dict[int, set[str]] = {}
    rows = db.execute(
        select(RoleAssignment.role, RoleAssignment.project_id)
        .where(RoleAssignment.user_id == user.id, RoleAssignment.revoked_at.is_(None))
    ).all()
    for role, project_id in rows:
        if project_id is None:
            system_roles.add(role)
        else:
            project_roles.setdefault(project_id, set()).add(role)
    dept_rows = db.execute(
        select(Department.id, Department.code)
        .join(UserDepartment, UserDepartment.department_id == Department.id)
        .where(UserDepartment.user_id == user.id, UserDepartment.removed_at.is_(None))
    ).all()
    return Access(
        user_id=user.id,
        system_roles=frozenset(system_roles),
        project_roles={k: frozenset(v) for k, v in project_roles.items()},
        department_ids=frozenset(d[0] for d in dept_rows),
        department_codes=frozenset(d[1] for d in dept_rows),
    )


def can(access: Access, action: str, project_id: int | None = None) -> bool:
    """Người này có được làm `action` (ở dự án `project_id` nếu hành động theo dự án) không?

    Với hành động có dấu * (code_scoped), hàm này chỉ trả lời "được làm loại việc này ở dự án";
    việc giới hạn theo code của phòng làm bằng `get_scope()` và `can_access_code()`.
    """
    perm = PERMISSIONS[action]
    if perm.scope == "project" and project_id is None:
        raise ValueError(f"Hành động '{action}' thuộc phạm vi dự án, cần truyền project_id.")
    if access.is_admin:
        return True   # QT làm được mọi hành động ở mọi dự án (lão đại quyết 26/11/2026, sửa spec 000 mục 6)
    if perm.scope == "system":
        roles = access.system_roles
        if perm.ccm_members and access.in_ccm:
            return True
        if perm.any_role and (access.system_roles or any(access.project_roles.values())):
            return True
        if perm.anywhere_roles and any(r & perm.anywhere_roles for r in access.project_roles.values()):
            return True
        if perm.ccm_only_roles and access.in_ccm:
            # Quyền toàn hệ thống dành cho TP/NV của P.CCM: vai trò TP/NV là vai trò theo dự án, nên chỉ cần có
            # vai trò đó ở **ít nhất một** dự án (catalog.edit, spec 002 A3).
            roles = roles | frozenset().union(*access.project_roles.values()) if access.project_roles else roles
    else:
        if project_id is None:
            raise ValueError(f"Hành động '{action}' thuộc phạm vi dự án, cần truyền project_id.")
        roles = access.roles_in(project_id)
    if roles & perm.roles:
        return True
    return bool(roles & perm.ccm_only_roles) and access.in_ccm


def get_scope(access: Access, project_id: int) -> Scope:
    """`all_codes` đúng nếu thấy mọi code: QT, QS, PM/SM, CHT, TGĐ, DT, KT, MH, hoặc người thuộc phòng CCM.

    DT, KT, MH không thuộc phòng nào nhưng cần chọn mã khi nhập hợp đồng và chi phí, nên thấy cả cây (chỉ tên mã;
    số liệu vẫn theo quyền riêng). CT, TP, NV chỉ thấy code của phòng mình (spec 000 mục 7, Q17 duyệt 26/11/2026).
    """
    roles = access.roles_in(project_id)
    all_codes = bool(roles & {R.QT, R.QS, R.PM, R.CHT, R.TGD, R.DT, R.KT, R.MH}) or access.in_ccm
    return Scope(roles=roles, department_ids=access.department_ids, all_codes=all_codes)


def can_access_code(scope: Scope, code_department_ids: frozenset[int] | set[int]) -> bool:
    """Code gắn với các phòng `code_department_ids` có nằm trong phạm vi của người này không? (TC8)"""
    return scope.all_codes or bool(scope.department_ids & set(code_department_ids))


def visible_project_ids(db: Session, access: Access) -> set[int] | None:
    """Tập id dự án người này thấy. `None` nghĩa là thấy tất cả (QT)."""
    if access.is_admin:
        return None
    return set(access.project_roles)


def require_project_visible(db: Session, access: Access, project_id: int) -> Project:
    """Trả về dự án nếu người này thấy; nếu không thì 404 (không lộ dự án có tồn tại hay không)."""
    ids = visible_project_ids(db, access)
    project = db.get(Project, project_id)
    if project is None or project.deleted_at is not None or (ids is not None and project_id not in ids):
        raise AppError.from_key("not_found", status=404)
    return project


@dataclass
class PermittedContext:
    auth: AuthContext
    access: Access


def require_permission(action: str, project_param: str | None = None):
    """Tạo dependency kiểm quyền cho route.

    `project_param` là tên tham số đường dẫn chứa id dự án (ví dụ "project_id"). Người không thấy dự án
    đó nhận 404; thấy nhưng không có quyền làm hành động nhận 403.
    """

    def dependency(request: Request, auth: AuthContext = Depends(require_user),
                   db: Session = Depends(get_db)) -> PermittedContext:
        access = load_access(db, auth.user)
        project_id = None
        if project_param is not None:
            try:
                project_id = int(request.path_params[project_param])
            except (KeyError, ValueError):
                raise AppError.from_key("not_found", status=404) from None
            require_project_visible(db, access, project_id)
        if not can(access, action, project_id):
            raise AppError.from_key("forbidden", status=403)
        return PermittedContext(auth=auth, access=access)

    return dependency
