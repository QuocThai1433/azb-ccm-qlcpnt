"""B4: so sánh kế hoạch với thực tế, báo cáo kỳ bất biến, cờ VO, NCR, bảng điều khiển (spec 007)."""
from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_NAMES, STATUS_RUNNING
from ..models import Ncr, NcrEvent, PeriodReport, PlanCell, PlanVersion, Project, ReportRow, Rev, User, VoFlag
from ..permissions import Access, can, get_scope, load_access, visible_project_ids
from . import audit, b0 as b0svc, b1 as b1svc, b2 as b2svc, b3 as b3svc, code_tree as ct, inbox, periods, weeks
from .budget_common import Tree, load_tree
from .projects import cover_url
from .common import not_found, require_reason, rule

LEVEL_NAMES = {"ON": "Ổn", "CHU_Y": "Chú ý", "VUOT": "Vượt"}
CONCLUSIONS = {"DA_KHAC_PHUC": "Đã khắc phục", "CHAP_NHAN_VUOT": "Chấp nhận vượt", "CAP_NHAT_NGAN_SACH": "Sẽ cập nhật ngân sách (B5)"}
NCR_STATUS = {"MO": "Mở", "DA_GIAI_TRINH": "Đã giải trình", "DONG": "Đóng"}
ASSUMPTION = ("Dự trù cuối (FC) = thực tế luỹ kế + (ngân sách − kế hoạch luỹ kế): giả định phần còn lại làm đúng kế hoạch và khoản chênh đang có không tự bù. "
              "Nếu chi ít chỉ vì công việc chậm thì thực tế cuối có thể cao hơn. Chỉ số theo khối lượng đạt được (EVM) sẽ làm ở đợt sau.")


# ---------------------------------------------------------------- tính toán thuần

def level_of(bac: int, pv: int, ac: int, t5_bp: int, t6_bp: int, vo: bool = False) -> str:
    """Mức ỔN/CHÚ Ý/VƯỢT bằng số nguyên chính xác, so sánh 'lớn hơn' chặt (spec 007 mục 3)."""
    cv = ac - pv
    if vo or (bac == 0 and ac > 0) or (bac > 0 and cv * 10_000 > t5_bp * bac):
        return "VUOT"
    if cv > 0 or (pv > 0 and abs(cv) * 10_000 > t6_bp * pv) or (pv == 0 and ac > 0):
        return "CHU_Y"
    return "ON"


def derived(r: dict) -> dict:
    cv = r["ac_cum"] - r["pv_cum"]
    fc = r["ac_cum"] + (r["bac"] - r["pv_cum"])
    over_plan = r["pv_cum"] == 0 and r["ac_cum"] > 0
    return {**r, "cv": cv, "fc": fc, "cv_pct": None if r["pv_cum"] == 0 else money.percent_str(cv, r["pv_cum"]),
            "ov_pct": None if r["bac"] == 0 else money.percent_str(cv, r["bac"]), "over_plan": over_plan,
            "level_text": LEVEL_NAMES[r["level_name"]], "proposal": {"VUOT": "5", "CHU_Y": "6"}.get(r["level_name"])}


