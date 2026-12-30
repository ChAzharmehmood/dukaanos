# DukaanOS Backend — Phase 1

FastAPI backend: shop signup/login (JWT-style token), products CRUD
(per shop), low-stock alerts, sales/expense recording, dashboard summary.
SQLite locally; set `DATABASE_URL` for PostgreSQL in production.

## Run locally
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Open http://127.0.0.1:8000/docs to test every endpoint.

## Test flow
1. `POST /auth/signup` — shop_name, email, password -> token copy karo
2. Docs page par **Authorize** mein token lagao (Bearer <token>)
   ya har request header mein `Authorization: Bearer <token>`
3. `POST /products` — Badam, price 2800, stock 50
4. `GET /products`, `GET /alerts/low-stock`, `GET /dashboard`
