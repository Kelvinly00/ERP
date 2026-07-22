from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.seed import init_db
from app.modules.finance.api import router as finance_router
from app.modules.inventory.api import router as inventory_router
from app.modules.manufacturing.api import router as manufacturing_router
from app.modules.sales_crm.api import router as sales_crm_router
from app.modules.users.api import admin_router as users_admin_router
from app.modules.users.api import router as users_router

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="ERP Lite", description="Frappe-style metadata-driven ERP skeleton")


@app.on_event("startup")
def on_startup():
    init_db()


app.include_router(users_router)
app.include_router(users_admin_router)
app.include_router(inventory_router)
app.include_router(finance_router)
app.include_router(sales_crm_router)
app.include_router(manufacturing_router)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def root():
    return {
        "app": "ERP Lite",
        "docs": "/docs",
        "dashboard": "/dashboard",
        "entry": "/entry",
        "admin": "/admin",
    }


@app.get("/dashboard")
def dashboard():
    return FileResponse(STATIC_DIR / "dashboard.html")


@app.get("/entry")
def entry_page():
    return FileResponse(STATIC_DIR / "entry.html")


@app.get("/admin")
def admin_page():
    return FileResponse(STATIC_DIR / "admin.html")
