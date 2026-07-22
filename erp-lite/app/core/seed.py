from sqlalchemy.orm import Session

from .database import Base, SessionLocal, engine
from .security import hash_password


def init_db():
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        _seed_roles_and_admin(db)
    finally:
        db.close()


def _seed_roles_and_admin(db: Session):
    from app.modules.users.models import Role, User

    role_names = [
        "Administrator",
        "Stock User",
        "Accounts User",
        "Sales User",
        "Purchase User",
        "Manufacturing User",
    ]
    roles = {}
    for name in role_names:
        role = db.query(Role).filter_by(name=name).first()
        if not role:
            role = Role(name=name)
            db.add(role)
            db.flush()
        roles[name] = role

    admin = db.query(User).filter_by(username="admin").first()
    if not admin:
        admin = User(
            username="admin",
            full_name="Administrator",
            email="admin@example.com",
            hashed_password=hash_password("admin123"),
            is_superuser=True,
        )
        admin.roles = list(roles.values())
        db.add(admin)

    db.commit()
