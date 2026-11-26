"""Phụ thuộc chung cho route theo dự án (B0 đến B6): nạp dự án đã kiểm tra quyền thấy dự án và ảnh chụp quyền."""
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..deps import get_db
from ..errors import AppError
from ..models import Project, User
from ..permissions import Access, can, load_access, require_project_visible


@dataclass
class PCtx:
    project: Project
    access: Access
    user: User
    request: Request

    @property
    def ip(self) -> str | None:
        return self.request.client.host if self.request.client else None

    def require(self, action: str) -> None:
        """Kiểm quyền theo bảng (000 mục 7). Thấy dự án nhưng không có quyền thì 403."""
        if not can(self.access, action, self.project.id):
            raise AppError.from_key("forbidden", status=403)

    def has(self, action: str) -> bool:
        return can(self.access, action, self.project.id)


def project_ctx(project_id: int, request: Request, db: Session = Depends(get_db), auth: AuthContext = Depends(require_user)) -> PCtx:
    """Dự án người này không thấy trả 404 (không lộ sự tồn tại)."""
    access = load_access(db, auth.user)
    project = require_project_visible(db, access, project_id)
    return PCtx(project=project, access=access, user=auth.user, request=request)