def compute(db: Session, project: Project, k: int, version, tree: Tree | None = None) -> list[dict]:
    """Số liệu mọi nút (lá của Rev hiệu lực và các nút cha) tính đến hết kỳ k."""
    tree = tree or load_tree(db, project.id)
    leaves = b2svc.leaf_budgets(db, project)
    keep = set(leaves)
    for n in list(leaves):
        keep |= tree.ancestors(n)
    nodes = [tree.by_id[i] for i in keep]

    def leaf_of(nid: int) -> int | None:
        return nid if nid in leaves else next(iter(tree.ancestors(nid) & set(leaves)), None)

    p1 = project.period1_start
    pv_p, pv_c = defaultdict(int), defaultdict(int)
    if version is not None:
        for c in db.scalars(select(PlanCell).where(PlanCell.version_id == version.id, PlanCell.deleted_at.is_(None))):
            pk = weeks.week_period(p1, c.week_start) if p1 else None
            if pk is None or pk > k or c.project_code_id not in leaves:
                continue
            pv_c[c.project_code_id] += c.amount
            if pk == k:
                pv_p[c.project_code_id] += c.amount
    ac_p, ac_c, ac_u = defaultdict(int), defaultdict(int), defaultdict(int)
    for (nid, pk), (amount, unchecked) in b3svc.counted_sums(db, project).items():
        lf = leaf_of(nid)
        if lf is None or pk > k:
            continue
        ac_c[lf] += amount
        ac_u[lf] += unchecked
        if pk == k:
            ac_p[lf] += amount
    roll = {name: ct.rollup(nodes, dict(d)) for name, d in
            (("bac", leaves), ("pv_period", pv_p), ("pv_cum", pv_c), ("ac_period", ac_p), ("ac_cum", ac_c), ("ac_unchecked_cum", ac_u))}
    vo = {f.project_code_id for f in db.scalars(select(VoFlag).where(VoFlag.project_id == project.id, VoFlag.active.is_(True), VoFlag.deleted_at.is_(None)))}
    rows = []
    for n in sorted(nodes, key=lambda x: x.code):
        r = {name: roll[name].get(n.id, 0) for name in roll}
        flag = n.level == 1 and n.id in vo
        rows.append({"project_code_id": n.id, "code": n.code, "name": n.name, "level": n.level, "parent_code_id": n.parent_id, **r, "vo_flag": flag,
                     "level_name": level_of(r["bac"], r["pv_cum"], r["ac_cum"], project.threshold5_bp, project.threshold6_bp, flag)})
    return rows


# ---------------------------------------------------------------- chốt kỳ: sinh báo cáo và NCR

def _audit(db: Session, actor: User, action: str, otype: str, obj_id, project: Project, before, after, summary: str, ip=None) -> None:
    audit.record(db, action=action, user_id=actor.id, email=actor.email, object_type=otype, object_id=obj_id, project_id=project.id,
                 before=before, after=after, summary=summary, ip=ip)


def on_close(db: Session, actor: User, project: Project, k: int) -> None:
    """Gọi trong giao dịch chốt kỳ: lưu báo cáo bất biến và mở hoặc cập nhật NCR."""
    rev, version = b1svc.effective_rev(db, project.id), b2svc.effective_version(db, project.id)
    if rev is None or version is None:
        raise rule("report_inputs", "Chưa có Rev hoặc KH chi tiết đã duyệt để lập báo cáo kỳ.", "Duyệt Rev (B1) và KH chi tiết (B2) trước.")
    if db.scalar(select(PeriodReport.id).where(PeriodReport.project_id == project.id, PeriodReport.period_number == k)):
        raise rule("report_exists", f"Báo cáo kỳ {k} đã có và không ghi đè.", "", 409)
    tree = load_tree(db, project.id)
    rows = compute(db, project, k, version, tree)
    rep = PeriodReport(project_id=project.id, period_number=k, rev_id=rev.id, plan_version_id=version.id, threshold5_bp=project.threshold5_bp,
                       threshold6_bp=project.threshold6_bp, generated_at=clock.now(), generated_by=actor.id)
    db.add(rep)
    db.flush()
    for r in rows:
        db.add(ReportRow(report_id=rep.id, project_code_id=r["project_code_id"], code=r["code"], name=r["name"], level=r["level"], parent_code_id=r["parent_code_id"],
                         bac=r["bac"], pv_period=r["pv_period"], pv_cum=r["pv_cum"], ac_period=r["ac_period"], ac_cum=r["ac_cum"], ac_unchecked_cum=r["ac_unchecked_cum"],
                         level_name=r["level_name"], vo_flag=r["vo_flag"]))
    _audit(db, actor, "report.generate", "period_report", rep.id, project, None, {"period": k, "rev": rev.number, "plan": version.number, "rows": len(rows)},
           f"Sinh báo cáo kỳ {k}")
    opened = 0
    for r in rows:
        if r["level"] != 1 or r["level_name"] != "VUOT":
            continue
        d = derived(r)
        ov = (d["ov_pct"] or "0,00") + "%"
        cur = db.scalar(select(Ncr).where(Ncr.project_id == project.id, Ncr.project_code_id == r["project_code_id"], Ncr.status != "DONG", Ncr.deleted_at.is_(None)))
        if cur is not None:
            db.add(NcrEvent(ncr_id=cur.id, user_id=None, text=f"Kỳ {k} vẫn VƯỢT, OV% = {ov}", at=clock.now()))
            _audit(db, actor, "ncr.update", "ncr", cur.id, project, None, {"period": k, "ov": ov}, f"{cur.number}: kỳ {k} vẫn vượt")
            continue
        closed = db.scalar(select(Ncr).where(Ncr.project_id == project.id, Ncr.project_code_id == r["project_code_id"], Ncr.status == "DONG").order_by(Ncr.id.desc()))
        seq = (db.scalar(select(Ncr.seq).where(Ncr.project_id == project.id).order_by(Ncr.seq.desc())) or 0) + 1
        depts = sorted(tree.eff.get(r["project_code_id"], ()))
        n = Ncr(project_id=project.id, seq=seq, number=f"NCR-{project.code}-{seq:03d}", project_code_id=r["project_code_id"], period_number=k, bac=r["bac"], ac=r["ac_cum"],
                fc=d["fc"], ov_text=ov, due_date=clock.today() + timedelta(days=project.ncr_explain_days), department_id=depts[0] if depts else None,
                ref_ncr_id=closed.id if closed else None, created_by=actor.id, updated_by=actor.id)
        db.add(n)
        db.flush()
        db.add(NcrEvent(ncr_id=n.id, user_id=None, text=f"Tự mở khi chốt kỳ {k}: OV% = {ov}" + (f", tham chiếu {closed.number}" if closed else ""), at=clock.now()))
        _audit(db, actor, "ncr.open", "ncr", n.id, project, None, {"number": n.number, "code": r["code"], "period": k}, f"Mở {n.number} cho mã {r['code']}")
        opened += 1
    db.flush()


