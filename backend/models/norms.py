"""Định mức nội bộ AZB (spec 024, 04/12/2026): bộ lõi của file AZB_DINHMUC_MASTER_STRUCTURE.

Không nạp dự án, nhà cung cấp, giá (file ghi rõ là dữ liệu mẫu/placeholder). Khoá là mã gốc của file (D01, W001, U16,
NORM_CODE, RES_CODE) để nạp lại nhiều lần không sinh trùng.
"""
from sqlalchemy import Boolean, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class NormUnit(Base):
    __tablename__ = "norm_units"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)            # U01...
    unit_code: Mapped[str] = mapped_column(String(30))                    # m, m2, cọc...
    name: Mapped[str] = mapped_column(String(100))
    name_en: Mapped[str | None] = mapped_column(String(100), default=None)
    kind: Mapped[str | None] = mapped_column(String(30), default=None)    # Chiều dài, Diện tích...
    base_unit: Mapped[str | None] = mapped_column(String(30), default=None)
    factor: Mapped[float | None] = mapped_column(Float, default=None)
    note: Mapped[str | None] = mapped_column(String(300), default=None)


class NormDiscipline(Base):
    __tablename__ = "norm_disciplines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)            # D01...
    pt_qs_code: Mapped[str | None] = mapped_column(String(20), default=None)
    disc_code: Mapped[str | None] = mapped_column(String(40), default=None)
    name: Mapped[str] = mapped_column(String(200))
    name_en: Mapped[str | None] = mapped_column(String(200), default=None)
    phase: Mapped[str | None] = mapped_column(String(100), default=None)
    note: Mapped[str | None] = mapped_column(String(300), default=None)


class NormWorkType(Base):
    __tablename__ = "norm_work_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)            # WT01...
    wt_code: Mapped[str | None] = mapped_column(String(20), default=None)  # A, B... TG
    name: Mapped[str] = mapped_column(String(200))
    name_en: Mapped[str | None] = mapped_column(String(200), default=None)
    form: Mapped[str | None] = mapped_column(String(30), default=None)    # Tự làm, Thầu phụ


class NormWbs(Base):
    __tablename__ = "norm_wbs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)            # W001...
    wbs_code: Mapped[str | None] = mapped_column(String(80), default=None)
    name: Mapped[str] = mapped_column(String(300))
    discipline_code: Mapped[str | None] = mapped_column(String(10), default=None, index=True)
    work_type_code: Mapped[str | None] = mapped_column(String(10), default=None, index=True)
    note: Mapped[str | None] = mapped_column(String(300), default=None)


class Norm(Base):
    """Mã định mức / công tác. `status`: OK = có VT/NC/MTC tính giá được; LUMP_SUM = thầu phụ trọn gói."""

    __tablename__ = "norms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    status: Mapped[str] = mapped_column(String(20))
    discipline_code: Mapped[str | None] = mapped_column(String(10), default=None, index=True)
    work_type_code: Mapped[str | None] = mapped_column(String(10), default=None, index=True)
    wbs_code: Mapped[str | None] = mapped_column(String(10), default=None, index=True)
    unit_code: Mapped[str | None] = mapped_column(String(10), default=None)
    description: Mapped[str] = mapped_column(String(500))
    unit_text: Mapped[str | None] = mapped_column(String(30), default=None)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class NormResource(Base):
    """Tài nguyên: vật tư (VT), nhân công (NC), máy thi công (MTC). Chưa có giá."""

    __tablename__ = "norm_resources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(500))
    unit_code: Mapped[str | None] = mapped_column(String(10), default=None)
    unit_text: Mapped[str | None] = mapped_column(String(30), default=None)
    res_type: Mapped[str] = mapped_column(String(5), index=True)
    material_group: Mapped[str | None] = mapped_column(String(100), default=None)
    supply_package: Mapped[str | None] = mapped_column(String(100), default=None)
    lead_time_days: Mapped[int | None] = mapped_column(Integer, default=None)


class NormRecipe(Base):
    """Một dòng công thức: 1 đơn vị định mức cần `qty` tài nguyên, hao hụt `waste` (0,05 = 5 %).

    Khoá nạp lại là `source_id` (RECIPE_ID của file). Cùng một cặp (định mức, tài nguyên) có thể xuất hiện hai dòng
    (file gốc có 6 cặp như vậy), nên không đặt ràng buộc duy nhất trên cặp.
    """

    __tablename__ = "norm_recipes"
    __table_args__ = (Index("ix_norm_recipes_norm_code", "norm_code"), Index("ix_norm_recipes_res_code", "res_code"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(Integer, unique=True)
    norm_code: Mapped[str] = mapped_column(String(40))
    res_code: Mapped[str] = mapped_column(String(40))
    res_type: Mapped[str] = mapped_column(String(5))
    qty: Mapped[float] = mapped_column(Float)
    waste: Mapped[float] = mapped_column(Float, default=0.0)
    unit_text: Mapped[str | None] = mapped_column(String(30), default=None)

    @property
    def factor(self) -> float:
        """Hệ số cho 1 đơn vị định mức = qty × (1 + hao hụt)."""
        return self.qty * (1 + self.waste)
