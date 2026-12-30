# DukaanOS — Pakistani Dukaanon ke liye AI Platform

**Owner:** Azhar Mehmood
**Started:** 29 December 2026

## Vision
Ek hi platform jahan Pakistani dukaan-daar ko mile:
- WhatsApp AI agent (apne number par) — price, stock, order ke jawab
- Sales prediction + stock alerts (model live hai)
- Inventory aur udhaar (credit) management
- Roman Urdu / Urdu interface
- Monthly subscription par bechne wala product

## Jo pehle se bana hua hai (40%)
- Dukaan-Daar MCP server (n8n) — 10 tools: policies RAG, price/stock,
  order booking, sale/expense record, market comparison, email confirmation
- Sales Prediction API — permanent live:
  https://azharmehmood63.pythonanywhere.com
- LangGraph agent jo MCP se prediction leta hai (Assignment 07)
- Al-Noor Dry Fruits website (Vercel) — MCP Service + AI Agent pages
- WhatsApp agent ka tajurba (Rozgar Dost, Meta Cloud API)

## Architecture (target)
```
Dukaan-daar / Customer
   | WhatsApp / Web dashboard
DukaanOS Backend (FastAPI + PostgreSQL)
   |-- Shops (multi-tenant: har dukaan alag data)
   |-- Products / Inventory / Udhaar ledger
   |-- Orders / Sales / Expenses
   |-- AI Agent (LangGraph + MCP tools)
   |-- Sales Prediction API (live)
Frontend Dashboard (React/Next.js)
   |-- Login, products, stock alerts, reports (Urdu/Roman Urdu)
```

## Phases
### Phase 1 — Foundation (pehle 2 haftay)
- FastAPI backend + PostgreSQL (Supabase free)
- Shop signup/login (JWT)
- Products CRUD + stock quantity
- Sales/expense record API
- Dashboard: login, products list, add product, low-stock alert

### Phase 2 — AI Agent jorna
- LangGraph agent har shop ke data se jura hua
- MCP tools backend se (price/stock/order)
- Sales prediction dashboard par (live API se)
- Udhaar ledger: customer, amount, due date, reminder list

### Phase 3 — WhatsApp + bechna
- Har dukaan ka apna WhatsApp number (Meta Cloud API)
- Customer sawal -> agent jawab -> order book
- Subscription plans, demo dukaan, pehla client pitch
- Fiverr gig update: DukaanOS setup service

## Tech choices
- Backend: FastAPI (Python) — seekha hua hai
- Database: PostgreSQL via Supabase (free, card nahi)
- Frontend: React + Tailwind (website wala tajurba)
- AI: LangGraph + Groq/Gemini, MCP tools
- Hosting: PythonAnywhere (API) + Vercel (frontend), dono free

## Pehla step
Phase 1 ka backend skeleton: FastAPI app, shop/product models,
signup/login, products CRUD — local test, phir deploy.