b3svc.CLOSE_HOOKS[:] = [h for h in b3svc.CLOSE_HOOKS if getattr(h, "__name__", "") != "on_close"] + [on_close]


# ---------------------------------------------------------------- đọc báo cáo

def _need_view(access: Access, project: Project) -> None:
    if not can(access, "reports.view", project.id):
        raise rule("forbidden", "Bạn chưa có quyền xem báo cáo của dự án này.", "", 403)


def _filter(rows: list[dict], tree: Tree, access: Access, project: Project) -> list[dict]:
    vis = tree.visible_ids(access, project.id)
    return rows if vis is None else [r for r in rows if r["project_code_id"] in vis]


def closed_reports(db: Session, project_id: int) -> list[PeriodReport]:
    return list(db.scalars(select(PeriodReport).where(PeriodReport.project_id == project_id).order_by(PeriodReport.period_number)))


def get_report(db: Session, project_id: int, k: int) -> PeriodReport | None:
    return db.scalar(select(PeriodReport).where(PeriodReport.project_id == project_id, PeriodReport.period_number == k))


def _stored_rows(db: Session, rep: PeriodReport) -> list[dict]:
    out = []
    for r in db.scalars(select(ReportRow).where(ReportRow.report_id == rep.id).order_by(ReportRow.code)):
        out.append({"project_code_id": r.project_code_id, "code": r.code, "name": r.name, "level": r.level, "parent_code_id": r.parent_code_id, "bac": r.bac,
                    "pv_period": r.pv_period, "pv_cum": r.pv_cum, "ac_period": r.ac_period, "ac_cum": r.ac_cum, "ac_unchecked_cum": r.ac_unchecked_cum,
                    "level_name": r.level_name, "vo_flag": r.vo_flag})
    return out


