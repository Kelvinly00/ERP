from sqlalchemy import Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.base_model import BaseDocMixin
from app.core.database import Base
from app.core.meta import register_doctype

CRM_PERMS = {
    "Administrator": ["read", "write", "create", "delete", "submit"],
    "Sales User": ["read", "write", "create", "submit"],
}
PURCHASE_PERMS = {
    "Administrator": ["read", "write", "create", "delete", "submit"],
    "Purchase User": ["read", "write", "create", "submit"],
}


@register_doctype("Customer", module="Sales", permissions=CRM_PERMS)
class Customer(Base, BaseDocMixin):
    __tablename__ = "customer"
    customer_name = Column(String(255), nullable=False)
    customer_group = Column(String(140))
    territory = Column(String(140))


@register_doctype("Supplier", module="Purchase", permissions=PURCHASE_PERMS)
class Supplier(Base, BaseDocMixin):
    __tablename__ = "supplier"
    supplier_name = Column(String(255), nullable=False)
    supplier_group = Column(String(140))


@register_doctype("Lead", module="CRM", permissions=CRM_PERMS)
class Lead(Base, BaseDocMixin):
    __tablename__ = "lead"
    lead_name = Column(String(255))
    company_name = Column(String(255))
    status = Column(String(50), default="Open")


@register_doctype("Quotation", module="Sales", permissions=CRM_PERMS)
class Quotation(Base, BaseDocMixin):
    __tablename__ = "quotation"
    customer_id = Column(Integer, ForeignKey("customer.id"))
    posting_date = Column(String(20))
    grand_total = Column(Float, default=0)
    items = relationship("QuotationItem", cascade="all, delete-orphan")


class QuotationItem(Base):
    __tablename__ = "quotation_item"
    id = Column(Integer, primary_key=True)
    parent_id = Column(Integer, ForeignKey("quotation.id"))
    item_code = Column(String(140))
    qty = Column(Float, default=0)
    rate = Column(Float, default=0)


@register_doctype("Sales Order", module="Sales", permissions=CRM_PERMS)
class SalesOrder(Base, BaseDocMixin):
    __tablename__ = "sales_order"
    customer_id = Column(Integer, ForeignKey("customer.id"))
    posting_date = Column(String(20))
    grand_total = Column(Float, default=0)
    items = relationship("SalesOrderItem", cascade="all, delete-orphan")


class SalesOrderItem(Base):
    __tablename__ = "sales_order_item"
    id = Column(Integer, primary_key=True)
    parent_id = Column(Integer, ForeignKey("sales_order.id"))
    item_code = Column(String(140))
    qty = Column(Float, default=0)
    rate = Column(Float, default=0)


@register_doctype("Purchase Order", module="Purchase", permissions=PURCHASE_PERMS)
class PurchaseOrder(Base, BaseDocMixin):
    __tablename__ = "purchase_order"
    supplier_id = Column(Integer, ForeignKey("supplier.id"))
    posting_date = Column(String(20))
    grand_total = Column(Float, default=0)
    items = relationship("PurchaseOrderItem", cascade="all, delete-orphan")


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_item"
    id = Column(Integer, primary_key=True)
    parent_id = Column(Integer, ForeignKey("purchase_order.id"))
    item_code = Column(String(140))
    qty = Column(Float, default=0)
    rate = Column(Float, default=0)
