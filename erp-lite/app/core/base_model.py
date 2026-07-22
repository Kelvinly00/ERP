from sqlalchemy import Column, DateTime, Integer, String, func


class BaseDocMixin:
    """Common columns every 'submittable' document shares, mirroring Frappe's
    standard doc fields (name/owner/docstatus/timestamps)."""

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(140), unique=True, index=True)
    docstatus = Column(Integer, default=0)  # 0=Draft, 1=Submitted, 2=Cancelled
    owner = Column(String(140))
    creation = Column(DateTime(timezone=True), server_default=func.now())
    modified = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    modified_by = Column(String(140))
