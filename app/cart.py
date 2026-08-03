"""PROV-2: shopping cart routes."""

from __future__ import annotations

import sqlite3
import uuid

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/cart", tags=["cart"])

INSUFFICIENT_STOCK = "Insufficient stock for requested quantity"


class AddItem(BaseModel):
    product_id: int
    quantity: int = Field(ge=1)


class SetQty(BaseModel):
    quantity: int = Field(ge=0)


def _assert_sufficient_stock(requested: int, available: int) -> None:
    """Reject cart mutations that would exceed available inventory."""
    if requested > available:
        raise HTTPException(status_code=409, detail=INSUFFICIENT_STOCK)


def _ensure_cart(conn: sqlite3.Connection, cart_id: str | None) -> str:
    if cart_id:
        row = conn.execute("SELECT id FROM carts WHERE id = ?", (cart_id,)).fetchone()
        if row:
            return cart_id
    new_id = str(uuid.uuid4())
    conn.execute("INSERT INTO carts (id) VALUES (?)", (new_id,))
    conn.commit()
    return new_id


def _cart_payload(conn: sqlite3.Connection, cart_id: str) -> dict:
    rows = conn.execute(
        """
        SELECT ci.product_id, ci.quantity, p.name, p.price_cents, p.stock
        FROM cart_items ci
        JOIN products p ON p.id = ci.product_id
        WHERE ci.cart_id = ?
        ORDER BY ci.product_id
        """,
        (cart_id,),
    ).fetchall()
    items = []
    total = 0
    for r in rows:
        line = r["price_cents"] * r["quantity"]
        total += line
        items.append(
            {
                "product_id": r["product_id"],
                "name": r["name"],
                "unit_price_cents": r["price_cents"],
                "quantity": r["quantity"],
                "line_total_cents": line,
                "stock": r["stock"],
            }
        )
    return {"cart_id": cart_id, "items": items, "total_cents": total}


@router.get("")
def get_cart(
    request: Request,
    x_cart_id: str | None = Header(default=None, alias="X-Cart-Id"),
) -> dict:
    conn: sqlite3.Connection = request.app.state.db
    cart_id = _ensure_cart(conn, x_cart_id)
    return _cart_payload(conn, cart_id)


@router.post("/items")
def add_item(
    body: AddItem,
    request: Request,
    x_cart_id: str | None = Header(default=None, alias="X-Cart-Id"),
) -> dict:
    conn: sqlite3.Connection = request.app.state.db
    product = conn.execute(
        "SELECT id, stock FROM products WHERE id = ?", (body.product_id,)
    ).fetchone()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    cart_id = _ensure_cart(conn, x_cart_id)
    existing = conn.execute(
        "SELECT quantity FROM cart_items WHERE cart_id = ? AND product_id = ?",
        (cart_id, body.product_id),
    ).fetchone()
    new_qty = body.quantity + (existing["quantity"] if existing else 0)
    # stock == 0 or qty > available -> 409, never silently add
    _assert_sufficient_stock(new_qty, product["stock"])

    if existing:
        conn.execute(
            "UPDATE cart_items SET quantity = ? WHERE cart_id = ? AND product_id = ?",
            (new_qty, cart_id, body.product_id),
        )
    else:
        conn.execute(
            "INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (?, ?, ?)",
            (cart_id, body.product_id, body.quantity),
        )
    conn.commit()
    return _cart_payload(conn, cart_id)


@router.patch("/items/{product_id}")
def set_quantity(
    product_id: int,
    body: SetQty,
    request: Request,
    x_cart_id: str | None = Header(default=None, alias="X-Cart-Id"),
) -> dict:
    conn: sqlite3.Connection = request.app.state.db
    if not x_cart_id:
        raise HTTPException(status_code=400, detail="X-Cart-Id required")
    cart = conn.execute("SELECT id FROM carts WHERE id = ?", (x_cart_id,)).fetchone()
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")

    product = conn.execute(
        "SELECT id, stock FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if body.quantity == 0:
        conn.execute(
            "DELETE FROM cart_items WHERE cart_id = ? AND product_id = ?",
            (x_cart_id, product_id),
        )
    else:
        _assert_sufficient_stock(body.quantity, product["stock"])
        existing = conn.execute(
            "SELECT quantity FROM cart_items WHERE cart_id = ? AND product_id = ?",
            (x_cart_id, product_id),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Cart line not found")
        conn.execute(
            "UPDATE cart_items SET quantity = ? WHERE cart_id = ? AND product_id = ?",
            (body.quantity, x_cart_id, product_id),
        )
    conn.commit()
    return _cart_payload(conn, x_cart_id)


@router.delete("/items/{product_id}")
def remove_item(
    product_id: int,
    request: Request,
    x_cart_id: str | None = Header(default=None, alias="X-Cart-Id"),
) -> dict:
    return set_quantity(product_id, SetQty(quantity=0), request, x_cart_id)
