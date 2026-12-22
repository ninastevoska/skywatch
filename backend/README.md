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

Application and database settings are loaded and validated using Pydantic Settings.

The `.env.example` file provides the configuration template. The actual `.env` file contains local settings and credentials and must not be committed to version control.

## Project Structure

```text
backend/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   └── health.py
│   ├── models/
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   └── main.py
├── migrations/
│   ├── versions/
│   ├── env.py
│   ├── README
│   └── script.py.mako
├── tests/
│   ├── test_database.py
│   ├── test_health.py
│   └── test_models.py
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

The current test suite contains 19 tests covering API endpoints, application configuration, database connectivity, session management, database availability and data integrity.

Database model tests use transaction rollback to prevent test data from being permanently stored in the development database.

Tests must not be executed against a production database.

## Current Development Status

The backend currently provides:

- FastAPI application initialization and versioned API endpoints.
- Centralized environment-based configuration.
- CORS and OpenAPI documentation.
- PostgreSQL infrastructure.
- SQLAlchemy connection and session management.
- Application and database health checks.
- Database models for users, preferences, astronomical events, news articles, saved content and observation plans.
- Database schema management using Alembic.
- Automated tests for API functionality and database integrity.

User authentication, integration of existing services and application business logic will be introduced incrementally.

## Further Documentation

- [Functional Specification](../docs/functional-specification.md)
- [System Architecture](../docs/architecture.md)
- [Data Model](../docs/data-model.md)