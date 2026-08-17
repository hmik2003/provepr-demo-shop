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
def list_products(request: Request) -> list[dict]:
    conn: sqlite3.Connection = request.app.state.db
    raw_sort = request.query_params.get("sort")
    order_by = "id"
    if raw_sort is not None and raw_sort != "":
        normalized = raw_sort.strip().lower()
        if normalized == "name":
            order_by = "name"
        else:
            raise HTTPException(status_code=400, detail="sort must be name")

    raw_limit = request.query_params.get("limit")
    limit: int | None = None
    if raw_limit is not None and raw_limit != "":
        try:
            limit = int(raw_limit)
        except ValueError:
            raise HTTPException(status_code=400, detail="limit must be a positive integer")
        if limit < 1:
            raise HTTPException(status_code=400, detail="limit must be a positive integer")

    sql = f"SELECT id, name, price_cents, stock, category FROM products ORDER BY {order_by}"
    params: tuple[object, ...] = ()
    if limit is not None:
        sql += " LIMIT ?"
        params = (limit,)
    rows = conn.execute(sql, params).fetchall()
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
