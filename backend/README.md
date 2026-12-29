# SkyWatch Core Backend

The central application backend of SkyWatch, responsible for coordinating integration services, managing application data and providing a unified API for the frontend.

## Quick Start

### Prerequisites

- Python 3.12
- Docker Desktop with Docker Compose
- Node.js and npm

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
Install the dependencies of the existing astronomy news parser
from the `backend/` directory:

```powershell
npm ci --prefix ../parser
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

### Start the Observation Conditions Service

Open a separate PowerShell terminal from the repository root:

```powershell
cd observation-conditions

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r backend/requirements.txt

cd backend

python -m app.grpc.server
```

The gRPC server runs on `127.0.0.1:50051`.
Keep this terminal open while using observation conditions.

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

### Astronomical Events Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/events` | List, search and filter astronomical events |
| GET | `/api/v1/events/{event_id}` | Retrieve event details |

The events endpoint supports date range filtering, event type
filtering, text search and pagination.

### Astronomy News Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/news` | List, search, filter and sort astronomy news |
| GET | `/api/v1/news/{article_id}` | Retrieve individual article details |

The news endpoint supports date range filtering, text search,
sorting by publication date and pagination.

### Observation Conditions Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/observation-conditions/forecast` | Retrieve hourly weather forecasts |
| POST | `/api/v1/observation-conditions/evaluate` | Evaluate weather suitability |
| POST | `/api/v1/observation-conditions/windows` | Find suitable observation windows |
| POST | `/api/v1/observation-conditions/compare/stream` | Stream location comparison results |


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

## Observation Conditions

The core backend communicates directly with the existing
Observation Conditions service through gRPC and Protocol Buffers.

The service retrieves weather forecasts from Open-Meteo,
evaluates weather suitability and identifies suitable observation
windows.

Weather data is retrieved on demand. Unlike astronomical events
and astronomy news, it is not periodically synchronized with
the database.

Location comparison uses gRPC server-side streaming.
The core backend forwards individual results to the frontend
using Server-Sent Events (SSE).

Both components use the shared service definition located at
`observation-conditions/proto/observation_conditions.proto`.

The generated Python Protobuf modules are stored in `backend/proto/`.

The current assessment considers weather conditions only.
Astronomical visibility and light pollution are not included.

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

## Astronomical Events and Synchronization

Astronomical events are retrieved from the SpaceCatalog REST API
and stored in PostgreSQL.

The synchronization covers the current and following calendar year.
Existing records are updated without creating duplicates or changing
their internal identifiers. Previously stored historical events
are preserved.

APScheduler manages automatic synchronization in the background.
The next execution is determined from the last successful
synchronization stored in the database.

The default synchronization interval is 24 hours.

If the external API is unavailable, existing data remains available.

The scheduler starts and stops with the FastAPI application.
It is designed for single-process execution and is disabled
during automated testing.

## Astronomy News and Synchronization

Astronomy news is collected from NASA Watch the Skies using
the existing Node.js and Puppeteer web scraper.

The Python backend executes the scraper through the subprocess
module, validates the generated JSON data using Pydantic and
synchronizes articles with PostgreSQL.

Articles are uniquely identified by their original URLs.
Synchronization preserves existing internal identifiers and
prevents duplicate records.

The shared APScheduler instance refreshes news every 24 hours
by default. If synchronization fails, previously stored news
remains available.

The generated JSON file is an intermediate data format and
is not required in version control. PostgreSQL is the primary
data source for the application frontend.

On the first application startup, initial data synchronization
runs in the background. News may not be immediately available.

## Location Explorer

The core backend integrates with the Location Finder service
through its REST API.

The integration provides:

- Geographic location search using Open-Meteo Geocoding.
- Discovery of reachable observation locations.
- Travel distance and duration estimation.
- Reachable area visualization using GeoJSON isochrones.
- Navigation route calculation.

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/locations/search` | Search geographic locations |
| POST | `/api/v1/locations/discover` | Discover reachable locations |
| POST | `/api/v1/locations/route` | Calculate a navigation route |

### Integration Architecture

The Location Finder remains an independent service.

The core backend communicates with its REST API, while
the Location Finder API communicates with its worker
through Windows Named Pipes.

The worker integrates OpenRouteService and OpenPoiService
for geographic discovery and routing.

Location data is retrieved on demand. No scheduled
synchronization or persistent storage is required for
location discovery.

The Location Finder API must be running at
http://127.0.0.1:8003 by default.

Weather suitability is evaluated separately through
the Observation Conditions service.


## AI Recommendations

The central backend integrates the existing LLM Observation
Planner service through REST.

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/ai/facts` | Generate astronomical event explanations |
| POST | `/api/v1/ai/equipment` | Generate personalized equipment recommendations |
| POST | `/api/v1/ai/guide` | Generate contextual observation guides |

