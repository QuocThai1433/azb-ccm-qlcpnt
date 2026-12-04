"""Gom mọi mô hình để Alembic và test thấy đủ lược đồ.

Mỗi lần thêm file mô hình mới, import nó ở đây rồi tạo migration (xem docs/huong-dan/04).
"""
from .audit import AuditLog  # noqa: F401
from .b0 import (Attachment, BidEstimate, BoqLine, Contract, Handover, HandoverNote, ImportBatch, ImportGroup)  # noqa: F401
from .b1 import Rev, RevApproval, RevLine  # noqa: F401
from .b2 import PlanApproval, PlanCell, PlanVersion, SupplyLine  # noqa: F401
from .b3 import CostLine, CostSourceRule, OutputLine, Period, StockMove  # noqa: F401
from .payment import Payment, PaymentLine  # noqa: F401
from .profit_plan import ProfitPlan, ProfitPlanLine  # noqa: F401
from .cashflow import CashflowBoqLine, CashflowItem, CashflowPlan  # noqa: F401
from .settlement import ContractSettlement, ContractSettlementLine  # noqa: F401
from .subcontract import PaymentTerm, Subcontract, SubcontractLine  # noqa: F401
from .khkk import ContractPlan, ContractPlanLine  # noqa: F401
from .library import LibraryFile, LibraryFolder  # noqa: F401
from .b4 import Ncr, NcrEvent, PeriodReport, ReportRow, VoFlag  # noqa: F401
from .b5 import ChangeApproval, ChangeLine, ChangeRequest  # noqa: F401
from .b7 import Settlement, SettlementApproval  # noqa: F401
from .bulk import BulkOperation, BulkOperationItem  # noqa: F401
from .base import Base, BaseEntity, UTCDateTime  # noqa: F401
from .cost_code import (CodeMapping, CostCodeTemplate, ProjectCodeDepartment, ProjectCostCode,  # noqa: F401
                        TemplateCodeDepartment)
from .department import Department, UserDepartment  # noqa: F401
from .project import Project  # noqa: F401
from .qltc import (ApprovalAction, ApprovalInstance, ApprovalInstanceStep, ApprovalProcess,  # noqa: F401
                   ApprovalProcessStep, CatalogItem, Partner, PartnerAccount, WorkGroup, WorkItem)
from .norms import Norm, NormDiscipline, NormRecipe, NormResource, NormUnit, NormWbs, NormWorkType  # noqa: F401
from .registration import RegistrationAttempt, RegistrationRequest  # noqa: F401
from .role import RoleAssignment  # noqa: F401
from .session import UserSession  # noqa: F401
from .throttle import LoginThrottle  # noqa: F401
from .user import User, normalize_email  # noqa: F401
