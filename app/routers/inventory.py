
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app.database import fetch_all, fetch_one, get_connection
from app.schemas import StockIn

from app.security import (
    get_current_user,
    require_roles,
    ADMIN,
    INVENTORY_MANAGER,
    STAFF
)


router = APIRouter(
    prefix="/api/inventory",
    tags=["Inventory"],
    dependencies=[Depends(get_current_user)]
)


# =====================================
# GET ALL INVENTORY
# Optional warehouse and low-stock filters
# =====================================

@router.get("/")
def inventory_list(
    warehouse_id: Optional[int] = None,
    low_stock: bool = False
):

    sql = """
        SELECT
            i.id,
            i.product_id,
            p.name AS product_name,
            p.sku,
            i.warehouse_id,
            w.warehouse_name,
            w.location AS warehouse_location,
            i.quantity,
            i.minimum_stock,
            i.maximum_stock,
            CASE
                WHEN i.quantity <= i.minimum_stock THEN 'Low Stock'
                ELSE 'Available'
            END AS stock_status
        FROM inventory i
        JOIN products p ON p.id = i.product_id
        JOIN warehouses w ON w.id = i.warehouse_id
        WHERE 1 = 1
    """

    params = []

    if warehouse_id is not None:
        sql += " AND i.warehouse_id = %s"
        params.append(warehouse_id)

    if low_stock:
        sql += " AND i.quantity <= i.minimum_stock"

    sql += " ORDER BY w.warehouse_name, p.name"

    if params:
        return fetch_all(sql, tuple(params))

    return fetch_all(sql)


# =====================================
# GET INVENTORY FOR ONE PRODUCT
# Optional warehouse filter
# =====================================

@router.get("/{product_id}")
def get_product_inventory(
    product_id: int,
    warehouse_id: Optional[int] = None
):

    if warehouse_id is not None:

        inventory = fetch_one(
            """
            SELECT
                i.id,
                i.product_id,
                p.name AS product_name,
                p.sku,
                i.warehouse_id,
                w.warehouse_name,
                i.quantity,
                i.minimum_stock,
                i.maximum_stock
            FROM inventory i
            JOIN products p ON p.id = i.product_id
            JOIN warehouses w ON w.id = i.warehouse_id
            WHERE i.product_id = %s
            AND i.warehouse_id = %s
            """,
            (product_id, warehouse_id)
        )

        if not inventory:
            raise HTTPException(
                status_code=404,
                detail="Inventory record not found for this warehouse"
            )

        return inventory

    inventory = fetch_all(
        """
        SELECT
            i.id,
            i.product_id,
            p.name AS product_name,
            p.sku,
            i.warehouse_id,
            w.warehouse_name,
            i.quantity,
            i.minimum_stock,
            i.maximum_stock
        FROM inventory i
        JOIN products p ON p.id = i.product_id
        JOIN warehouses w ON w.id = i.warehouse_id
        WHERE i.product_id = %s
        ORDER BY w.warehouse_name
        """,
        (product_id,)
    )

    if not inventory:
        raise HTTPException(
            status_code=404,
            detail="Inventory record not found"
        )

    return inventory


# =====================================
# STOCK IN / STOCK OUT
# Admin, Inventory Manager, Staff
# =====================================

@router.post("/movement", status_code=201)
def stock_movement(
    data: StockIn,
    user=Depends(
        require_roles(
            ADMIN,
            INVENTORY_MANAGER,
            STAFF
        )
    )
):

    if data.movement_type not in ("IN", "OUT"):
        raise HTTPException(
            status_code=400,
            detail="movement_type must be IN or OUT"
        )

    if data.quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be greater than zero"
        )

    product = fetch_one(
        "SELECT id FROM products WHERE id = %s",
        (data.product_id,)
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    warehouse = fetch_one(
        """
        SELECT id
        FROM warehouses
        WHERE id = %s AND status = 'active'
        """,
        (data.warehouse_id,)
    )

    if not warehouse:
        raise HTTPException(
            status_code=404,
            detail="Active warehouse not found"
        )

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    try:

        # Lock the stock record for this product and warehouse
        cur.execute(
            """
            SELECT id, quantity
            FROM inventory
            WHERE product_id = %s
            AND warehouse_id = %s
            FOR UPDATE
            """,
            (data.product_id, data.warehouse_id)
        )

        row = cur.fetchone()

        current_quantity = row["quantity"] if row else 0

        if data.movement_type == "IN":
            new_quantity = current_quantity + data.quantity
        else:
            new_quantity = current_quantity - data.quantity

        if new_quantity < 0:
            raise HTTPException(
                status_code=400,
                detail="Insufficient stock in the selected warehouse"
            )

        if row:

            cur.execute(
                """
                UPDATE inventory
                SET quantity = %s
                WHERE product_id = %s
                AND warehouse_id = %s
                """,
                (
                    new_quantity,
                    data.product_id,
                    data.warehouse_id
                )
            )

        else:

            if data.movement_type == "OUT":
                raise HTTPException(
                    status_code=400,
                    detail="No stock record exists in this warehouse"
                )

            cur.execute(
                """
                INSERT INTO inventory
                (product_id, warehouse_id, quantity)
                VALUES (%s, %s, %s)
                """,
                (
                    data.product_id,
                    data.warehouse_id,
                    new_quantity
                )
            )

        # Record movement with warehouse information
        cur.execute(
            """
            INSERT INTO stock_movements
            (
                product_id,
                warehouse_id,
                user_id,
                movement_type,
                quantity
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                data.product_id,
                data.warehouse_id,
                user["id"],
                data.movement_type,
                data.quantity
            )
        )

        conn.commit()

        return {
            "message": "Stock updated successfully",
            "product_id": data.product_id,
            "warehouse_id": data.warehouse_id,
            "movement_type": data.movement_type,
            "previous_quantity": current_quantity,
            "new_quantity": new_quantity
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()
