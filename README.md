# provepr-demo-shop

Demo e-commerce API used to validate **ProvePR** accuracy (Jira project `PROV`).

## Stack
- Python 3.12+, FastAPI, SQLite

## Run locally
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8090
```

## Tickets
- PROV-1 Catalog
- PROV-2 Cart
- PROV-3 Checkout + stock reservation
- PROV-4 Orders + status transitions
- PROV-5 Coupons
- PROV-18 Optional `limit` on `GET /api/products` (positive integer; omit = full list)

<!-- KodiQA Cloud Run Action smoke 2026-08-17T11:58:20.1648938+05:00 -->

