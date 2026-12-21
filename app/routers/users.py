from fastapi import APIRouter, Depends, HTTPException

from app.database import fetch_all, fetch_one, execute
from app.security import (
    require_roles,
    hash_password,
    ADMIN
)
from app.schemas import UserCreateIn, UserRoleUpdateIn


router = APIRouter(
    prefix="/api/users",
    tags=["Users"]
)


# =====================================
# VIEW ALL USERS - ADMIN ONLY
# =====================================

@router.get("/")
def users(admin=Depends(require_roles(ADMIN))):

    return fetch_all(
        """
        SELECT
            u.id,
            u.full_name,
            u.email,
            u.phone,
            u.role_id,
            r.name AS role_name
        FROM users u
        JOIN roles r ON r.id = u.role_id
        ORDER BY u.id DESC
        """
    )


# =====================================
# CREATE NEW USER - ADMIN ONLY
# =====================================

@router.post("/", status_code=201)
def create_user(
    data: UserCreateIn,
    admin=Depends(require_roles(ADMIN))
):

    # Check whether email already exists
    existing_user = fetch_one(
        "SELECT id FROM users WHERE email = %s",
        (data.email,)
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    # Check whether selected role exists
    role = fetch_one(
        "SELECT id, name FROM roles WHERE id = %s",
        (data.role_id,)
    )

    if not role:
        raise HTTPException(
            status_code=400,
            detail="Invalid role_id"
        )

    # Create user
    user_id, _ = execute(
        """
        INSERT INTO users
        (full_name, email, hashed_password, role_id, is_active)
        VALUES (%s, %s, %s, %s, 1)
        """,
        (
            data.name,
            data.email,
            hash_password(data.password),
            data.role_id
        )
    )

    return {
        "message": "User created successfully",
        "user_id": user_id,
        "name": data.name,
        "email": data.email,
        "role": role["name"]
    }


# =====================================
# CHANGE USER ROLE - ADMIN ONLY
# =====================================

@router.put("/{user_id}/role")
def update_user_role(
    user_id: int,
    data: UserRoleUpdateIn,
    admin=Depends(require_roles(ADMIN))
):

    # Check whether user exists
    user = fetch_one(
        """
        SELECT id, role_id, is_active
        FROM users
        WHERE id = %s
        """,
        (user_id,)
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # Check whether selected role exists
    role = fetch_one(
        "SELECT id, name FROM roles WHERE id = %s",
        (data.role_id,)
    )

    if not role:
        raise HTTPException(
            status_code=400,
            detail="Invalid role_id"
        )

    # Prevent the last active Admin from losing Admin access
    if (
        user["role_id"] == 2
        and data.role_id != 2
        and user["is_active"]
    ):

        admin_count = fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM users
            WHERE role_id = 2
            AND is_active = 1
            """
        )

        if admin_count["total"] <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot change the role of the last active Admin"
            )

    # Update user role
    execute(
        """
        UPDATE users
        SET role_id = %s
        WHERE id = %s
        """,
        (data.role_id, user_id)
    )

    return {
        "message": "User role updated successfully",
        "user_id": user_id,
        "new_role": role["name"]
    }