
from fastapi import APIRouter, Depends, HTTPException

from app.database import fetch_all, fetch_one, execute
from app.schemas import WarehouseIn

from app.security import (
    get_current_user,
    require_roles,
    ADMIN,
    INVENTORY_MANAGER
)


router = APIRouter(
    prefix="/api/warehouses",
    tags=["Warehouses"],
    dependencies=[Depends(get_current_user)]
)


# =====================================
# GET ALL WAREHOUSES
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/")
def list_warehouses():

    return fetch_all(
        "SELECT * FROM warehouses ORDER BY id DESC"
    )


# =====================================
# GET SINGLE WAREHOUSE
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/{warehouse_id}")
def get_warehouse(warehouse_id: int):

    warehouse = fetch_one(
        "SELECT * FROM warehouses WHERE id = %s",
        (warehouse_id,)
    )

    if not warehouse:

        raise HTTPException(
            status_code=404,
            detail="Warehouse not found"
        )

    return warehouse


# =====================================
# ADD WAREHOUSE
# Admin, Inventory Manager
# =====================================

@router.post("/", status_code=201)
def add_warehouse(
    data: WarehouseIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    warehouse_id, _ = execute(
        """
        INSERT INTO warehouses
        (warehouse_name, location, capacity, status)
        VALUES (%s, %s, %s, %s)
        """,
        (
            data.warehouse_name,
            data.location,
            data.capacity,
            data.status
        )
    )

    return {
        "message": "Warehouse created successfully",
        "warehouse_id": warehouse_id
    }


# =====================================
# UPDATE WAREHOUSE
# Admin, Inventory Manager
# =====================================

@router.put("/{warehouse_id}")
def update_warehouse(
    warehouse_id: int,
    data: WarehouseIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    existing = fetch_one(
        "SELECT id FROM warehouses WHERE id = %s",
        (warehouse_id,)
    )

    if not existing:

        raise HTTPException(
            status_code=404,
            detail="Warehouse not found"
        )

    execute(
        """
        UPDATE warehouses
        SET warehouse_name = %s,
            location = %s,
            capacity = %s,
            status = %s
        WHERE id = %s
        """,
        (
            data.warehouse_name,
            data.location,
            data.capacity,
            data.status,
            warehouse_id
        )
    )

    return {
        "message": "Warehouse updated successfully"
    }


# =====================================
# DELETE WAREHOUSE
# Admin, Inventory Manager
# =====================================

@router.delete("/{warehouse_id}")
def delete_warehouse(
    warehouse_id: int,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    existing = fetch_one(
        "SELECT id FROM warehouses WHERE id = %s",
        (warehouse_id,)
    )

    if not existing:

        raise HTTPException(
            status_code=404,
            detail="Warehouse not found"
        )

    try:

        execute(
            "DELETE FROM warehouses WHERE id = %s",
            (warehouse_id,)
        )

    except Exception:

        raise HTTPException(
            status_code=409,
            detail="Cannot delete warehouse because it is linked to inventory or orders"
        )

    return {
        "message": "Warehouse deleted successfully"
    }
