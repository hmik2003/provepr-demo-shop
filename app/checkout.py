"""PROV-3: checkout with stock reservation; PROV-5 adds optional coupon_code."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field

router = APIRouter(prefix="/api", tags=["checkout"])


class Address(BaseModel):
    line1: str = Field(min_length=1)
    city: str = Field(min_length=1)
    country: str = Field(min_length=1)


class CheckoutBody(BaseModel):
    customer_email: EmailStr
    shipping_address: Address
    coupon_code: str | None = None


def _order_payload(conn: sqlite3.Connection, order_id: int) -> dict:
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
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
        "shipping_address": {
            "line1": order["shipping_line1"],
            "city": order["shipping_city"],
            "country": order["shipping_country"],
        },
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


@router.post("/checkout", status_code=201)
def checkout(
    body: CheckoutBody,
    request: Request,
    x_cart_id: str | None = Header(default=None, alias="X-Cart-Id"),
) -> dict:
    if not x_cart_id:
        raise HTTPException(status_code=400, detail="X-Cart-Id required")

    conn: sqlite3.Connection = request.app.state.db
    try:
        conn.execute("BEGIN IMMEDIATE")
        cart = conn.execute("SELECT id FROM carts WHERE id = ?", (x_cart_id,)).fetchone()
        if not cart:
            raise HTTPException(status_code=404, detail="Cart not found")

        lines = conn.execute(
            """
            SELECT ci.product_id, ci.quantity, p.name, p.price_cents, p.stock
            FROM cart_items ci
            JOIN products p ON p.id = ci.product_id
            WHERE ci.cart_id = ?
            """,
            (x_cart_id,),
        ).fetchall()
        if not lines:
            raise HTTPException(status_code=400, detail="Cart is empty")

        for line in lines:
            if line["quantity"] > line["stock"]:
                raise HTTPException(
                    status_code=409,
                    detail=f"Insufficient stock for product {line['product_id']}",
                )

        subtotal = sum(l["price_cents"] * l["quantity"] for l in lines)
        discount = 0
        applied_code: str | None = None
        if body.coupon_code:
            coupon = conn.execute(
                "SELECT * FROM coupons WHERE upper(code) = upper(?)",
                (body.coupon_code.strip(),),
            ).fetchone()
            if not coupon or not coupon["active"]:
                raise HTTPException(status_code=400, detail="Invalid coupon")
            max_r = coupon["max_redemptions"]
            if max_r is not None and coupon["redemption_count"] >= max_r:
                raise HTTPException(status_code=409, detail="Coupon exhausted")
            discount = (subtotal * int(coupon["percent_off"])) // 100
            applied_code = coupon["code"]
            conn.execute(
                "UPDATE coupons SET redemption_count = redemption_count + 1 WHERE code = ?",
                (applied_code,),
            )

        total = max(subtotal - discount, 0)
        cur = conn.execute(
            """
            INSERT INTO orders (
                customer_email, status, subtotal_cents, discount_cents, total_cents,
                coupon_code, shipping_line1, shipping_city, shipping_country
            ) VALUES (?, 'pending', ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(body.customer_email),
                subtotal,
                discount,
                total,
                applied_code,
                body.shipping_address.line1,
                body.shipping_address.city,
                body.shipping_address.country,
            ),
        )
        order_id = cur.lastrowid
        for line in lines:
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, product_name, unit_price_cents, quantity)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, line["product_id"], line["name"], line["price_cents"], line["quantity"]),
            )
            conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (line["quantity"], line["product_id"]),
            )
        conn.execute("DELETE FROM cart_items WHERE cart_id = ?", (x_cart_id,))
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except Exception:
        conn.rollback()
        raise

    return _order_payload(conn, order_id)
