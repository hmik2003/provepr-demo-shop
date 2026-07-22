"""Seed catalog and coupons."""

from __future__ import annotations

import sqlite3

PRODUCTS = [
    ("Aurora Headphones", 12999, 25, "audio"),
    ("Nimbus Keyboard", 8999, 40, "peripherals"),
    ("Pixel Mouse", 3999, 60, "peripherals"),
    ("Summit Backpack", 7499, 20, "lifestyle"),
    ("Cascade Bottle", 2499, 80, "lifestyle"),
    ("Orbit Charger", 4599, 35, "power"),
    ("Lumen Lamp", 5999, 15, "lifestyle"),
    ("Forge SSD 1TB", 10999, 18, "storage"),
    ("Harbor Stand", 3499, 22, "peripherals"),
    ("Zephyr Fan", 2999, 30, "lifestyle"),
]

COUPONS = [
    ("SAVE10", 10, 100),
    ("SAVE25", 25, 20),
]


def seed_if_empty(conn: sqlite3.Connection) -> None:
    count = conn.execute("SELECT COUNT(*) AS c FROM products").fetchone()["c"]
    if count == 0:
        conn.executemany(
            "INSERT INTO products (name, price_cents, stock, category) VALUES (?, ?, ?, ?)",
            PRODUCTS,
        )
    coupon_count = conn.execute("SELECT COUNT(*) AS c FROM coupons").fetchone()["c"]
    if coupon_count == 0:
        conn.executemany(
            "INSERT INTO coupons (code, percent_off, max_redemptions) VALUES (?, ?, ?)",
            COUPONS,
        )
    conn.commit()
