
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from decimal import Decimal


# =========================
# AUTHENTICATION
# =========================

class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


# =========================
# USER MANAGEMENT (ADMIN)
# =========================

class UserCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    role_id: int = Field(ge=1, le=3)


class UserRoleUpdateIn(BaseModel):
    role_id: int = Field(ge=1, le=3)


# =========================
# PRODUCTS
# =========================

class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    sku: str = Field(min_length=1, max_length=100)
    category_id: int
    description: Optional[str] = None
    supplier_id: Optional[int] = None
    purchase_price: Optional[Decimal] = Field(default=None, ge=0)
    selling_price: Optional[Decimal] = Field(default=None, ge=0)
    unit: str = "piece"
    is_active: int = 1


# =========================
# SUPPLIERS
# =========================

class SupplierIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    contact_person: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None


# =========================
# CUSTOMERS
# =========================

class CustomerIn(BaseModel):
    customer_name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None


# =========================
# WAREHOUSES
# =========================

class WarehouseIn(BaseModel):
    warehouse_name: str
    location: str
    capacity: Optional[int] = None
    status: str = "active"


# =========================
# INVENTORY / STOCK
# =========================

class StockIn(BaseModel):
    product_id: int
    warehouse_id: int
    quantity: int = Field(gt=0)
    movement_type: str = "IN"


# =========================
# PURCHASE ORDERS
# =========================

class PurchaseItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    unit_cost: Decimal = Field(ge=0)


class PurchaseOrderIn(BaseModel):
    supplier_id: int
    items: List[PurchaseItemIn]


# =========================
# SALES ORDERS
# =========================

class SalesItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(ge=0)


class SalesOrderIn(BaseModel):
    customer_id: int
    items: List[SalesItemIn]


# =========================
# SHIPMENTS
# =========================

class ShipmentIn(BaseModel):
    sales_order_id: int
    carrier: Optional[str] = None
    tracking_number: Optional[str] = None
    expected_delivery: Optional[str] = None
