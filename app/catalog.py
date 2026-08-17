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
    raw_in_stock = request.query_params.get("in_stock")
    in_stock: bool | None = None
    if raw_in_stock is not None and raw_in_stock != "":
        normalized = raw_in_stock.strip().lower()
        if normalized == "true":
            in_stock = True
        elif normalized == "false":
            in_stock = False
        else:
            raise HTTPException(
                status_code=400, detail="in_stock must be true or false"
            )

    raw_limit = request.query_params.get("limit")
    limit: int | None = None
    if raw_limit is not None and raw_limit != "":
        try:
            limit = int(raw_limit)
        except ValueError:
            raise HTTPException(status_code=400, detail="limit must be a positive integer")
        if limit < 1:
            raise HTTPException(status_code=400, detail="limit must be a positive integer")

    sql = "SELECT id, name, price_cents, stock, category FROM products"
    clauses: list[str] = []
    params: list[object] = []
    if in_stock is True:
        clauses.append("stock > 0")
    elif in_stock is False:
        clauses.append("stock = 0")
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY id"
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    rows = conn.execute(sql, tuple(params)).fetchall()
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
