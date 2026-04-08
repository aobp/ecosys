from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from app.models import LogisticsEvent, MarketingPlan, MerchantOverview, OrderRecord, Product, WorldSnapshot, Zone


class CommerceRepository:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def bootstrap(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                create table if not exists zones (
                    id text primary key,
                    name text not null,
                    kind text not null,
                    description text not null,
                    badge text not null
                );
                create table if not exists products (
                    id integer primary key,
                    name text not null,
                    category text not null,
                    description text not null,
                    price real not null,
                    warehouse_stock integer not null,
                    store_stock integer not null,
                    supplier_name text not null,
                    logistics_mode text not null,
                    tags_json text not null
                );
                create table if not exists orders (
                    id integer primary key autoincrement,
                    customer_name text not null,
                    product_id integer not null,
                    quantity integer not null,
                    total_price real not null,
                    address text not null,
                    payment_status text not null,
                    fulfillment_node text not null,
                    logistics_status text not null,
                    created_at text default current_timestamp
                );
                create table if not exists logistics_events (
                    id integer primary key autoincrement,
                    order_id integer not null,
                    status text not null,
                    detail text not null,
                    created_at text default current_timestamp
                );
                create table if not exists marketing_plans (
                    id integer primary key autoincrement,
                    title text not null,
                    insight text not null,
                    channels_json text not null,
                    estimated_cost real not null,
                    expected_uplift text not null,
                    created_at text default current_timestamp
                );
                """
            )
            if conn.execute("select count(*) from zones").fetchone()[0] == 0:
                conn.executemany(
                    "insert into zones(id, name, kind, description, badge) values (?, ?, ?, ?, ?)",
                    [
                        ("platform-hub", "平台中枢", "platform", "统一规则、营销活动与多角色调度中心", "平台"),
                        ("community-block", "社区小区", "customer", "消费者日常生活场景与家庭购买入口", "消费者"),
                        ("merchant-street", "商家街区", "merchant", "商家运营、补货、营销和发货协同中心", "商家"),
                        ("supermarket-plaza", "超市", "store", "承接家庭采购和高频补货需求", "超市"),
                        ("convenience-corner", "便利店", "store", "即时履约与门店快送入口", "便利店"),
                        ("supplier-yard", "供应园区", "supplier", "供应商备货和补货响应节点", "供应"),
                        ("warehouse-port", "物流港口", "logistics", "物流接单、揽收、运输与异常回传", "物流"),
                        ("payment-gate", "支付关口", "payment", "模拟支付确认、退款和风控通知", "支付"),
                    ],
                )
            if conn.execute("select count(*) from products").fetchone()[0] == 0:
                products = [
                    (
                        101,
                        "春季通勤风衣",
                        "外套",
                        "适合社区与门店通勤场景的轻量外套，支持仓发与门店试穿自提。",
                        329.0,
                        18,
                        6,
                        "Urban Loom Supply",
                        "仓配 + 门店补位",
                        json.dumps(["通勤", "春季", "轻外套"], ensure_ascii=False),
                    ),
                    (
                        102,
                        "家居香薰礼盒",
                        "家居",
                        "适合客厅和卧室场景的氛围组合，节假日营销转化高。",
                        159.0,
                        7,
                        12,
                        "North Candle Supply",
                        "门店快送",
                        json.dumps(["礼盒", "客厅", "节日"], ensure_ascii=False),
                    ),
                    (
                        103,
                        "便利早餐包",
                        "食品",
                        "面向社区早高峰和便利店即时需求，适合高频补货。",
                        49.0,
                        35,
                        28,
                        "Fresh Box Supply",
                        "即时配送",
                        json.dumps(["早餐", "轻食", "便利"], ensure_ascii=False),
                    ),
                    (
                        104,
                        "露营野餐垫",
                        "户外",
                        "面向公园、家庭和社区活动的户外单品，易受节假日驱动。",
                        89.0,
                        5,
                        4,
                        "Trail Nest Supply",
                        "仓配",
                        json.dumps(["公园", "露营", "社交"], ensure_ascii=False),
                    ),
                ]
                conn.executemany(
                    """
                    insert into products(
                        id, name, category, description, price, warehouse_stock, store_stock,
                        supplier_name, logistics_mode, tags_json
                    ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    products,
                )

    def list_zones(self) -> list[Zone]:
        with self.connect() as conn:
            rows = conn.execute("select * from zones order by kind, name").fetchall()
        return [Zone.model_validate(dict(row)) for row in rows]

    def list_products(self) -> list[Product]:
        with self.connect() as conn:
            rows = conn.execute("select * from products order by id").fetchall()
        return [self._row_to_product(row) for row in rows]

    def get_product(self, product_id: int) -> Product | None:
        with self.connect() as conn:
            row = conn.execute("select * from products where id = ?", (product_id,)).fetchone()
        return self._row_to_product(row) if row else None

    def create_order(self, *, customer_name: str, product_id: int, quantity: int, address: str) -> OrderRecord:
        product = self.get_product(product_id)
        if product is None:
            raise ValueError("未找到商品。")
        available = product.warehouse_stock + product.store_stock
        if quantity > available:
            raise ValueError("库存不足，无法完成下单。")

        warehouse_after = max(product.warehouse_stock - quantity, 0)
        remaining = quantity - min(quantity, product.warehouse_stock)
        store_after = max(product.store_stock - remaining, 0)
        fulfillment_node = "warehouse" if quantity <= product.warehouse_stock else "store"
        logistics_status = "已接单"

        with self.connect() as conn:
            conn.execute(
                """
                update products
                set warehouse_stock = ?, store_stock = ?
                where id = ?
                """,
                (warehouse_after, store_after, product_id),
            )
            cursor = conn.execute(
                """
                insert into orders(
                    customer_name, product_id, quantity, total_price, address,
                    payment_status, fulfillment_node, logistics_status
                ) values (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    customer_name,
                    product_id,
                    quantity,
                    product.price * quantity,
                    address,
                    "paid",
                    fulfillment_node,
                    logistics_status,
                ),
            )
            order_id = int(cursor.lastrowid)
            conn.executemany(
                "insert into logistics_events(order_id, status, detail) values (?, ?, ?)",
                [
                    (order_id, "已接单", "物流方已接到配送任务。"),
                    (order_id, "待揽收", f"{'仓库' if fulfillment_node == 'warehouse' else '门店'} 正在准备出货。"),
                ],
            )
        return OrderRecord(
            order_id=order_id,
            customer_name=customer_name,
            product_name=product.name,
            quantity=quantity,
            total_price=product.price * quantity,
            payment_status="paid",
            fulfillment_node="仓库发货" if fulfillment_node == "warehouse" else "门店发货",
            logistics_status=logistics_status,
        )

    def list_logistics(self, order_id: int) -> list[LogisticsEvent]:
        with self.connect() as conn:
            rows = conn.execute(
                "select order_id, status, detail from logistics_events where order_id = ? order by id",
                (order_id,),
            ).fetchall()
        return [LogisticsEvent.model_validate(dict(row)) for row in rows]

    def world_snapshot(self) -> WorldSnapshot:
        products = self.list_products()
        low_stock = [item for item in products if item.warehouse_stock + item.store_stock <= 10]
        with self.connect() as conn:
            metrics = {
                "zones": conn.execute("select count(*) from zones").fetchone()[0],
                "products": conn.execute("select count(*) from products").fetchone()[0],
                "orders": conn.execute("select count(*) from orders").fetchone()[0],
                "campaigns": conn.execute("select count(*) from marketing_plans").fetchone()[0],
            }
        return WorldSnapshot(zones=self.list_zones(), products=products, low_stock=low_stock, metrics=metrics)

    def merchant_overview(self) -> MerchantOverview:
        products = self.list_products()
        low_stock = [item for item in products if item.warehouse_stock + item.store_stock <= 10]
        with self.connect() as conn:
            pending_orders = conn.execute("select count(*) from orders").fetchone()[0]
        return MerchantOverview(
            total_products=len(products),
            pending_orders=pending_orders,
            low_stock_count=len(low_stock),
            store_ready_count=sum(1 for item in products if item.store_stock > 0),
            supplier_alerts=len(low_stock),
            logistics_queue=pending_orders,
            low_stock_products=low_stock,
        )

    def save_marketing_plan(self, plan: MarketingPlan) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                insert into marketing_plans(title, insight, channels_json, estimated_cost, expected_uplift)
                values (?, ?, ?, ?, ?)
                """,
                (plan.title, plan.insight, json.dumps(plan.channels, ensure_ascii=False), plan.estimated_cost, plan.expected_uplift),
            )

    def latest_marketing_plans(self) -> list[MarketingPlan]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                select title, insight, channels_json, estimated_cost, expected_uplift
                from marketing_plans
                order by id desc
                limit 5
                """
            ).fetchall()
        return [
            MarketingPlan(
                title=row["title"],
                insight=row["insight"],
                channels=json.loads(row["channels_json"]),
                estimated_cost=row["estimated_cost"],
                expected_uplift=row["expected_uplift"],
            )
            for row in rows
        ]

    @staticmethod
    def _row_to_product(row: sqlite3.Row) -> Product:
        return Product(
            id=row["id"],
            name=row["name"],
            category=row["category"],
            description=row["description"],
            price=row["price"],
            warehouse_stock=row["warehouse_stock"],
            store_stock=row["store_stock"],
            supplier_name=row["supplier_name"],
            logistics_mode=row["logistics_mode"],
            tags=json.loads(row["tags_json"]),
        )
