"""Việc chờ tôi (spec 001 mục 7; TC14; R13).

Mỗi tính năng tự đăng ký một "nhà cung cấp" việc cần người dùng xử lý (phiếu chờ duyệt, dòng chờ kiểm tra,
NCR chờ giải trình...). 001 dựng sổ đăng ký, bộ gom và trang hiển thị. Bộ gom còn tự **lọc lần nữa** theo dự án
và nhóm code người đó được thấy, nên một nhà cung cấp viết sai cũng không làm lộ việc của dự án khác (R14).
"""
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from ..models import Project, User
from ..permissions import Access, can_access_code, get_scope, visible_project_ids


@dataclass(frozen=True)
class InboxItem:
    kind: str                       # loại việc, ví dụ "rev_approval"
    title: str                      # câu ngắn nêu việc cần làm
    since: datetime                 # chờ từ khi nào
    link: str                       # đường dẫn trong giao diện (hash route) để đi thẳng tới chỗ xử lý
    project_id: int | None = None   # None = việc của riêng người dùng, không thuộc dự án
    from_name: str | None = None    # ai gửi
    code_department_ids: frozenset[int] | None = None  # phòng phụ trách code liên quan; None = không giới hạn theo code


Provider = Callable[[Session, Access, User], list[InboxItem]]
_PROVIDERS: dict[str, Provider] = {}


def register_provider(name: str, provider: Provider) -> None:
    _PROVIDERS[name] = provider


def unregister_provider(name: str) -> None:
    _PROVIDERS.pop(name, None)


def providers() -> dict[str, Provider]:
    return dict(_PROVIDERS)


def collect(db: Session, access: Access, user: User) -> list[dict]:
    visible = visible_project_ids(db, access)  # None = thấy hết (QT)
    items: list[InboxItem] = []
    for provider in _PROVIDERS.values():
        for item in provider(db, access, user):
            if item.project_id is not None:
                if visible is not None and item.project_id not in visible:
                    continue
                if item.code_department_ids is not None and not can_access_code(
                        get_scope(access, item.project_id), item.code_department_ids):
                    continue
            items.append(item)
    items.sort(key=lambda i: i.since)  # việc chờ lâu nhất lên đầu
    codes = {p.id: p.code for p in db.query(Project).filter(Project.id.in_({i.project_id for i in items if i.project_id}))}
    return [{"kind": i.kind, "title": i.title, "since": i.since.isoformat(), "link": i.link,
             "project_id": i.project_id, "project_code": codes.get(i.project_id), "from_name": i.from_name}
            for i in items]
