from sqlalchemy import Column, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.core.base_model import BaseDocMixin
from app.core.database import Base
from app.core.meta import register_doctype

STOCK_PERMS = {
    "Administrator": ["read", "write", "create", "delete", "submit"],
    "Stock User": ["read", "write", "create", "submit"],
}


@register_doctype("Item", module="Inventory", permissions=STOCK_PERMS)
class Item(Base, BaseDocMixin):
    __tablename__ = "item"
    item_code = Column(String(140), unique=True, nullable=False)
    item_name = Column(String(255))
    uom = Column(String(20), default="Nos")
    item_group = Column(String(140))
    standard_rate = Column(Float, default=0)


@register_doctype("Warehouse", module="Inventory", permissions=STOCK_PERMS)
class Warehouse(Base, BaseDocMixin):
    __tablename__ = "warehouse"
    warehouse_name = Column(String(255), unique=True, nullable=False)


@register_doctype("Stock Entry", module="Inventory", permissions=STOCK_PERMS)
class StockEntry(Base, BaseDocMixin):
    __tablename__ = "stock_entry"
    posting_date = Column(String(20))
    purpose = Column(String(20))  # Receipt / Issue / Transfer / Manufacture
    items = relationship("StockEntryItem", cascade="all, delete-orphan")


class StockEntryItem(Base):
    __tablename__ = "stock_entry_item"
    id = Column(Integer, primary_key=True)
    parent_id = Column(Integer, ForeignKey("stock_entry.id"))
    item_id = Column(Integer, ForeignKey("item.id"))
    warehouse_id = Column(Integer, ForeignKey("warehouse.id"))
    qty = Column(Float, default=0)
    rate = Column(Float, default=0)


class Bin(Base):
    """Current stock balance per item/warehouse -- same role as Frappe's Bin doctype."""

    __tablename__ = "bin"
    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("item.id"))
    warehouse_id = Column(Integer, ForeignKey("warehouse.id"))
    actual_qty = Column(Float, default=0)
    __table_args__ = (UniqueConstraint("item_id", "warehouse_id"),)