def report_view(db: Session, project: Project, access: Access, k: int | None) -> dict:
    """k=None: báo cáo tạm tính của kỳ đang mở; có k: báo cáo đã chốt, đọc từ bản đã lưu."""
    _need_view(access, project)
    tree = load_tree(db, project.id)
    if k is None:
        cur = periods.period_of(project, clock.today()) if project.period1_start else None
        if cur is None:
            return {"provisional": True, "label": "Tạm tính, chưa chốt", "period": None, "rows": [], "assumption": ASSUMPTION, "message": "Dự án chưa vào kỳ nào."}
        rows = compute(db, project, cur, b2svc.effective_version(db, project.id), tree)
        meta = {"provisional": True, "label": "Tạm tính, chưa chốt", "period": cur, "thresholds": {"t5_bp": project.threshold5_bp, "t6_bp": project.threshold6_bp}}
    else:
        rep = get_report(db, project.id, k)
        if rep is None:
            raise not_found()
        rows = _stored_rows(db, rep)
        rev, ver = db.get(Rev, rep.rev_id), db.get(PlanVersion, rep.plan_version_id)
        meta = {"provisional": False, "label": f"Báo cáo kỳ {k} đã chốt", "period": k, "generated_at": rep.generated_at.isoformat(), "rev": rev.number if rev else None,
                "plan_version": ver.number if ver else None, "thresholds": {"t5_bp": rep.threshold5_bp, "t6_bp": rep.threshold6_bp}}
    rows = [derived(r) for r in _filter(rows, tree, access, project)]
    return {**meta, "rows": rows, "assumption": ASSUMPTION}


def drill(db: Session, project: Project, access: Access, k: int | None, node_id: int, kind: str) -> dict:
    """Dòng cấu thành của số PV hoặc AC tại một code (spec 007 mục 4)."""
    _need_view(access, project)
    tree = load_tree(db, project.id)
    vis = tree.visible_ids(access, project.id)
    if node_id not in tree.by_id or (vis is not None and node_id not in vis):
        raise not_found()
    if kind not in ("pv", "ac"):
        raise rule("kind_invalid", "Chọn xem kế hoạch (pv) hoặc thực tế (ac).", "", 422)
    cur = periods.period_of(project, clock.today()) if k is None else k
    sub = {node_id} | tree.descendants(node_id)
    leaves = b2svc.leaf_budgets(db, project)
    items, total = [], 0
    if kind == "pv":
        rep = get_report(db, project.id, k) if k is not None else None
        ver = db.get(PlanVersion, rep.plan_version_id) if rep else b2svc.effective_version(db, project.id)
        for c in (b2svc.cells_of(db, ver.id) if ver else []):
            pk = weeks.week_period(project.period1_start, c.week_start) if project.period1_start else None
            if c.project_code_id in sub and pk is not None and cur is not None and pk <= cur and c.amount:
                items.append({"code": tree.code(c.project_code_id), "week": c.week_start.isoformat(), "period": pk, "amount": c.amount})
                total += c.amount
    else:
        rules = b3svc.source_rules(db, project, tree)
        for l in b3svc.lines_of(db, project.id):
            pk = periods.period_of(project, l.date)
            lf = l.project_code_id if l.project_code_id in leaves else next(iter(tree.ancestors(l.project_code_id) & set(leaves)), None)
            if lf in sub and lf is not None and b3svc.is_counted(l, rules, tree) and pk is not None and cur is not None and pk <= cur:
                items.append({"id": l.id, "code": tree.code(l.project_code_id), "date": l.date.isoformat(), "period": pk, "doc_no": l.doc_no, "party": l.party,
                              "amount": l.amount, "check_status": l.check_status, "source": l.source})
                total += l.amount
    return {"code": tree.code(node_id), "kind": kind, "period": cur, "items": items, "total": total}


# ---------------------------------------------------------------- cờ VO

