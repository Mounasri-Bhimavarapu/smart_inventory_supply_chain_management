# Smart Inventory & Supply Chain Management – Backend

Backend built with Python, FastAPI and MySQL 8.0 using `mysql-connector-python` (no SQLAlchemy).

## 1. Requirements
- Python 3.10 or 3.11 recommended
- MySQL Server 8.0
- VS Code

## 2. Create database
Open MySQL Workbench and execute `database/schema.sql`.

## 3. Configure environment
From the `backend` folder:

```powershell
copy .env.example .env
```

Edit `.env` and set your actual MySQL password. Do not share your `.env` file.

## 4. Create virtual environment (PowerShell)

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If Python 3.10 is not installed, use `python -m venv .venv` instead.

## 5. Start backend

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open:
- API: http://127.0.0.1:8000
- Swagger docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

## 6. Important setup notes
- Register the first admin directly in MySQL or temporarily set role_id to the admin role when registering. Public registration defaults to role_id 2 and should not be exposed as unrestricted admin registration in production.
- The schema seeds role names: admin, inventory_manager, supplier, sales_manager, warehouse_staff.
- Authenticate using `/api/auth/login`; click Authorize in Swagger and enter `Bearer YOUR_TOKEN`.
- All protected routes require a valid JWT.
- Only use the API with the matching schema in `database/schema.sql`.

## 7. Main API groups
- `/api/auth`
- `/api/products`
- `/api/suppliers`
- `/api/customers`
- `/api/warehouses`
- `/api/inventory`
- `/api/orders`
- `/api/shipments`
- `/api/dashboard`
- `/api/users`

This is a development starter. Before production, add refresh tokens, password reset, rate limiting, stricter registration policy, audit logging on all actions, automated tests, and deployment secrets management.
