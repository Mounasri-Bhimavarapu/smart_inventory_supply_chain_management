from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import (
    auth,
    products,
    suppliers,
    customers,
    warehouses,
    inventory,
    dashboard,
    users,
    orders,
    shipments,
)


# =====================================
# CREATE FASTAPI APPLICATION
# =====================================

app = FastAPI(
    title="SmartStock - Inventory & Supply Chain Management",
    description="A role-based inventory and supply chain management system.",
    version="1.0.0"
)


# =====================================
# CORS CONFIGURATION
# =====================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================
# REGISTER API ROUTERS
# =====================================

routers = [
    auth.router,
    products.router,
    suppliers.router,
    customers.router,
    warehouses.router,
    inventory.router,
    dashboard.router,
    users.router,
    orders.router,
    shipments.router,
]

for router in routers:
    app.include_router(router)


# =====================================
# PUBLIC HOME PAGE
# =====================================

@app.get("/")
def home():
    return {
        "message": "Welcome to SmartStock API",
        "status": "running",
        "docs": "/docs"
    }


# =====================================
# HEALTH CHECK
# =====================================

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "SmartStock backend is healthy"
    }