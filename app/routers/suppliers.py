
from fastapi import APIRouter, Depends, HTTPException

from app.database import fetch_all, fetch_one, execute
from app.schemas import SupplierIn

from app.security import (
    get_current_user,
    require_roles,
    ADMIN,
    INVENTORY_MANAGER
)


router = APIRouter(
    prefix="/api/suppliers",
    tags=["Suppliers"],
    dependencies=[Depends(get_current_user)]
)


# =====================================
# GET ALL SUPPLIERS
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/")
def list_suppliers(search: str = ""):

    term = f"%{search}%"

    return fetch_all(
        """
        SELECT *
        FROM suppliers
        WHERE name LIKE %s
           OR email LIKE %s
           OR contact_person LIKE %s
        ORDER BY id DESC
        """,
        (term, term, term)
    )


# =====================================
# GET SINGLE SUPPLIER
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/{supplier_id}")
def get_supplier(supplier_id: int):

    supplier = fetch_one(
        "SELECT * FROM suppliers WHERE id = %s",
        (supplier_id,)
    )

    if not supplier:

        raise HTTPException(
            status_code=404,
            detail="Supplier not found"
        )

    return supplier


# =====================================
# ADD SUPPLIER
# Admin, Inventory Manager
# =====================================

@router.post("/", status_code=201)
def add_supplier(
    data: SupplierIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    supplier = data.model_dump()

    # Check duplicate email
    if supplier["email"]:

        existing = fetch_one(
            "SELECT id FROM suppliers WHERE email = %s",
            (supplier["email"],)
        )

        if existing:

            raise HTTPException(
                status_code=409,
                detail="Supplier email already exists"
            )

    supplier_id, _ = execute(
        """
        INSERT INTO suppliers
        (name, contact_person, email, phone, address)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (
            supplier["name"],
            supplier["contact_person"],
            supplier["email"],
            supplier["phone"],
            supplier["address"]
        )
    )

    return {
        "message": "Supplier created successfully",
        "supplier_id": supplier_id
    }


# =====================================
# UPDATE SUPPLIER
# Admin, Inventory Manager
# =====================================

@router.put("/{supplier_id}")
def update_supplier(
    supplier_id: int,
    data: SupplierIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    existing_supplier = fetch_one(
        "SELECT id FROM suppliers WHERE id = %s",
        (supplier_id,)
    )

    if not existing_supplier:

        raise HTTPException(
            status_code=404,
            detail="Supplier not found"
        )

    supplier = data.model_dump()

    # Check duplicate email
    if supplier["email"]:

        existing_email = fetch_one(
            """
            SELECT id
            FROM suppliers
            WHERE email = %s AND id <> %s
            """,
            (supplier["email"], supplier_id)
        )

        if existing_email:

            raise HTTPException(
                status_code=409,
                detail="Supplier email already exists"
            )

    execute(
        """
        UPDATE suppliers
        SET name = %s,
            contact_person = %s,
            email = %s,
            phone = %s,
            address = %s
        WHERE id = %s
        """,
        (
            supplier["name"],
            supplier["contact_person"],
            supplier["email"],
            supplier["phone"],
            supplier["address"],
            supplier_id
        )
    )

    return {
        "message": "Supplier updated successfully"
    }


# =====================================
# DELETE SUPPLIER
# Admin, Inventory Manager
# =====================================

@router.delete("/{supplier_id}")
def delete_supplier(
    supplier_id: int,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    existing_supplier = fetch_one(
        "SELECT id FROM suppliers WHERE id = %s",
        (supplier_id,)
    )

    if not existing_supplier:

        raise HTTPException(
            status_code=404,
            detail="Supplier not found"
        )

    try:

        execute(
            "DELETE FROM suppliers WHERE id = %s",
            (supplier_id,)
        )

    except Exception:

        raise HTTPException(
            status_code=409,
            detail="Cannot delete supplier because it is linked to products or orders"
        )

    return {
        "message": "Supplier deleted successfully"
    }
