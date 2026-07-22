from __future__ import annotations
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.cart import router as cart_router
from app.catalog import router as catalog_router
from app.checkout import router as checkout_router
from app.coupons import router as coupons_router
from app.db import connect, init_db
from app.seed import seed_if_empty

@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = connect(); init_db(conn); seed_if_empty(conn); app.state.db = conn
    yield
    conn.close()

app = FastAPI(title='provepr-demo-shop', version='0.1.0', lifespan=lifespan)
app.include_router(catalog_router)
app.include_router(cart_router)
app.include_router(checkout_router)
app.include_router(coupons_router)

@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'provepr-demo-shop'}
