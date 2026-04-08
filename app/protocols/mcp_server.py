from __future__ import annotations

import sqlite3
from pathlib import Path

from fastmcp import FastMCP


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "commerce_world.db"
mcp = FastMCP("commerce-world")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@mcp.tool()
def world_snapshot() -> dict:
    with _connect() as conn:
        zones = [dict(row) for row in conn.execute("select * from zones order by kind, name").fetchall()]
        products = [dict(row) for row in conn.execute("select * from products order by id").fetchall()]
        orders = conn.execute("select count(*) as value from orders").fetchone()["value"]
    return {"zones": zones, "products": products, "orders": orders}


@mcp.tool()
def low_stock_products(threshold: int = 10) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            """
            select *
            from products
            where warehouse_stock + store_stock <= ?
            order by warehouse_stock + store_stock asc
            """,
            (threshold,),
        ).fetchall()
    return [dict(row) for row in rows]


@mcp.tool()
def logistics_queue(order_id: int | None = None) -> list[dict]:
    query = "select order_id, status, detail from logistics_events"
    params: tuple[object, ...] = ()
    if order_id is not None:
        query += " where order_id = ?"
        params = (order_id,)
    query += " order by id"
    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    mcp.run()
