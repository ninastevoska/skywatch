# SkyWatch Core Backend

The central application backend of SkyWatch, responsible for coordinating integration services, managing application data and providing a unified API for the frontend.

## Quick Start

### Prerequisites

- Python 3.12
- Docker Desktop with Docker Compose

### Installation and Configuration

Run the following commands from the root of the SkyWatch repository using PowerShell:

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

Create the local configuration file if it does not already exist:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Set a secure `POSTGRES_PASSWORD` in the `.env` file before initializing the database for the first time.

### Start PostgreSQL

Make sure Docker Desktop is running, then start PostgreSQL:

```powershell
docker compose up -d --wait
```

### Apply Database Migrations

After starting the PostgreSQL container, apply the database migrations:

```powershell
python -m alembic upgrade head
```

To check the current database migration:

```powershell
python -m alembic current
```

Alembic manages database schema changes and tracks the applied migration revisions.

### Start the Backend

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend is available at http://127.0.0.1:8000.

## API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI specification: http://127.0.0.1:8000/openapi.json
- Application health: http://127.0.0.1:8000/api/v1/health
- Database health: http://127.0.0.1:8000/api/v1/health/database

### Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register a new user |
| POST | `/api/v1/auth/login` | Authenticate a user and create a session |
| GET | `/api/v1/auth/me` | Retrieve the currently authenticated user |
| POST | `/api/v1/auth/logout` | Revoke the current session |

The authentication flow can be tested using Swagger UI. Register a user, log in, retrieve the current user, log out and verify that the protected endpoint is no longer accessible.

State-changing authentication requests must include an allowed `Origin` header.

## Authentication and Security

SkyWatch uses server-side authentication sessions stored in PostgreSQL.

Passwords are hashed using Argon2id with automatically generated salts. Session tokens are generated using Python's `secrets` module, and only their SHA-256 hashes are stored in the database.

The original session token is delivered through an HttpOnly cookie. Session validity is checked by the backend when accessing protected endpoints.

The authentication mechanism includes:

- Password hashing and input validation.
- Case-insensitive email uniqueness.
- Absolute session expiration and inactivity timeout.
- Session revocation during logout.
- Secure cookie settings and origin validation.
- Rate limiting for registration and login requests.
- Restricted user response schemas.

## Database

The backend uses PostgreSQL 17, SQLAlchemy for database modeling and access, Psycopg as the PostgreSQL driver, and Alembic for database schema migrations.

PostgreSQL runs in a Docker container with persistent storage provided by a Docker volume. The database is accessible locally through port 5432.

To check the database status:

```powershell
docker compose ps
```

To stop the database without removing its persistent data:

```powershell
docker compose stop
```

To check for database schema changes that require a new migration:

```powershell
python -m alembic check
```

## Configuration

Application, database and authentication settings are loaded and validated using Pydantic Settings.

The `.env.example` file provides the configuration template. The actual `.env` file contains local settings and credentials and must not be committed to version control.

The default authentication settings are:

- Session cookie name: `skywatch_session`
- Maximum session lifetime: 24 hours
- Session inactivity timeout: 1 hour

During frontend development, use a consistent hostname for the frontend and backend to ensure correct cookie handling. Configure `BACKEND_ORIGIN` and `CORS_ORIGINS` to match the actual application origins.

Production deployments must use HTTPS, disable debug mode and explicitly configure trusted application origins.

The current rate limiter uses in-memory storage and is intended for single-process development environments. Distributed production deployments require shared rate-limit storage and appropriate proxy configuration.

## Project Structure

```text
backend/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   └── health.py
│   ├── models/
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── auth.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── auth.py
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── dependencies.py
│   ├── main.py
│   ├── rate_limit.py
│   └── security.py
├── migrations/
│   ├── versions/
│   ├── env.py
│   ├── README
│   └── script.py.mako
├── tests/
│   ├── test_auth.py
│   ├── test_database.py
│   ├── test_health.py
│   ├── test_models.py
│   └── test_security.py
├── alembic.ini
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── README.md
```

## Testing

From the `backend/` directory, with the virtual environment activated, PostgreSQL running and database migrations applied:

```powershell
python -m pytest tests/ -v
```

The current test suite contains 38 tests covering:

- API endpoints and health checks.
- Application configuration and database connectivity.
- Database models and data integrity.
- Password hashing and session token generation.
- User registration, login and logout.
- Session expiration and authentication enforcement.
- Origin validation and authentication rate limiting.

Database and authentication tests use transaction rollback to prevent test data from being permanently stored.

Tests must not be executed against a production database.

## Current Development Status

The backend currently provides:

- FastAPI application initialization and versioned API endpoints.
- Centralized environment-based configuration.
- CORS and OpenAPI documentation.
- PostgreSQL infrastructure.
- SQLAlchemy connection and session management.
- Application and database health checks.
- Database models and Alembic migrations.
- Session-based user authentication.
- Reusable authentication dependencies.
- Automated functional and security tests.

The authentication implementation currently supports local email and password accounts. Email verification, password recovery, external authentication providers and additional production hardening remain future extensions.

Integration of existing services and application business logic will be introduced incrementally.

## Further Documentation

- [Functional Specification](../docs/functional-specification.md)
- [System Architecture](../docs/architecture.md)
- [Data Model](../docs/data-model.md)