def set_vo_flag(db: Session, actor: User, access: Access, project: Project, node_id: int, active: bool, note: str | None, ip: str | None = None) -> dict:
    if not can(access, "period.close", project.id):
        raise rule("forbidden", "Chỉ QS bật hoặc tắt cờ VO chờ xử lý.", "", 403)
    tree = load_tree(db, project.id)
    if node_id not in tree.by_id or tree.by_id[node_id].level != 1:
        raise rule("code_invalid", "Cờ VO chỉ đặt trên mã cấp 1.", "", 422)
    f = db.scalar(select(VoFlag).where(VoFlag.project_id == project.id, VoFlag.project_code_id == node_id))
    before = {"active": f.active, "note": f.note} if f else {"active": False}
    if f is None:
        f = VoFlag(project_id=project.id, project_code_id=node_id, created_by=actor.id)
        db.add(f)
    f.active, f.note, f.updated_by, f.deleted_at = bool(active), ((note or "").strip()[:500] or None), actor.id, None
    db.flush()
    _audit(db, actor, "vo.flag", "vo_flag", f.id, project, before, {"active": f.active, "note": f.note, "code": tree.code(node_id)},
           f"{'Bật' if f.active else 'Tắt'} cờ VO chờ xử lý cho mã {tree.code(node_id)}", ip)
    db.commit()
    return {"project_code_id": node_id, "active": f.active, "note": f.note}


# ---------------------------------------------------------------- NCR

def _ncr_dict(n: Ncr, tree: Tree, today: date) -> dict:
    overdue = (today - n.due_date).days if n.status == "MO" and today > n.due_date else 0
    return {"id": n.id, "number": n.number, "code": tree.code(n.project_code_id), "code_name": tree.name(n.project_code_id), "project_code_id": n.project_code_id,
            "period": n.period_number, "bac": n.bac, "ac": n.ac, "fc": n.fc, "ov": n.ov_text, "cause": n.cause, "action": n.action, "due_date": n.due_date.isoformat(),
            "department_id": n.department_id, "status": n.status, "status_name": NCR_STATUS[n.status], "conclusion": n.conclusion,
            "conclusion_name": CONCLUSIONS.get(n.conclusion or ""), "ref_ncr_id": n.ref_ncr_id, "overdue_days": overdue, "version": n.version}


def _ncrs(db: Session, project_id: int) -> list[Ncr]:
    return list(db.scalars(select(Ncr).where(Ncr.project_id == project_id, Ncr.deleted_at.is_(None)).order_by(Ncr.seq)))


def list_ncrs(db: Session, project: Project, access: Access, status: str | None = None) -> dict:
    _need_view(access, project)
    tree = load_tree(db, project.id)
    vis = tree.visible_ids(access, project.id)
    today = clock.today()
    items = [_ncr_dict(n, tree, today) for n in _ncrs(db, project.id) if (vis is None or n.project_code_id in vis) and (not status or n.status == status)]
    return {"items": items, "can_close": can(access, "ncr.close", project.id), "can_explain": can(access, "ncr.explain", project.id)}


def _get_ncr(db: Session, project: Project, access: Access, ncr_id: int) -> tuple[Ncr, Tree]:
    n = db.get(Ncr, ncr_id)
    if n is None or n.project_id != project.id or n.deleted_at is not None:
        raise not_found()
    tree = load_tree(db, project.id)
    vis = tree.visible_ids(access, project.id)
    if vis is not None and n.project_code_id not in vis:
        raise not_found()
    return n, tree


def ncr_detail(db: Session, project: Project, access: Access, ncr_id: int) -> dict:
    _need_view(access, project)
    n, tree = _get_ncr(db, project, access, ncr_id)
    events = list(db.scalars(select(NcrEvent).where(NcrEvent.ncr_id == n.id).order_by(NcrEvent.id)))
    names = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_({e.user_id for e in events if e.user_id} or {-1})))}
    return {**_ncr_dict(n, tree, clock.today()), "events": [{"text": e.text, "by": names.get(e.user_id), "at": e.at.isoformat()} for e in events]}


def _event(db: Session, n: Ncr, actor: User, text: str) -> None:
    db.add(NcrEvent(ncr_id=n.id, user_id=actor.id, text=text, at=clock.now()))


