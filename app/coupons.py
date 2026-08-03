"""PROV-5: coupon lookup (intentionally light — ticket PRD is nearly empty)."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/api/coupons", tags=["coupons"])


def _coupon_payload(row: sqlite3.Row) -> dict:
    return {
        "code": row["code"],
        "percent_off": row["percent_off"],
        "max_redemptions": row["max_redemptions"],
        "redemption_count": row["redemption_count"],
        "active": bool(row["active"]),
    }


@router.get("/{code}")
def get_coupon(code: str, request: Request) -> dict:
    conn: sqlite3.Connection = request.app.state.db
    row = conn.execute(
        "SELECT * FROM coupons WHERE upper(code) = upper(?)",
        (code.strip(),),
    ).fetchone()
    if not row or not row["active"]:
        raise HTTPException(status_code=404, detail="Coupon not found")
    return _coupon_payload(row)
