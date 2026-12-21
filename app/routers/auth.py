
from fastapi import APIRouter, HTTPException

from app.schemas import RegisterIn, LoginIn
from app.database import fetch_one, execute
from app.security import (
    hash_password,
    verify_password,
    create_access_token
)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# PUBLIC REGISTRATION
# Every newly registered user receives the Staff role.
@router.post("/register", status_code=201)
def register(data: RegisterIn):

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

    # Always assign Staff role (role_id = 1)
    staff_role = fetch_one(
        "SELECT id FROM roles WHERE id = %s AND name = %s",
        (1, "staff")
    )

    if not staff_role:
        raise HTTPException(
            status_code=500,
            detail="Staff role is not configured in the database"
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
            staff_role["id"]
        )
    )

    return {
        "message": "Registration successful",
        "user_id": user_id,
        "role": "staff"
    }


# USER LOGIN
@router.post("/login")
def login(data: LoginIn):

    user = fetch_one(
        """
        SELECT
            u.id,
            u.full_name,
            u.email,
            u.hashed_password,
            u.is_active,
            r.name AS role_name
        FROM users u
        JOIN roles r ON r.id = u.role_id
        WHERE u.email = %s
        """,
        (data.email,)
    )

    if not user or not verify_password(
        data.password,
        user["hashed_password"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    if not user["is_active"]:
        raise HTTPException(
            status_code=403,
            detail="Account is inactive"
        )

    token = create_access_token(
        user["id"],
        user["role_name"]
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "user_id": user["id"],
            "name": user["full_name"],
            "email": user["email"],
            "role": user["role_name"]
        }
    }
