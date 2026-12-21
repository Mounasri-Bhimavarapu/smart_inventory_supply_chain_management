from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from app.database import get_connection, fetch_all
from app.schemas import PurchaseOrderIn, SalesOrderIn
from app.security import (
    get_current_user,
    require_roles,
    ADMIN,
    INVENTORY_MANAGER,
    STAFF
)


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"],
    dependencies=[Depends(get_current_user)]
)


# =====================================
# GENERATE ORDER NUMBER
# =====================================

def generate_order_number(prefix):
    date_part = datetime.now().strftime("%Y%m%d")
    random_part = uuid4().hex[:8].upper()

    return f"{prefix}-{date_part}-{random_part}"


# =====================================
# GET PURCHASE ORDERS
# ALL AUTHENTICATED USERS
# =====================================

@router.get("/purchase")
def purchase_orders():

    return fetch_all("""
        SELECT
            po.*,
            s.name AS supplier_name
        FROM purchase_orders po
        JOIN suppliers s ON s.id = po.supplier_id
        ORDER BY po.id DESC
    """)


# =====================================
# CREATE PURCHASE ORDER
# ADMIN AND INVENTORY MANAGER
# =====================================

@router.post("/purchase", status_code=201)
def create_purchase(
    data: PurchaseOrderIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    if not data.items:
        raise HTTPException(
            status_code=400,
            detail="Add at least one item"
        )

    for item in data.items:
        if item.quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Product quantity must be greater than zero"
            )

        if item.unit_cost < 0:
            raise HTTPException(
                status_code=400,
                detail="Unit cost cannot be negative"
            )

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    try:

        # Check supplier
        cur.execute(
            "SELECT id FROM suppliers WHERE id = %s",
            (data.supplier_id,)
        )

        if not cur.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Supplier not found"
            )

        order_number = generate_order_number("PO")

        # Create purchase order
        cur.execute("""
            INSERT INTO purchase_orders
            (order_number, supplier_id, created_by, order_date)
            VALUES (%s, %s, %s, CURDATE())
        """, (
            order_number,
            data.supplier_id,
            user["id"]
        ))

        order_id = cur.lastrowid
        total = 0

        # Insert purchase order items
        for item in data.items:

            cur.execute(
                "SELECT id FROM products WHERE id = %s",
                (item.product_id,)
            )

            if not cur.fetchone():
                raise HTTPException(
                    status_code=404,
                    detail=f"Product {item.product_id} not found"
                )

            subtotal = item.quantity * item.unit_cost
            total += subtotal

            cur.execute("""
                INSERT INTO purchase_order_items
                (
                    purchase_order_id,
                    product_id,
                    quantity,
                    received_quantity,
                    unit_price,
                    subtotal
                )
                VALUES (%s, %s, %s, 0, %s, %s)
            """, (
                order_id,
                item.product_id,
                item.quantity,
                item.unit_cost,
                subtotal
            ))

        conn.commit()

        return {
            "message": "Purchase order created successfully",
            "purchase_order_id": order_id,
            "order_number": order_number,
            "total_amount": str(total)
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


# =====================================
# RECEIVE PURCHASE ORDER
# ADMIN AND INVENTORY MANAGER
# =====================================

@router.post("/purchase/{order_id}/receive")
def receive_purchase(
    order_id: int,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    try:

        # Lock purchase order
        cur.execute("""
            SELECT id
            FROM purchase_orders
            WHERE id = %s
            FOR UPDATE
        """, (order_id,))

        order = cur.fetchone()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Purchase order not found"
            )

        # Get purchase order items
        cur.execute("""
            SELECT *
            FROM purchase_order_items
            WHERE purchase_order_id = %s
            FOR UPDATE
        """, (order_id,))

        items = cur.fetchall()

        if not items:
            raise HTTPException(
                status_code=400,
                detail="Purchase order has no items"
            )

        received_count = 0

        for item in items:

            remaining = (
                item["quantity"] -
                (item["received_quantity"] or 0)
            )

            if remaining <= 0:
                continue

            # Lock inventory row
            cur.execute("""
                SELECT id, quantity
                FROM inventory
                WHERE product_id = %s
                FOR UPDATE
            """, (item["product_id"],))

            stock = cur.fetchone()

            if stock:

                cur.execute("""
                    UPDATE inventory
                    SET quantity = quantity + %s
                    WHERE product_id = %s
                """, (
                    remaining,
                    item["product_id"]
                ))

            else:

                cur.execute("""
                    INSERT INTO inventory
                    (product_id, quantity)
                    VALUES (%s, %s)
                """, (
                    item["product_id"],
                    remaining
                ))

            # Record stock movement
            cur.execute("""
                INSERT INTO stock_movements
                (product_id, user_id, movement_type, quantity)
                VALUES (%s, %s, 'IN', %s)
            """, (
                item["product_id"],
                user["id"],
                remaining
            ))

            # Update received quantity
            cur.execute("""
                UPDATE purchase_order_items
                SET received_quantity = quantity
                WHERE id = %s
            """, (item["id"],))

            received_count += remaining

        if received_count == 0:
            raise HTTPException(
                status_code=409,
                detail="All items in this purchase order are already received"
            )

        conn.commit()

        return {
            "message": "Purchase order received successfully",
            "purchase_order_id": order_id,
            "received_quantity": received_count
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


# =====================================
# GET SALES ORDERS
# ALL AUTHENTICATED USERS
# =====================================

@router.get("/sales")
def sales_orders():

    return fetch_all("""
        SELECT
            so.*,
            c.name AS customer_name
        FROM sales_orders so
        JOIN customers c ON c.id = so.customer_id
        ORDER BY so.id DESC
    """)


# =====================================
# CREATE SALES ORDER
# ALL THREE ROLES
# =====================================

@router.post("/sales", status_code=201)
def create_sales(
    data: SalesOrderIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER, STAFF)
    )
):

    if not data.items:
        raise HTTPException(
            status_code=400,
            detail="Add at least one item"
        )

    for item in data.items:

        if item.quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Product quantity must be greater than zero"
            )

        if item.unit_price < 0:
            raise HTTPException(
                status_code=400,
                detail="Unit price cannot be negative"
            )

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    try:

        # Check customer
        cur.execute(
            "SELECT id FROM customers WHERE id = %s",
            (data.customer_id,)
        )

        if not cur.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        total = 0

        # Validate available stock.
        # Also handles duplicate product IDs in the same order.
        requested_quantities = {}

        for item in data.items:

            cur.execute("""
                SELECT quantity
                FROM inventory
                WHERE product_id = %s
                FOR UPDATE
            """, (item.product_id,))

            stock = cur.fetchone()

            if not stock:
                raise HTTPException(
                    status_code=400,
                    detail=f"No inventory found for product {item.product_id}"
                )

            requested_quantities[item.product_id] = (
                requested_quantities.get(item.product_id, 0)
                + item.quantity
            )

            if stock["quantity"] < requested_quantities[item.product_id]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for product {item.product_id}"
                )

            total += item.quantity * item.unit_price

        # Generate order number
        order_number = generate_order_number("SO")

        # Create sales order
        cur.execute("""
            INSERT INTO sales_orders
            (order_number, customer_id, created_by, order_date)
            VALUES (%s, %s, %s, CURDATE())
        """, (
            order_number,
            data.customer_id,
            user["id"]
        ))

        order_id = cur.lastrowid

        # Insert items and deduct stock
        for item in data.items:

            subtotal = item.quantity * item.unit_price

            cur.execute("""
                INSERT INTO sales_order_items
                (
                    sales_order_id,
                    product_id,
                    quantity,
                    unit_price,
                    subtotal
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                order_id,
                item.product_id,
                item.quantity,
                item.unit_price,
                subtotal
            ))

            # Deduct inventory
            cur.execute("""
                UPDATE inventory
                SET quantity = quantity - %s
                WHERE product_id = %s
            """, (
                item.quantity,
                item.product_id
            ))

            # Record stock movement
            cur.execute("""
                INSERT INTO stock_movements
                (product_id, user_id, movement_type, quantity)
                VALUES (%s, %s, 'OUT', %s)
            """, (
                item.product_id,
                user["id"],
                item.quantity
            ))

        conn.commit()

        return {
            "message": "Sales order created successfully",
            "sales_order_id": order_id,
            "order_number": order_number,
            "total_amount": str(total)
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()