
from fastapi import APIRouter, Depends, HTTPException

from app.database import fetch_all, fetch_one, execute
from app.schemas import CustomerIn

from app.security import (
    get_current_user,
    require_roles,
    ADMIN,
    INVENTORY_MANAGER
)


router = APIRouter(
    prefix="/api/customers",
    tags=["Customers"],
    dependencies=[Depends(get_current_user)]
)


# =====================================
# GET ALL CUSTOMERS
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/")
def list_customers(search: str = ""):

    term = f"%{search}%"

    return fetch_all(
        """
        SELECT *
        FROM customers
        WHERE name LIKE %s
           OR email LIKE %s
           OR phone LIKE %s
        ORDER BY id DESC
        """,
        (term, term, term)
    )


# =====================================
# GET SINGLE CUSTOMER
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/{customer_id}")
def get_customer(customer_id: int):

    customer = fetch_one(
        "SELECT * FROM customers WHERE id = %s",
        (customer_id,)
    )

    if not customer:

        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    return customer


# =====================================
# ADD CUSTOMER
# Admin, Inventory Manager
# =====================================

@router.post("/", status_code=201)
def add_customer(
    data: CustomerIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    customer = data.model_dump()

    customer_id, _ = execute(
        """
        INSERT INTO customers
        (name, email, phone, address)
        VALUES (%s, %s, %s, %s)
        """,
        (
            customer["customer_name"],
            customer["email"],
            customer["phone"],
            customer["address"]
        )
    )

    return {
        "message": "Customer created successfully",
        "customer_id": customer_id
    }


# =====================================
# UPDATE CUSTOMER
# Admin, Inventory Manager
# =====================================

@router.put("/{customer_id}")
def update_customer(
    customer_id: int,
    data: CustomerIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    existing = fetch_one(
        "SELECT id FROM customers WHERE id = %s",
        (customer_id,)
    )

    if not existing:

        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    customer = data.model_dump()

    execute(
        """
        UPDATE customers
        SET name = %s,
            email = %s,
            phone = %s,
            address = %s
        WHERE id = %s
        """,
        (
            customer["customer_name"],
            customer["email"],
            customer["phone"],
            customer["address"],
            customer_id
        )
    )

    return {
        "message": "Customer updated successfully"
    }


# =====================================
# DELETE CUSTOMER
# Admin, Inventory Manager
# =====================================

@router.delete("/{customer_id}")
def delete_customer(
    customer_id: int,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    existing = fetch_one(
        "SELECT id FROM customers WHERE id = %s",
        (customer_id,)
    )

    if not existing:

        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    try:

        execute(
            "DELETE FROM customers WHERE id = %s",
            (customer_id,)
        )

    except Exception:

        raise HTTPException(
            status_code=409,
            detail="Cannot delete customer because it is linked to sales orders"
        )

    return {
        "message": "Customer deleted successfully"
    }
