"""PROV-4: order lookup and status transitions."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, EmailStr

router = APIRouter(prefix="/api/orders", tags=["orders"])

ALLOWED = {
    "pending": {"paid", "cancelled"},
    "paid": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}


class StatusBody(BaseModel):
    status: str


def _order_payload(conn: sqlite3.Connection, order_id: int) -> dict:
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    items = conn.execute(
        "SELECT product_id, product_name, unit_price_cents, quantity FROM order_items WHERE order_id = ?",
        (order_id,),
    ).fetchall()
    return {
        "id": order["id"],
        "customer_email": order["customer_email"],
        "status": order["status"],
        "subtotal_cents": order["subtotal_cents"],
        "discount_cents": order["discount_cents"],
        "total_cents": order["total_cents"],
        "coupon_code": order["coupon_code"],
        "items": [
            {
                "product_id": i["product_id"],
                "name": i["product_name"],
                "unit_price_cents": i["unit_price_cents"],
                "quantity": i["quantity"],
            }
            for i in items
        ],
    }


@router.get("")
def list_orders(request: Request, email: EmailStr = Query(...)) -> list[dict]:
    conn: sqlite3.Connection = request.app.state.db
    rows = conn.execute(
        "SELECT id FROM orders WHERE customer_email = ? ORDER BY id DESC",
        (str(email),),
    ).fetchall()
    return [_order_payload(conn, r["id"]) for r in rows]


@router.get("/{order_id}")
def get_order(order_id: int, request: Request) -> dict:
    return _order_payload(request.app.state.db, order_id)


@router.post("/{order_id}/status")
def update_status(order_id: int, body: StatusBody, request: Request) -> dict:
    conn: sqlite3.Connection = request.app.state.db
    try:
        conn.execute("BEGIN IMMEDIATE")
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        current = order["status"]
        target = body.status.strip().lower()
        if target not in ALLOWED.get(current, set()):
            raise HTTPException(
                status_code=409,
                detail=f"Illegal transition {current} -> {target}",
            )
        if target == "cancelled" and current in {"pending", "paid"}:
            items = conn.execute(
                "SELECT product_id, quantity FROM order_items WHERE order_id = ?",
                (order_id,),
            ).fetchall()
            for item in items:
                conn.execute(
                    "UPDATE products SET stock = stock + ? WHERE id = ?",
                    (item["quantity"], item["product_id"]),
                )
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (target, order_id))
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except Exception:
        conn.rollback()
        raise
    return _order_payload(conn, order_id)
