"""PROV-1 / PROV-10: product catalog routes (list, get, optional price sort)."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, HTTPException, Query, Request

router = APIRouter(prefix="/api/products", tags=["catalog"])

_VALID_SORT = {
    "price_asc": "price_cents ASC, id ASC",
    "price_desc": "price_cents DESC, id ASC",
}


def _product_row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "price_cents": row["price_cents"],
        "stock": row["stock"],
        "category": row["category"],
    }


@router.get("")
def list_products(
    request: Request,
    sort: str | None = Query(default=None),
) -> list[dict]:
    """PROV-10: optional sort=price_asc|price_desc; default order by id."""
    order_sql = "id ASC"
    if sort is not None:
        if sort not in _VALID_SORT:
            raise HTTPException(
                status_code=400,
                detail="Invalid sort. Use price_asc or price_desc.",
            )
        order_sql = _VALID_SORT[sort]

    conn: sqlite3.Connection = request.app.state.db
    rows = conn.execute(
        f"SELECT id, name, price_cents, stock, category FROM products ORDER BY {order_sql}"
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