### Integration

- Astronomical event data is retrieved from PostgreSQL.
- Prompts are dynamically constructed using event data and
  user-provided preferences.
- Observation guides may include weather assessments retrieved
  from the Observation Conditions gRPC service.
- Guides can also be generated when weather data is unavailable.
- The LLM service communicates with OpenRouter.
- Structured JSON responses are validated using Pydantic.
- All AI endpoints require authentication and a trusted origin.
- The OpenRouter API key remains within the LLM service.

### Configuration

```env
LLM_BASE_URL=http://127.0.0.1:8005
LLM_TIMEOUT_SECONDS=75
```

The LLM Observation Planner must be running on the configured address.

### Tests

```bash
python -m pytest tests/test_ai.py -v
```

## Tourism Analytics

The core backend integrates with the Astro Destination
service through its REST API.

Tourism statistics are obtained from the Statistical
Office of the Republic of Slovenia (SURS) in PC-Axis
format.

The Astro Destination service downloads, processes and
refreshes the dataset every 7 days by default.

## Observation Plans

Authenticated users can create and manage personalized
astronomical observation plans.

Each observation plan includes an astronomical event,
observation location, planned time interval, status,
and optional personal notes.

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/plans` | Create an observation plan |
| GET | `/api/v1/plans` | List observation plans |
| GET | `/api/v1/plans/{plan_id}` | Retrieve a specific plan |
| PUT | `/api/v1/plans/{plan_id}` | Update an observation plan |
| DELETE | `/api/v1/plans/{plan_id}` | Delete an observation plan |

### Implementation

- Observation plans are stored in PostgreSQL.
- Each plan references an existing astronomical event.
- Location information is stored independently of saved locations.
- Timezone-aware timestamps are required.
- The observation end time must be after the start time.
- Supported statuses are planned, completed and cancelled.
- Plans can be filtered by status and paginated.
- Users can only access and modify their own plans.
- All endpoints require session-based authentication.
- State-changing requests require a trusted origin.

Creating an observation plan does not require weather forecasts,
routing information or AI recommendations.

### Tests

```bash
python -m pytest tests/test_plans.py -v
```

## User Preferences

Authenticated users can manage their default observation
and travel preferences.

Supported preferences include:

- Default geographic location.
- Preferred transport mode.
- Maximum travel time.
- Observation experience level.
- Available astronomical equipment.

Preferences are stored in PostgreSQL and can be used
for personalized location exploration and observation planning.

## Saved Items

Authenticated users can save astronomical events, news
articles and observation locations for later use.

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/users/me/saved-events` | List saved events |
| PUT | `/api/v1/users/me/saved-events/{event_id}` | Save an event |
| DELETE | `/api/v1/users/me/saved-events/{event_id}` | Remove a saved event |
| GET | `/api/v1/users/me/saved-articles` | List saved articles |
| PUT | `/api/v1/users/me/saved-articles/{article_id}` | Save an article |
| DELETE | `/api/v1/users/me/saved-articles/{article_id}` | Remove a saved article |
| GET | `/api/v1/users/me/saved-locations` | List saved locations |
| POST | `/api/v1/users/me/saved-locations` | Save a location |
| DELETE | `/api/v1/users/me/saved-locations/{location_id}` | Remove a saved location |

### Implementation

- Saved events and articles reference existing database records.
- Saved locations store geographic coordinates, names,
  categories and external source information.
- Database constraints prevent duplicate records.
- Event and article saving operations are idempotent.
- Duplicate locations return HTTP 409 Conflict.
- All list endpoints support pagination through `limit` and `offset`.
- Users can access and modify only their own saved content.
- All endpoints require session-based authentication.
- State-changing requests require a trusted origin.
- Personal responses use the `Cache-Control: no-store` header.