def explain(db: Session, actor: User, access: Access, project: Project, ncr_id: int, cause: str | None, action: str | None, ip: str | None = None) -> dict:
    if not can(access, "ncr.explain", project.id):
        raise rule("forbidden", "Chỉ trưởng phòng và nhân viên phòng phụ trách giải trình NCR.", "", 403)
    n, tree = _get_ncr(db, project, access, ncr_id)
    if n.status != "MO":
        raise rule("ncr_state", f"{n.number} đang ở trạng thái {NCR_STATUS[n.status]} nên chưa giải trình được.", "Chỉ giải trình khi NCR đang Mở.", 409)
    c, a = (cause or "").strip(), (action or "").strip()
    errs = {k: "Nhập ít nhất 20 ký tự." for k, v in (("cause", c), ("action", a)) if len(v) < 20}
    if errs:
        raise rule("explain_short", "Nguyên nhân và hành động khắc phục mỗi mục cần ít nhất 20 ký tự.", "Mô tả rõ nguyên nhân và việc sẽ làm.", 422, errs)
    n.cause, n.action, n.status, n.updated_by = c, a, "DA_GIAI_TRINH", actor.id
    n.version += 1
    _event(db, n, actor, "Đã giải trình")
    _audit(db, actor, "ncr.explain", "ncr", n.id, project, {"status": "MO"}, {"status": n.status}, f"Giải trình {n.number}", ip)
    db.commit()
    return _ncr_dict(n, tree, clock.today())


def close_ncr(db: Session, actor: User, access: Access, project: Project, ncr_id: int, conclusion: str | None, ip: str | None = None) -> dict:
    if not can(access, "ncr.close", project.id):
        raise rule("forbidden", "Chỉ PM/SM đóng NCR.", "", 403)
    n, tree = _get_ncr(db, project, access, ncr_id)
    if n.status != "DA_GIAI_TRINH":
        raise rule("ncr_state", "Chỉ đóng NCR đã giải trình.", "Chờ phòng phụ trách giải trình.", 409)
    if conclusion not in CONCLUSIONS:
        raise rule("conclusion_required", "Chọn kết luận khi đóng NCR.", "Đã khắc phục, Chấp nhận vượt hoặc Sẽ cập nhật ngân sách (B5).", 422, {"conclusion": "Chọn kết luận."})
    n.status, n.conclusion, n.closed_by, n.closed_at, n.updated_by = "DONG", conclusion, actor.id, clock.now(), actor.id
    n.version += 1
    _event(db, n, actor, f"Đóng: {CONCLUSIONS[conclusion]}")
    _audit(db, actor, "ncr.close", "ncr", n.id, project, {"status": "DA_GIAI_TRINH"}, {"status": "DONG", "conclusion": conclusion}, f"Đóng {n.number}: {CONCLUSIONS[conclusion]}", ip)
    db.commit()
    return _ncr_dict(n, tree, clock.today())


def return_ncr(db: Session, actor: User, access: Access, project: Project, ncr_id: int, reason: str | None, ip: str | None = None) -> dict:
    if not can(access, "ncr.close", project.id):
        raise rule("forbidden", "Chỉ PM/SM trả lại NCR.", "", 403)
    n, tree = _get_ncr(db, project, access, ncr_id)
    if n.status != "DA_GIAI_TRINH":
        raise rule("ncr_state", "Chỉ trả lại NCR đã giải trình.", "", 409)
    why = require_reason(reason, 10)
    n.status, n.updated_by = "MO", actor.id
    n.version += 1
    _event(db, n, actor, f"Trả lại: {why}")
    _audit(db, actor, "ncr.return", "ncr", n.id, project, {"status": "DA_GIAI_TRINH"}, {"status": "MO", "reason": why}, f"Trả lại {n.number}: {why}", ip)
    db.commit()
    return _ncr_dict(n, tree, clock.today())


# ---------------------------------------------------------------- bảng điều khiển

def _summary(rows: list[dict]) -> dict:
    top = [r for r in rows if r["level"] == 1]
    counts = {k: sum(1 for r in top if r["level_name"] == k) for k in LEVEL_NAMES}
    return {"counts": counts, "bac": sum(r["bac"] for r in top), "pv": sum(r["pv_cum"] for r in top), "ac": sum(r["ac_cum"] for r in top),
            "fc": sum(r["ac_cum"] + r["bac"] - r["pv_cum"] for r in top)}


