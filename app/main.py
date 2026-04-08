from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.agents import build_protocol_apps
from app.api import build_router
from app.config import get_settings
from app.repository import CommerceRepository
from app.services import CommerceWorldService


settings = get_settings()
project_root = Path(__file__).resolve().parent.parent
repository = CommerceRepository(project_root / settings.database_path)
service = CommerceWorldService(repository)
service.bootstrap()


@asynccontextmanager
async def lifespan(_: FastAPI):
    service.bootstrap()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Multi-role ecommerce world based on PydanticAI protocols.",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=project_root / "app" / "static"), name="static")
app.include_router(build_router(service))

protocol_apps = build_protocol_apps(settings, project_root)
if protocol_apps.get("a2a_customer") is not None:
    app.mount("/protocols/a2a/customer", protocol_apps["a2a_customer"])
if protocol_apps.get("a2a_merchant") is not None:
    app.mount("/protocols/a2a/merchant", protocol_apps["a2a_merchant"])
if protocol_apps.get("a2a_payment") is not None:
    app.mount("/protocols/a2a/payment", protocol_apps["a2a_payment"])
if protocol_apps.get("ag_ui_customer") is not None:
    app.mount("/protocols/ag-ui/customer", protocol_apps["ag_ui_customer"])
