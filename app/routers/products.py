
from fastapi import APIRouter, Depends, HTTPException

from app.database import fetch_all, fetch_one, execute
from app.security import (
    get_current_user,
    require_roles,
    ADMIN,
    INVENTORY_MANAGER
)
from app.schemas import ProductIn


router = APIRouter(
    prefix="/api/products",
    tags=["Products"],
    dependencies=[Depends(get_current_user)]
)


# =====================================
# GET ALL PRODUCTS
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/")
def list_products(
    search: str = ""
):

    term = f"%{search}%"

    return fetch_all(
        """
        SELECT
            p.*,
            c.name AS category_name
        FROM products p
        LEFT JOIN categories c ON c.id = p.category_id
        WHERE p.name LIKE %s OR p.sku LIKE %s
        ORDER BY p.id DESC
        """,
        (term, term)
    )


# =====================================
# GET SINGLE PRODUCT
# Admin, Inventory Manager, Staff
# =====================================

@router.get("/{product_id}")
def get_product(product_id: int):

    product = fetch_one(
        """
        SELECT
            p.*,
            c.name AS category_name
        FROM products p
        LEFT JOIN categories c ON c.id = p.category_id
        WHERE p.id = %s
        """,
        (product_id,)
    )

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


# =====================================
# CREATE PRODUCT
# Admin, Inventory Manager
# =====================================

@router.post("/", status_code=201)
def create_product(
    data: ProductIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    product_data = data.model_dump()

    # Check duplicate SKU
    if fetch_one(
        "SELECT id FROM products WHERE sku = %s",
        (product_data["sku"],)
    ):

        raise HTTPException(
            status_code=409,
            detail="SKU already exists"
        )

    # Check category
    if not fetch_one(
        "SELECT id FROM categories WHERE id = %s",
        (product_data["category_id"],)
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid category ID"
        )

    # Check supplier
    if product_data["supplier_id"] is not None:

        if not fetch_one(
            "SELECT id FROM suppliers WHERE id = %s",
            (product_data["supplier_id"],)
        ):

            raise HTTPException(
                status_code=400,
                detail="Invalid supplier ID"
            )

    product_id, _ = execute(
        """
        INSERT INTO products
        (
            name,
            sku,
            description,
            category_id,
            supplier_id,
            purchase_price,
            selling_price,
            unit,
            is_active
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        (
            product_data["name"],
            product_data["sku"],
            product_data["description"],
            product_data["category_id"],
            product_data["supplier_id"],
            product_data["purchase_price"],
            product_data["selling_price"],
            product_data["unit"],
            product_data["is_active"]
        )
    )

    return {
        "message": "Product created successfully",
        "product_id": product_id
    }


# =====================================
# UPDATE PRODUCT
# Admin, Inventory Manager
# =====================================

@router.put("/{product_id}")
def update_product(
    product_id: int,
    data: ProductIn,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    if not fetch_one(
        "SELECT id FROM products WHERE id = %s",
        (product_id,)
    ):

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    product_data = data.model_dump(exclude_unset=True)

    # Check duplicate SKU
    if "sku" in product_data:

        duplicate = fetch_one(
            """
            SELECT id
            FROM products
            WHERE sku = %s AND id <> %s
            """,
            (product_data["sku"], product_id)
        )

        if duplicate:

            raise HTTPException(
                status_code=409,
                detail="SKU already exists"
            )

    # Validate category
    if product_data.get("category_id") is not None:

        if not fetch_one(
            "SELECT id FROM categories WHERE id = %s",
            (product_data["category_id"],)
        ):

            raise HTTPException(
                status_code=400,
                detail="Invalid category ID"
            )

    # Validate supplier
    if product_data.get("supplier_id") is not None:

        if not fetch_one(
            "SELECT id FROM suppliers WHERE id = %s",
            (product_data["supplier_id"],)
        ):

            raise HTTPException(
                status_code=400,
                detail="Invalid supplier ID"
            )

    allowed_fields = [
        "name",
        "sku",
        "description",
        "category_id",
        "supplier_id",
        "purchase_price",
        "selling_price",
        "unit",
        "is_active"
    ]

    fields = [
        field for field in allowed_fields
        if field in product_data
    ]

    if not fields:

        raise HTTPException(
            status_code=400,
            detail="No fields provided"
        )

    assignments = ", ".join(
        f"{field} = %s" for field in fields
    )

    values = [
        product_data[field] for field in fields
    ]

    execute(
        f"UPDATE products SET {assignments} WHERE id = %s",
        tuple(values + [product_id])
    )

    return {
        "message": "Product updated successfully"
    }


# =====================================
# DELETE PRODUCT
# Admin, Inventory Manager
# =====================================

@router.delete("/{product_id}")
def delete_product(
    product_id: int,
    user=Depends(
        require_roles(ADMIN, INVENTORY_MANAGER)
    )
):

    if not fetch_one(
        "SELECT id FROM products WHERE id = %s",
        (product_id,)
    ):

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    try:

        execute(
            "DELETE FROM products WHERE id = %s",
            (product_id,)
        )

    except Exception:

        raise HTTPException(
            status_code=409,
            detail="Cannot delete product because it is used in inventory or orders"
        )

    return {
        "message": "Product deleted successfully"
    }