def dashboard(db: Session, project: Project, access: Access) -> dict:
    _need_view(access, project)
    tree = load_tree(db, project.id)
    reps = closed_reports(db, project.id)
    series = []
    for rep in reps:
        rows = [derived(r) for r in _filter(_stored_rows(db, rep), tree, access, project)]
        s = _summary(rows)
        series.append({"period": rep.period_number, "pv": s["pv"], "ac": s["ac"]})
    latest = report_view(db, project, access, reps[-1].period_number) if reps else report_view(db, project, access, None)
    top = [r for r in latest["rows"] if r["level"] == 1]
    today = clock.today()
    vis = tree.visible_ids(access, project.id)
    ncrs = [_ncr_dict(n, tree, today) for n in _ncrs(db, project.id) if n.status != "DONG" and (vis is None or n.project_code_id in vis)]
    return {"basis": latest["label"], "period": latest["period"], "provisional": latest["provisional"], "summary": _summary(latest["rows"]), "series": series,
            "bars": [{"code": r["code"], "name": r["name"], "cv": r["cv"], "level": r["level_name"]} for r in top], "rows": latest["rows"], "ncrs": ncrs,
            "assumption": ASSUMPTION}


def overview(db: Session, access: Access) -> dict:
    """Trang chủ toàn hệ thống: gom dự án người này có quyền xem báo cáo (spec 007 mục 5)."""
    ids = visible_project_ids(db, access)
    stmt = select(Project).where(Project.deleted_at.is_(None))
    if ids is not None:
        stmt = stmt.where(Project.id.in_(ids or {-1}))
    out, today = [], clock.today()
    for p in db.scalars(stmt.order_by(Project.code)):
        if not can(access, "reports.view", p.id):
            continue
        reps = closed_reports(db, p.id)
        tree = load_tree(db, p.id)
        vis = tree.visible_ids(access, p.id)
        counts, s = {k: 0 for k in LEVEL_NAMES}, None
        if reps:
            rows = [derived(r) for r in _filter(_stored_rows(db, reps[-1]), tree, access, p)]
            s = _summary(rows)
            counts = s["counts"]
        ncrs = [n for n in _ncrs(db, p.id) if n.status != "DONG" and (vis is None or n.project_code_id in vis)]
        out.append({"project_id": p.id, "code": p.code, "name": p.name, "last_period": reps[-1].period_number if reps else None, "counts": counts,
                    "open_ncr": len(ncrs), "overdue_ncr": sum(1 for n in ncrs if n.status == "MO" and today > n.due_date),
                    "summary": s if can(access, "reports.view", p.id) else None})
    return {"projects": out}


def _time_progress(start: date | None, end: date | None, today: date, closed: bool) -> dict:
    """Thanh thời gian của bảng tổng (spec 020 mục 3). `state`: NO_DATES, NOT_STARTED, RUNNING, PAST_END."""
    if start is None or end is None or end <= start:
        return {"state": "NO_DATES", "pct": None}
    if today < start:
        return {"state": "NOT_STARTED", "pct": 0.0}
    if today > end and not closed:
        return {"state": "PAST_END", "pct": 100.0}
    pct = min(100.0, (today - start).days * 100 / (end - start).days)
    return {"state": "RUNNING", "pct": round(pct, 1)}


def cost_summary(db: Session, access: Access, p: Project) -> tuple[dict | None, str | None]:
    """Chi phí so với kế hoạch từ báo cáo kỳ chốt mới nhất của một dự án (dùng cho `portfolio` và xem gộp spec 021).

    Trả `(cost, cost_note)`: `cost` là None nếu chưa chốt kỳ hoặc người xem không đủ quyền/phạm vi; `cost_note` nói lý do
    (NO_REPORT: chưa chốt kỳ, NO_RIGHT: không đủ quyền xem), None khi có `cost`.
    """
    reps = closed_reports(db, p.id)
    cost = None
    full_scope = get_scope(access, p.id).all_codes
    if can(access, "reports.view", p.id) and full_scope and reps:
        rep = reps[-1]
        rows = [derived(r) for r in _filter(_stored_rows(db, rep), load_tree(db, p.id), access, p) if r["level"] == 1]
        bac, pv, ac = (sum(r[k] for r in rows) for k in ("bac", "pv_cum", "ac_cum"))
        pct = (lambda x: None if bac <= 0 else round(x * 100 / bac, 1))
        cost = {"period": rep.period_number, "bac": bac, "pv": pv, "ac": ac, "ac_pct": pct(ac), "pv_pct": pct(pv),
                "level": level_of(bac, pv, ac, rep.threshold5_bp, rep.threshold6_bp)}
    if cost:
        return cost, None
    # lý do không có thanh chi phí, để giao diện ghi đúng chữ: NO_REPORT (chưa chốt kỳ), NO_RIGHT (xem ở B4)
    return None, ("NO_REPORT" if (can(access, "reports.view", p.id) and full_scope) else "NO_RIGHT")


