# SkyWatch Core Backend

The central application backend of SkyWatch, responsible for coordinating integration services, managing application data and providing a unified API for the frontend.

## Quick Start

### Prerequisites

- Python 3.12
- Docker Desktop with Docker Compose

### Installation and Startup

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

Make sure Docker Desktop is running, then start PostgreSQL:

```powershell
docker compose up -d --wait
```

Start the backend:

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

The backend uses PostgreSQL 17, SQLAlchemy and Psycopg.

PostgreSQL runs in a Docker container with persistent storage provided by a Docker volume. The database is accessible locally through port 5432.

To check the database status:

```powershell
docker compose ps
```

To stop the database without removing its persistent data:

```powershell
docker compose stop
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
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   └── main.py
├── tests/
│   ├── test_database.py
│   └── test_health.py
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── README.md
```

## Testing

From the `backend/` directory, with the virtual environment activated and PostgreSQL running:

```powershell
python -m pytest tests/ -v
```

The current test suite contains 14 tests covering API endpoints, application configuration, database connectivity, session management and database availability handling.

## Current Development Status

The backend currently provides:

- FastAPI application initialization and versioned API endpoints.
- Centralized environment-based configuration.
- CORS and OpenAPI documentation.
- PostgreSQL infrastructure.
- SQLAlchemy connection and session management.
- Application and database health checks.
- Automated tests.

Database models, schema migrations, authentication and business functionalities will be introduced incrementally.

## Further Documentation

- [Functional Specification](../docs/functional-specification.md)
- [System Architecture](../docs/architecture.md)
- [Data Model](../docs/data-model.md)