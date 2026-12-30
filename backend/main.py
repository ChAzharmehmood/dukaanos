"""
DukaanOS Backend — Phase 1
==========================
FastAPI + SQLite (local) / PostgreSQL (production via DATABASE_URL).

Features:
- Shop signup / login (JWT)
- Products CRUD (per shop, multi-tenant)
- Low-stock alerts
- Sales & expense recording
- Dashboard summary

Run: uvicorn main:app --reload
Docs: http://127.0.0.1:8000/docs
"""

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./dukaanos.db")
SECRET = os.getenv("DUKAANOS_SECRET", "dev-secret-change-in-production")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


# ---------------- Models ----------------
class Shop(Base):
    __tablename__ = "shops"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    owner_name = Column(String, default="")
    phone = Column(String, default="")
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    products = relationship("Product", back_populates="shop")


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    shop_id = Column(Integer, ForeignKey("shops.id"), nullable=False)
    name = Column(String, nullable=False)
    unit = Column(String, default="kg")
    price = Column(Float, nullable=False)
    stock = Column(Float, default=0)
    low_stock_limit = Column(Float, default=5)
    shop = relationship("Shop", back_populates="products")


class Sale(Base):
    __tablename__ = "sales"
    id = Column(Integer, primary_key=True)
    shop_id = Column(Integer, ForeignKey("shops.id"), nullable=False)
    product_name = Column(String, default="")
    amount = Column(Float, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Expense(Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True)
    shop_id = Column(Integer, ForeignKey("shops.id"), nullable=False)
    title = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


Base.metadata.create_all(engine)


# ---------------- Auth helpers ----------------
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    salt, expected = stored.split("$", 1)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return hmac.compare_digest(digest.hex(), expected)


def make_token(shop_id: int) -> str:
    expiry = int((datetime.now(timezone.utc) + timedelta(days=30)).timestamp())
    payload = f"{shop_id}.{expiry}"
    sig = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def current_shop(authorization: str = Header(default="")):
    token = authorization.replace("Bearer ", "").strip()
    try:
        shop_id, expiry, sig = token.split(".")
        payload = f"{shop_id}.{expiry}"
        expected = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise ValueError
        if int(expiry) < int(datetime.now(timezone.utc).timestamp()):
            raise ValueError
    except Exception:
        raise HTTPException(401, "Invalid or expired token. Please login again.")
    db = SessionLocal()
    shop = db.get(Shop, int(shop_id))
    db.close()
    if not shop:
        raise HTTPException(401, "Shop not found.")
    return shop


# ---------------- Schemas ----------------
class SignupIn(BaseModel):
    shop_name: str
    owner_name: str = ""
    phone: str = ""
    email: str
    password: str = Field(min_length=6)


class LoginIn(BaseModel):
    email: str
    password: str


class ProductIn(BaseModel):
    name: str
    unit: str = "kg"
    price: float = Field(gt=0)
    stock: float = 0
    low_stock_limit: float = 5


class SaleIn(BaseModel):
    product_name: str = ""
    amount: float = Field(gt=0)


class ExpenseIn(BaseModel):
    title: str
    amount: float = Field(gt=0)


app = FastAPI(title="DukaanOS API", version="0.1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


def product_out(p: Product) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "unit": p.unit,
        "price": p.price,
        "stock": p.stock,
        "low_stock_limit": p.low_stock_limit,
        "low_stock": p.stock <= p.low_stock_limit,
    }


@app.get("/")
def home():
    return {"service": "DukaanOS API", "version": "0.1.0", "status": "ok"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/signup")
def signup(data: SignupIn):
    db = SessionLocal()
    if db.query(Shop).filter(Shop.email == data.email.lower()).first():
        db.close()
        raise HTTPException(400, "Is email se dukaan pehle se registered hai.")
    shop = Shop(
        name=data.shop_name,
        owner_name=data.owner_name,
        phone=data.phone,
        email=data.email.lower(),
        password_hash=hash_password(data.password),
    )
    db.add(shop)
    db.commit()
    db.refresh(shop)
    token = make_token(shop.id)
    db.close()
    return {"token": token, "shop": {"id": shop.id, "name": shop.name, "email": shop.email}}


@app.post("/auth/login")
def login(data: LoginIn):
    db = SessionLocal()
    shop = db.query(Shop).filter(Shop.email == data.email.lower()).first()
    db.close()
    if not shop or not check_password(data.password, shop.password_hash):
        raise HTTPException(401, "Email ya password ghalat hai.")
    return {
        "token": make_token(shop.id),
        "shop": {"id": shop.id, "name": shop.name, "email": shop.email},
    }


@app.get("/products")
def list_products(shop: Shop = Depends(current_shop)):
    db = SessionLocal()
    items = db.query(Product).filter(Product.shop_id == shop.id).all()
    db.close()
    return [product_out(p) for p in items]


@app.post("/products")
def add_product(data: ProductIn, shop: Shop = Depends(current_shop)):
    db = SessionLocal()
    product = Product(shop_id=shop.id, **data.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    out = product_out(product)
    db.close()
    return out


@app.put("/products/{product_id}")
def update_product(product_id: int, data: ProductIn, shop: Shop = Depends(current_shop)):
    db = SessionLocal()
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.shop_id == shop.id)
        .first()
    )
    if not product:
        db.close()
        raise HTTPException(404, "Product nahi mila.")
    for key, value in data.model_dump().items():
        setattr(product, key, value)
    db.commit()
    db.refresh(product)
    out = product_out(product)
    db.close()
    return out


@app.delete("/products/{product_id}")
def delete_product(product_id: int, shop: Shop = Depends(current_shop)):
    db = SessionLocal()
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.shop_id == shop.id)
        .first()
    )
    if not product:
        db.close()
        raise HTTPException(404, "Product nahi mila.")
    db.delete(product)
    db.commit()
    db.close()
    return {"deleted": product_id}


@app.get("/alerts/low-stock")
def low_stock_alerts(shop: Shop = Depends(current_shop)):
    db = SessionLocal()
    items = (
        db.query(Product)
        .filter(Product.shop_id == shop.id, Product.stock <= Product.low_stock_limit)
        .all()
    )
    db.close()
    return [product_out(p) for p in items]


@app.post("/sales")
def record_sale(data: SaleIn, shop: Shop = Depends(current_shop)):
    db = SessionLocal()
    sale = Sale(shop_id=shop.id, **data.model_dump())
    db.add(sale)
    db.commit()
    db.close()
    return {"recorded": True, "amount": data.amount}


@app.post("/expenses")
def record_expense(data: ExpenseIn, shop: Shop = Depends(current_shop)):
    db = SessionLocal()
    expense = Expense(shop_id=shop.id, **data.model_dump())
    db.add(expense)
    db.commit()
    db.close()
    return {"recorded": True, "amount": data.amount}


@app.get("/dashboard")
def dashboard(shop: Shop = Depends(current_shop)):
    db = SessionLocal()
    products = db.query(Product).filter(Product.shop_id == shop.id).all()
    sales = db.query(Sale).filter(Sale.shop_id == shop.id).all()
    expenses = db.query(Expense).filter(Expense.shop_id == shop.id).all()
    db.close()
    return {
        "shop": shop.name,
        "total_products": len(products),
        "low_stock_count": sum(1 for p in products if p.stock <= p.low_stock_limit),
        "total_sales": sum(s.amount for s in sales),
        "total_expenses": sum(e.amount for e in expenses),
        "net": sum(s.amount for s in sales) - sum(e.amount for e in expenses),
    }
