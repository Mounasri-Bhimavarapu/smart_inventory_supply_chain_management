
from fastapi import APIRouter, Depends

from app.database import fetch_one, fetch_all

from app.security import (
    get_current_user,
    require_roles,
    ADMIN,
    INVENTORY_MANAGER,
    STAFF
)


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
    dependencies=[Depends(get_current_user)]
)


# =====================================
# DASHBOARD SUMMARY
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/summary")
def summary(
    user=Depends(
        require_roles(
            ADMIN,
            INVENTORY_MANAGER,
            STAFF
        )
    )
):

    queries = {
        "total_products":
            "SELECT COUNT(*) n FROM products",

        "total_suppliers":
            "SELECT COUNT(*) n FROM suppliers",

        "total_customers":
            "SELECT COUNT(*) n FROM customers",

        "total_warehouses":
            "SELECT COUNT(*) n FROM warehouses",

        "total_stock_units":
            "SELECT COALESCE(SUM(quantity), 0) n FROM inventory",

        "low_stock_products":
            """
            SELECT COUNT(*) n
            FROM inventory
            WHERE quantity <= minimum_stock
            """,

        "purchase_orders":
            "SELECT COUNT(*) n FROM purchase_orders",

        "sales_orders":
            "SELECT COUNT(*) n FROM sales_orders"
    }

    return {
        key: fetch_one(sql)["n"]
        for key, sql in queries.items()
    }


# =====================================
# LOW STOCK PRODUCTS
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/low-stock")
def low_stock(
    user=Depends(
        require_roles(
            ADMIN,
            INVENTORY_MANAGER,
            STAFF
        )
    )
):

    return fetch_all(
        """
        SELECT
            p.id AS product_id,
            p.name AS product_name,
            p.sku,
            i.minimum_stock,
            i.quantity AS current_stock
        FROM products p
        JOIN inventory i ON i.product_id = p.id
        WHERE i.quantity <= i.minimum_stock
        ORDER BY i.quantity ASC
        """
    )
