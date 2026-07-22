from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, func

from app.core.base_model import BaseDocMixin
from app.core.database import Base
from app.core.meta import register_doctype

MFG_PERMS = {
    "Administrator": ["read", "write", "create", "delete", "submit"],
    "Manufacturing User": ["read", "write", "create", "submit"],
}


@register_doctype("Work Order", module="Manufacturing", permissions=MFG_PERMS)
class WorkOrder(Base, BaseDocMixin):
    """生产工单: the root document a Cutting Order / Sewing Output / Quality
    Inspection / Packing List all hang off of."""

    __tablename__ = "work_order"
    item_code = Column(String(140))  # 成品款号
    qty_to_produce = Column(Float, default=0)
    sales_order_id = Column(Integer, ForeignKey("sales_order.id"), nullable=True)
    status = Column(String(30), default="Not Started")


@register_doctype("Cutting Order", module="Manufacturing", permissions=MFG_PERMS)
class CuttingOrder(Base, BaseDocMixin):
    """裁剪单"""

    __tablename__ = "cutting_order"
    work_order_id = Column(Integer, ForeignKey("work_order.id"))
    fabric_item_code = Column(String(140))
    qty_layers = Column(Float, default=0)
    qty_pieces_planned = Column(Float, default=0)
    qty_pieces_actual = Column(Float, default=0)


class SewingOutput(Base):
    """缝纫车间每日产量记录 -- an append-only log, not a submittable document."""

    __tablename__ = "sewing_output"
    id = Column(Integer, primary_key=True)
    work_order_id = Column(Integer, ForeignKey("work_order.id"))
    sewing_line = Column(String(50))
    operator = Column(String(140))
    produced_qty = Column(Float, default=0)
    defect_qty = Column(Float, default=0)
    report_date = Column(DateTime(timezone=True), server_default=func.now())


@register_doctype("Quality Inspection", module="Manufacturing", permissions=MFG_PERMS)
class QualityInspection(Base, BaseDocMixin):
    """质检单"""

    __tablename__ = "quality_inspection"
    work_order_id = Column(Integer, ForeignKey("work_order.id"))
    inspection_type = Column(String(30))  # In Process / Final
    sample_size = Column(Float, default=0)
    qty_accepted = Column(Float, default=0)
    qty_rejected = Column(Float, default=0)
    result = Column(String(20), default="Pending")


@register_doctype("Packing List", module="Manufacturing", permissions=MFG_PERMS)
class PackingList(Base, BaseDocMixin):
    """打包单"""

    __tablename__ = "packing_list"
    work_order_id = Column(Integer, ForeignKey("work_order.id"))
    carton_no = Column(String(50))
    qty_packed = Column(Float, default=0)
    gross_weight = Column(Float, default=0)
