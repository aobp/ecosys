from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.models import ChatRequest, OrderRequest
from app.services import CommerceWorldService


def build_router(service: CommerceWorldService) -> APIRouter:
    router = APIRouter()
    templates = Jinja2Templates(directory="app/templates")

    @router.get("/", response_class=HTMLResponse)
    def home(request: Request) -> HTMLResponse:
        snapshot = service.repo.world_snapshot()
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "request": request,
                "snapshot": snapshot.model_dump(),
                "merchant_overview": service.repo.merchant_overview().model_dump(),
            },
        )

    @router.get("/merchant", response_class=HTMLResponse)
    def merchant_console(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(
            request=request,
            name="merchant.html",
            context={
                "request": request,
                "overview": service.repo.merchant_overview().model_dump(),
                "campaigns": [item.model_dump() for item in service.repo.latest_marketing_plans()],
            },
        )

    @router.get("/api/world")
    def world() -> dict:
        return service.repo.world_snapshot().model_dump()

    @router.post("/api/chat")
    def chat(payload: ChatRequest) -> dict:
        return service.chat(payload.role, payload.message).model_dump()

    @router.post("/api/orders")
    def create_order(payload: OrderRequest) -> dict:
        try:
            return service.place_order(
                customer_name=payload.customer_name,
                product_id=payload.product_id,
                quantity=payload.quantity,
                address=payload.address,
                payment_method=payload.payment_method,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/orders/{order_id}")
    def order_detail(order_id: int) -> dict:
        logistics = service.repo.list_logistics(order_id)
        if not logistics:
            raise HTTPException(status_code=404, detail="未找到订单物流信息。")
        return {"logistics": [item.model_dump() for item in logistics]}

    @router.post("/api/merchant/marketing")
    def marketing() -> dict:
        plan = service.generate_marketing_plan()
        return {"plan": plan.model_dump(), "campaigns": [item.model_dump() for item in service.repo.latest_marketing_plans()]}

    return router