### Tests

```bash
python -m pytest tests/test_saved.py -v
```

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/users/me/preferences` | Retrieve user preferences |
| PUT | `/api/v1/users/me/preferences` | Create or replace user preferences |

Authentication is required for both endpoints.

User identity is obtained from the authenticated session.
Database operations are restricted to the current user's
preferences.

PostgreSQL UPSERT ensures that each user has at most
one preferences record.

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/tourism/municipalities` | Available municipalities |
| GET | `/api/v1/tourism/years` | Available years |
| GET | `/api/v1/tourism/monthly` | Monthly overnight stays |
| GET | `/api/v1/tourism/compare` | Municipality comparison |
| GET | `/api/v1/tourism/extremes` | Busiest and quietest months |
| GET | `/api/v1/tourism/trends` | Annual tourism trends |

The core backend validates responses from the service
and handles communication errors.

Missing statistical values are preserved as null.
Incomplete annual datasets are explicitly identified.

The Astro Destination API must be running at
http://127.0.0.1:8004 by default.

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

The data synchronization settings are:

- `SPACECATALOG_BASE_URL`: SpaceCatalog REST API base URL.
- `SCHEDULER_ENABLED`: Enable or disable background synchronization.
- `EVENTS_SYNC_INTERVAL_HOURS`: Synchronization interval (default: 24).
- `NEWS_SYNC_INTERVAL_HOURS`: News synchronization interval (default: 24).
- `OBSERVATION_GRPC_ADDRESS`: Observation Conditions service address (default: `127.0.0.1:50051`).
- `OBSERVATION_GRPC_TIMEOUT_SECONDS`: gRPC request timeout (default: 30 seconds).

## Project Structure

```text
backend/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── events.py
│   │   ├── health.py
│   │   ├── news.py
│   │   └── observation_conditions.py
│   ├── clients/
│   │   ├── __init__.py
│   │   ├── news_parser.py
│   │   ├── observation_conditions.py
│   │   └── spacecatalog.py
│   ├── models/
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── astronomical_events.py
│   │   ├── auth.py
│   │   ├── news.py
│   │   └── observation_conditions.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── astronomical_events.py
│   │   ├── auth.py
│   │   └── news.py
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── dependencies.py
│   ├── main.py
│   ├── rate_limit.py
│   ├── scheduler.py
│   └── security.py
├── migrations/
│   ├── versions/
│   ├── env.py
│   ├── README
│   └── script.py.mako
├── proto/
│   ├── __init__.py
│   ├── observation_conditions_pb2.py
│   └── observation_conditions_pb2_grpc.py
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_database.py
│   ├── test_events.py
│   ├── test_health.py
│   ├── test_models.py
│   ├── test_news.py
│   ├── test_news_parser.py
│   ├── test_observation_conditions.py
│   ├── test_scheduler.py
│   ├── test_security.py
│   └── test_spacecatalog.py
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

The current test suite contains 92 tests covering:

- API endpoints and health checks.
- Application configuration and database connectivity.
- Database models and data integrity.
- Password hashing and session token generation.
- User registration, login and logout.
- Session expiration and authentication enforcement.
- Origin validation and authentication rate limiting.
- External REST API communication and response validation.
- Astronomical event synchronization and data integrity.
- Event searching, filtering and pagination.
- Background scheduling and application lifecycle management.
- News parser execution and JSON validation.
- News synchronization, searching, filtering and sorting.
- Observation Conditions gRPC integration.
- Weather request validation and error handling.
- Location comparison streaming and SSE responses.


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
- SpaceCatalog REST API integration.
- Astronomical event management and retrieval.
- Scheduled background data synchronization.
- NASA Watch the Skies web scraping integration.
- Astronomy news management and retrieval.
- Scheduled synchronization of astronomy news.
- Direct gRPC integration with Observation Conditions.
- Weather forecasts and observation suitability assessment.
- Location comparison using server-side streaming and SSE.

The authentication implementation currently supports local email and password accounts. Email verification, password recovery, external authentication providers and additional production hardening remain future extensions.

Integration of existing services and application business logic will be introduced incrementally.

## Further Documentation

- [Functional Specification](../docs/functional-specification.md)
- [System Architecture](../docs/architecture.md)
- [Data Model](../docs/data-model.md)