def portfolio(db: Session, access: Access) -> dict:
    """Bảng tổng các dự án ở trang chủ (spec 020): mỗi dự án người này thấy là một dòng."""
    ids = visible_project_ids(db, access)
    stmt = select(Project).where(Project.deleted_at.is_(None))
    if ids is not None:
        stmt = stmt.where(Project.id.in_(ids or {-1}))
    out, today = [], clock.today()
    for p in db.scalars(stmt.order_by(Project.code)):
        contract = b0svc.get_contract(db, p.id)
        if not can(access, "contract_value.view", p.id):
            value = None
        else:
            value = contract.value if contract else 0
        updated = p.end_moved_at                                                 # chỉ có khi dự án đã dời ngày hoàn thành (trễ)
        cost, cost_note = cost_summary(db, access, p)
        out.append({
            "project_id": p.id, "code": p.code, "name": p.name, "status": p.status, "status_name": STATUS_NAMES.get(p.status, p.status),
            "cover_url": cover_url(p),                                              # ảnh đại diện (slide ở Trang chủ); None nếu chưa có
            "value": value, "has_contract": contract is not None,
            "start_date": p.start_date.isoformat() if p.start_date else None, "end_date": p.end_date.isoformat() if p.end_date else None,
            "updated_at": updated.isoformat() if updated else None, "moved_from": p.end_moved_from.isoformat() if p.end_moved_from else None,
            "moved_reason": p.end_moved_reason,
            # Vượt/trễ so với ngày hoàn thành chốt hợp đồng: dương = sớm hơn (vượt tiến độ), âm = muộn hơn (trễ); None nếu thiếu ngày
            "end_baseline": p.end_baseline.isoformat() if p.end_baseline else None,
            "schedule_days": (p.end_baseline - p.end_date).days if p.end_baseline and p.end_date else None,
            "time": _time_progress(p.start_date, p.end_date, today, p.status == "DONG"),
            "cost": cost,
            "cost_note": cost_note,
        })
    return {"projects": out, "level_names": LEVEL_NAMES, "today": today.isoformat()}   # `today` để trục Gantt dùng cùng ngày với máy chủ


def _inbox_provider(db: Session, access: Access, user: User) -> list[inbox.InboxItem]:
    out, today = [], clock.today()
    for pid in access.project_roles:
        p = db.get(Project, pid)
        if p is None or p.status != STATUS_RUNNING:
            continue
        for n in _ncrs(db, pid):
            link = f"/du-an/ncr?project={pid}"
            if n.status == "MO" and can(access, "ncr.explain", pid) and (n.department_id is None or n.department_id in access.department_ids):
                late = f" (Quá hạn {(today - n.due_date).days} ngày)" if today > n.due_date else ""
                out.append(inbox.InboxItem("ncr_explain", f"Giải trình {n.number}{late}", n.created_at, link, project_id=pid,
                                           code_department_ids=frozenset({n.department_id}) if n.department_id else None))
            if n.status == "DA_GIAI_TRINH" and can(access, "ncr.close", pid):
                out.append(inbox.InboxItem("ncr_close", f"Xem và đóng {n.number}", n.updated_at, link, project_id=pid))
    return out


inbox.register_provider("b4", _inbox_provider)
_ = (ReportRow, load_access)
