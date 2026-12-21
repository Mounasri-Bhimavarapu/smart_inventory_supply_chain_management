
import os
import bcrypt

from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from dotenv import load_dotenv

from app.database import fetch_one

load_dotenv()


# =====================================
# JWT CONFIGURATION
# =====================================

SECRET_KEY = os.getenv("SECRET_KEY", "CHANGE_THIS_SECRET_KEY")
ALGORITHM = "HS256"

TOKEN_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)

bearer = HTTPBearer(auto_error=False)


# =====================================
# ROLE CONFIGURATION
# =====================================

ADMIN = "admin"
INVENTORY_MANAGER = "inventory_manager"
STAFF = "staff"


# =====================================
# PASSWORD SECURITY
# =====================================

def hash_password(password: str) -> str:

    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:

    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            hashed.encode("utf-8")
        )

    except Exception:
        return False


# =====================================
# CREATE JWT TOKEN
# =====================================

def create_access_token(user_id: int, role_name: str):

    expires = datetime.now(timezone.utc) + timedelta(
        minutes=TOKEN_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "role": role_name,
        "exp": expires
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# =====================================
# GET CURRENT LOGGED-IN USER
# =====================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer)
):

    if credentials is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    try:

        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = int(payload.get("sub"))

    except (JWTError, TypeError, ValueError):

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )

    user = fetch_one(
        """
        SELECT
            u.id,
            u.full_name,
            u.email,
            u.role_id,
            u.is_active,
            r.name AS role_name
        FROM users u
        JOIN roles r ON r.id = u.role_id
        WHERE u.id = %s
        """,
        (user_id,)
    )

    if not user or not user["is_active"]:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User is inactive or does not exist"
        )

    return user


# =====================================
# ROLE AUTHORIZATION
# =====================================

def require_roles(*allowed_roles):

    def checker(
        user=Depends(get_current_user)
    ):

        if user["role_name"].lower() not in allowed_roles:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action"
            )

        return user

    return checker


# =====================================
# COMMON ROLE PERMISSIONS
# =====================================

def admin_only():
    return require_roles(ADMIN)


def admin_or_manager():
    return require_roles(
        ADMIN,
        INVENTORY_MANAGER
    )


def all_authenticated_users():
    return require_roles(
        ADMIN,
        INVENTORY_MANAGER,
        STAFF
    )
