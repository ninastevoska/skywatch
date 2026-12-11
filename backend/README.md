# SkyWatch Core Backend

The central application backend of SkyWatch, responsible for coordinating integration services, managing application data and providing a unified API for the frontend.

## Quick Start

### Prerequisites

- Python 3.12
- Git

### Installation and Startup

Run the following commands from the root of the SkyWatch repository using PowerShell:

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

Copy-Item .env.example .env

python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend is now available at http://127.0.0.1:8000.

### API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI specification: http://127.0.0.1:8000/openapi.json
- Health check: http://127.0.0.1:8000/api/v1/health

To stop the server, press `Ctrl+C`.

## Configuration

Application settings are managed through environment variables in the `.env` file.

The `.env.example` file provides the default development configuration. The actual `.env` file is excluded from version control and must not be committed.

Configuration is loaded and validated using Pydantic Settings.

## Project Structure

```text
backend/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   └── health.py
│   ├── __init__.py
│   ├── config.py
│   └── main.py
├── tests/
│   └── test_health.py
├── .env.example
├── requirements.txt
└── README.md
```

The backend follows a modular structure that will be extended as application functionalities and integration services are introduced.

## Testing

From the `backend/` directory, with the virtual environment activated, run:

```powershell
python -m pytest tests/ -v
```

The initial test suite covers the health endpoint, root endpoint, OpenAPI specification, Swagger documentation, CORS configuration and unknown endpoint handling.

## Current Development Status

The initial backend provides:

- FastAPI application initialization.
- Centralized environment-based configuration.
- Versioned API endpoints.
- CORS configuration for frontend communication.
- Automatically generated OpenAPI documentation.
- Application health monitoring.
- Automated API tests.

Database integration, authentication, business logic and integration with existing SkyWatch components will be introduced incrementally.

The initial backend can be started independently without running the other SkyWatch components.

## Further Documentation

- [Functional Specification](../docs/functional-specification.md)
- [System Architecture](../docs/architecture.md)