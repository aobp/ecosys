from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


RoleName = Literal["customer", "merchant", "payment", "platform", "supplier", "store", "logistics"]


class Zone(BaseModel):
    id: str
    name: str
    kind: str
    description: str
    badge: str


class Product(BaseModel):
    id: int
    name: str
    category: str
    description: str
    price: float
    warehouse_stock: int
    store_stock: int
    supplier_name: str
    logistics_mode: str
    tags: list[str]


class WorldSnapshot(BaseModel):
    zones: list[Zone]
    products: list[Product]
    low_stock: list[Product]
    metrics: dict[str, int]


class OrderRequest(BaseModel):
    customer_name: str
    product_id: int
    quantity: int = Field(ge=1, default=1)
    address: str
    payment_method: str = "MockPay"


class OrderRecord(BaseModel):
    order_id: int
    customer_name: str
    product_name: str
    quantity: int
    total_price: float
    payment_status: str
    fulfillment_node: str
    logistics_status: str


class ChatRequest(BaseModel):
    role: RoleName = "customer"
    message: str


class ChatResponse(BaseModel):
    role: RoleName
    answer: str
    suggested_action: str
    data: dict


class MarketingPlan(BaseModel):
    title: str
    insight: str
    channels: list[str]
    estimated_cost: float
    expected_uplift: str


class MerchantOverview(BaseModel):
    total_products: int
    pending_orders: int
    low_stock_count: int
    store_ready_count: int
    supplier_alerts: int
    logistics_queue: int
    low_stock_products: list[Product]


class LogisticsEvent(BaseModel):
    order_id: int
    status: str
    detail: str


class PaymentReceipt(BaseModel):
    order_id: int
    provider: str
    status: str
    message: str
