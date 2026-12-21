from fastapi import APIRouter, Depends, HTTPException

from app.database import fetch_all, fetch_one, execute
from app.schemas import ShipmentIn
from app.security import (
    get_current_user,
    require_roles,
    ADMIN,
    INVENTORY_MANAGER
)


router = APIRouter(
    prefix="/api/shipments",
    tags=["Shipments"],
    dependencies=[Depends(get_current_user)]
)


# =====================================
# GET ALL SHIPMENTS
# ALL AUTHENTICATED USERS
# =====================================

@router.get("/")
def list_shipments():

    return fetch_all("""
        SELECT
            sh.*,
            so.customer_id,
            so.order_number
        FROM shipments sh
        JOIN sales_orders so
            ON so.id = sh.sales_order_id
        ORDER BY sh.id DESC
    """)


# =====================================
# CREATE SHIPMENT
# ADMIN AND INVENTORY MANAGER
# =====================================

@router.post("/", status_code=201)
def create_shipment(
    data: ShipmentIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    # Check whether sales order exists
    order = fetch_one(
        "SELECT id FROM sales_orders WHERE id = %s",
        (data.sales_order_id,)
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Sales order not found"
        )

    # Insert shipment
    shipment_id, _ = execute(
        """
        INSERT INTO shipments
        (
            sales_order_id,
            carrier,
            tracking_number,
            expected_delivery
        )
        VALUES (%s, %s, %s, %s)
        """,
        (
            data.sales_order_id,
            data.carrier,
            data.tracking_number,
            data.expected_delivery
        )
    )

    return {
        "message": "Shipment created successfully",
        "shipment_id": shipment_id
    }