"""PROV-1: product catalog routes."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/api/products", tags=["catalog"])


def _product_row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "price_cents": row["price_cents"],
        "stock": row["stock"],
        "category": row["category"],
    }


@router.get("")
def list_products(request: Request, q: str | None = None) -> list[dict]:
    conn: sqlite3.Connection = request.app.state.db
    if q is None or not q.strip():
        rows = conn.execute(
            "SELECT id, name, price_cents, stock, category FROM products ORDER BY id"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, name, price_cents, stock, category FROM products "
            "WHERE lower(name) LIKE '%' || lower(?) || '%' ORDER BY id",
            (q.strip(),),
        ).fetchall()
    return [_product_row(r) for r in rows]


@router.get("/{product_id}")
def get_product(product_id: int, request: Request) -> dict:
    conn: sqlite3.Connection = request.app.state.db
    row = conn.execute(
        "SELECT id, name, price_cents, stock, category FROM products WHERE id = ?",
        (product_id,),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Product not found")
    return _product_row(row)
