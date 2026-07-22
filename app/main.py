"""provepr-demo-shop FastAPI entrypoint (base)."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import connect, init_db
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = connect()
    init_db(conn)
    seed_if_empty(conn)
    app.state.db = conn
    yield
    conn.close()


app = FastAPI(title="provepr-demo-shop", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "service": "provepr-demo-shop"}
