from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.permissions import require_permission
from app.core.security import create_access_token, get_current_user, hash_password, verify_password

from .models import Role, User

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(401, "Incorrect username or password")
    token = create_access_token({"sub": user.username}, timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me")
def me(user=Depends(get_current_user)):
    return {
        "username": user.username,
        "full_name": user.full_name,
        "roles": [r.name for r in user.roles],
        "is_superuser": user.is_superuser,
    }


admin_router = APIRouter(prefix="/api/users", tags=["Users"])


@admin_router.get("/")
def list_users(db: Session = Depends(get_db), user=Depends(get_current_user)):
    if not user.is_superuser:
        raise HTTPException(403, "Administrator only")
    return [
        {"id": u.id, "username": u.username, "full_name": u.full_name, "roles": [r.name for r in u.roles]}
        for u in db.query(User).all()
    ]


@admin_router.post("/")
def create_user(payload: dict, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if not user.is_superuser:
        raise HTTPException(403, "Administrator only")
    role_names = payload.get("roles", [])
    roles = db.query(Role).filter(Role.name.in_(role_names)).all()
    new_user = User(
        username=payload["username"],
        full_name=payload.get("full_name"),
        email=payload.get("email"),
        hashed_password=hash_password(payload["password"]),
        is_superuser=payload.get("is_superuser", False),
        roles=roles,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"id": new_user.id, "username": new_user.username, "roles": [r.name for r in new_user.roles]}


@admin_router.get("/roles")
def list_roles(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return [r.name for r in db.query(Role).all()]
