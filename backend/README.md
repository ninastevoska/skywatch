# SkyWatch Core Backend

The central application backend of SkyWatch, responsible for coordinating integration services, managing application data and providing a unified REST API for the frontend.

## Technology Stack

- Python 3.12 and FastAPI
- Pydantic and Pydantic Settings
- PostgreSQL 17, SQLAlchemy and Psycopg
- Alembic database migrations
- APScheduler
- HTTPX
- gRPC and Protocol Buffers
- Server-Sent Events (SSE)
- XML and JSON serialization
- Docker Compose
- Pytest

## Quick Start

### Prerequisites

- Python 3.12
- Docker Desktop with Docker Compose
- Node.js and npm

### Installation

Run the following commands from the repository root using PowerShell:

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

npm ci --prefix ../parser
```

Create the local configuration file:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Set a secure `POSTGRES_PASSWORD` in `.env` before initializing the database for the first time.

### Database Initialization

Make sure Docker Desktop is running.

```powershell
docker compose up -d --wait

python -m alembic upgrade head
```

### Start the Backend

From the `backend/` directory, with the virtual environment activated:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend is available at http://127.0.0.1:8000.

### Integration Services

Start the required integration services in separate terminals according to their respective documentation.

- `observation-conditions/` — gRPC server at `127.0.0.1:50051`.
- `location-finder/` — REST API at `127.0.0.1:8003` and Windows Named Pipes worker.
- `astro-destination/` — REST API at `127.0.0.1:8004` and destination analysis worker.
- `destination-integration/` — RabbitMQ message broker.
- `llm-observation-planner/` — REST API at `127.0.0.1:8005`.

Individual features require their corresponding services to be available. The core backend does not start these services automatically.

## API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI specification: http://127.0.0.1:8000/openapi.json
- Application health: http://127.0.0.1:8000/api/v1/health
- Database health: http://127.0.0.1:8000/api/v1/health/database

All application endpoints use the `/api/v1` prefix.

## Authentication and Security

SkyWatch uses server-side authentication sessions stored in PostgreSQL.

- Passwords are hashed using Argon2id.
- Session tokens are generated using Python's `secrets` module.
- Only SHA-256 hashes of session tokens are stored in the database.
- Session tokens are delivered through HttpOnly cookies.
- Sessions support absolute expiration, inactivity timeout and revocation.
- State-changing authenticated requests require a trusted origin.
- Registration and login requests are rate-limited.
- Personal data is restricted to the authenticated user.

Endpoints:

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/logout`

## Astronomical Events

Astronomical events are retrieved from the SpaceCatalog REST API and synchronized with PostgreSQL.

The synchronization covers the current and following calendar year. Existing records are updated without creating duplicates or changing internal identifiers. Previously stored historical events are preserved.

The API supports date range filtering, event type filtering, text search and pagination.

Endpoints:

- `GET /api/v1/events`
- `GET /api/v1/events/{event_id}`

## Astronomy News

Astronomy news is collected from NASA Watch the Skies using the existing Node.js and Puppeteer web scraper.

The Python backend executes the scraper through the `subprocess` module, validates the generated JSON using Pydantic and synchronizes articles with PostgreSQL.

Articles are uniquely identified by their original URLs. The API supports date range filtering, text search, sorting and pagination.

Endpoints:

- `GET /api/v1/news`
- `GET /api/v1/news/{article_id}`

## Background Synchronization

APScheduler manages automatic synchronization of astronomical events and astronomy news.

- Astronomical events are synchronized every 24 hours by default.
- Astronomy news is synchronized every 24 hours by default.
- Synchronization preserves previously stored data if an external source becomes unavailable.
- The scheduler starts and stops with the FastAPI application.
- Initial synchronization runs in the background.
- Scheduling is designed for single-process execution and is disabled during automated testing.

## Observation Conditions

The backend communicates with the Observation Conditions service using gRPC and Protocol Buffers.

The service integrates Open-Meteo and provides:

- Hourly weather forecasts.
- Weather suitability assessments.
- Recommended observation windows.
- Weather-based comparison of observation locations.

Location comparison uses gRPC server-side streaming. The core backend forwards results to the frontend using Server-Sent Events (SSE).

Weather data is retrieved on demand and is not periodically synchronized with PostgreSQL.

The current assessment considers weather conditions only. Astronomical visibility and light pollution are not included.

Endpoints:

- `POST /api/v1/observation-conditions/forecast`
- `POST /api/v1/observation-conditions/evaluate`
- `POST /api/v1/observation-conditions/windows`
- `POST /api/v1/observation-conditions/compare/stream`

The shared Protocol Buffers definition is located at `observation-conditions/proto/observation_conditions.proto`.

Weather forecast, observation window and location comparison
intervals must be aligned to full UTC hours.

Individual weather assessments use the beginning of the
corresponding UTC forecast hour. Observation plans and AI
guides retain the user's original observation time.

## Astronomical Observability

The backend integrates the SpaceCatalog Ephemeris API to retrieve
astronomical observability data for a selected location and time.

The integration supports:

- The Sun, the Moon and seven planets.
- Targets defined by equatorial coordinates (RA and DEC).
- Altitude, azimuth and sky conditions over a 24-hour period.
- Rise, set and transit times.
- Astronomical observation windows and optimal observation time.

Endpoint:

- `GET /api/v1/astronomy/ephemeris`

Astronomical observability and weather suitability are evaluated
separately. Target observability does not necessarily indicate
the visibility of an entire astronomical event.
Night-time observation windows are not applicable to the Sun.

## Location Explorer

The core backend integrates with the Location Finder service through REST. Internally, the Location Finder API communicates with its worker through Windows Named Pipes.

The service integrates Open-Meteo Geocoding, OpenRouteService and OpenPoiService.

Supported functionality includes:

- Geographic location search.
- Discovery of reachable observation locations.
- GeoJSON isochrones representing reachable areas.
- Travel distance and duration estimation.
- Navigation route calculation.

Location data is retrieved on demand. Weather suitability is evaluated separately through the Observation Conditions service.

Endpoints:

- `GET /api/v1/locations/search`
- `POST /api/v1/locations/discover`
- `POST /api/v1/locations/route`

## Tourism Analytics

The core backend integrates with the Astro Destination service through REST.

Tourism statistics for Slovenian municipalities are obtained from the Statistical Office of the Republic of Slovenia (SURS) in PC-Axis format.

The Astro Destination service downloads, processes and refreshes the dataset every seven days by default.

Supported functionality includes:

- Available municipalities and years.
- Monthly overnight stays.
- Municipality comparisons.
- Most and least visited months.
- Annual tourism trends.

Missing statistical values are preserved as null, and incomplete annual datasets are explicitly identified.

Endpoints:

- `GET /api/v1/tourism/municipalities`
- `GET /api/v1/tourism/years`
- `GET /api/v1/tourism/monthly`
- `GET /api/v1/tourism/compare`
- `GET /api/v1/tourism/extremes`
- `GET /api/v1/tourism/trends`

## Asynchronous Destination Analysis

Destination analysis combines geographic coordinates with municipal tourism statistics through asynchronous communication.

The core backend submits requests to the Location Finder REST API. Requests are then published through RabbitMQ and processed by the Astro Destination worker.

The worker identifies the Slovenian municipality, retrieves tourism statistics and publishes the result.

Results are associated with a unique request ID and delivered to the frontend through Server-Sent Events.

Endpoints:

- `POST /api/v1/destinations`
- `GET /api/v1/destinations/{request_id}/stream`

The initial request returns HTTP 202 Accepted. Tourism statistics are currently available only for Slovenian municipalities.

## User Preferences

Authenticated users can manage their default observation and travel preferences.

Supported preferences include:

- Default geographic location.
- Preferred transport mode and maximum travel time.
- Observation experience level.
- Available astronomical equipment.

Preferences are stored in PostgreSQL. Each user has at most one preferences record.

Endpoints:

- `GET /api/v1/users/me/preferences`
- `PUT /api/v1/users/me/preferences`

## Saved Items

Authenticated users can save astronomical events, news articles and observation locations.

Saved events and articles reference existing database records. Saved locations contain geographic coordinates and location metadata.

Database constraints prevent duplicate records. Saving events and articles is idempotent, while duplicate locations return HTTP 409 Conflict.

List endpoints support pagination, and users can access only their own saved content.

Endpoints:

- `GET /api/v1/users/me/saved-events`
- `PUT /api/v1/users/me/saved-events/{event_id}`
- `DELETE /api/v1/users/me/saved-events/{event_id}`

- `GET /api/v1/users/me/saved-articles`
- `PUT /api/v1/users/me/saved-articles/{article_id}`
- `DELETE /api/v1/users/me/saved-articles/{article_id}`

- `GET /api/v1/users/me/saved-locations`
- `POST /api/v1/users/me/saved-locations`
- `DELETE /api/v1/users/me/saved-locations/{location_id}`

## Observation Plans

Authenticated users can create, retrieve, update and delete personalized observation plans.

Each plan includes:

- A reference to an astronomical event.
- Observation location and geographic coordinates.
- Planned start and end times.
- Status: planned, completed or cancelled.
- Optional personal notes.

Plans are stored in PostgreSQL and are independent of saved locations. Timezone-aware timestamps are required.

Creating a plan does not depend on weather forecasts, routing information or AI recommendations.

The API supports status filtering and pagination. Users can access and modify only their own plans.

Endpoints:

- `POST /api/v1/plans`
- `GET /api/v1/plans`
- `GET /api/v1/plans/{plan_id}`
- `PUT /api/v1/plans/{plan_id}`
- `DELETE /api/v1/plans/{plan_id}`

## AI Recommendations

The core backend integrates with the LLM Observation Planner service through REST.

The integration provides:

- Astronomical event explanations.
- Personalized equipment recommendations.
- Contextual observation guides.

Prompts are dynamically constructed using astronomical event data, user preferences and observation context.

Observation guides may include weather assessments retrieved from the Observation Conditions service. Guides can also be generated when weather data is unavailable.

The LLM service communicates with OpenRouter. Structured JSON responses are validated using Pydantic.

All AI endpoints require authentication and a trusted origin. The OpenRouter API key remains within the LLM service.

Endpoints:

- `POST /api/v1/ai/facts`
- `POST /api/v1/ai/equipment`
- `POST /api/v1/ai/guide`

## Data Export

Authenticated users can export their observation plans in XML or JSON format.

Endpoint:

- `GET /api/v1/data/plans/export`

Query parameters:

- `format`: `json` (default) or `xml`.
- `plan_id`: Optional UUID of an individual observation plan. If omitted, all plans belonging to the authenticated user are exported.

The versioned export document contains astronomical event information, observation locations, planned time ranges, statuses and notes.

A single document supports up to 500 plans.

JSON serialization uses Pydantic. XML serialization uses Python's standard `xml.etree.ElementTree` library.

Documents are returned as downloadable files. Users can export only their own observation plans.

The application supports export only. Importing external XML or JSON documents is not supported.

## Database

PostgreSQL runs in a Docker container with persistent storage provided by a Docker volume.

SQLAlchemy manages database models and data access. Alembic manages database schema migrations.

Useful commands from the `backend/` directory:

```powershell
docker compose ps

python -m alembic current

python -m alembic check
```

To stop PostgreSQL without removing its persistent data:

```powershell
docker compose stop
```

## Configuration

Application settings are loaded and validated using Pydantic Settings.

The `.env.example` file provides the configuration template. The actual `.env` file contains local settings and credentials and must not be committed to version control.

Configuration includes:

- Application environment and API settings.
- Database connection settings.
- CORS and trusted origins.
- Authentication and session settings.
- Background synchronization intervals.
- External API and integration service addresses.
- Integration communication timeouts.

Default authentication settings:

- Session cookie: `skywatch_session`.
- Maximum session lifetime: 24 hours.
- Session inactivity timeout: 1 hour.

During frontend development, use consistent hostnames and configure `BACKEND_ORIGIN` and `CORS_ORIGINS` to match the application origins.

Production deployments require HTTPS, disabled debug mode and explicitly configured trusted origins.

The current in-memory authentication rate limiter and background scheduler are intended for single-process execution.

## Project Structure

```text
backend/
├── app/
│   ├── api/              # REST endpoints
│   ├── clients/          # External service communication
│   ├── models/           # SQLAlchemy database models
│   ├── schemas/          # Pydantic validation schemas
│   ├── services/         # Application business logic
│   ├── config.py         # Application settings
│   ├── database.py       # Database connection and sessions
│   ├── dependencies.py   # Reusable FastAPI dependencies
│   ├── main.py           # FastAPI application
│   ├── rate_limit.py     # Authentication rate limiting
│   ├── scheduler.py      # Background synchronization
│   └── security.py       # Password and session token security
├── migrations/           # Alembic migrations
├── proto/                # Generated Protocol Buffers modules
├── tests/                # Automated tests
├── alembic.ini
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── README.md
```

## Testing

Run the automated tests from the `backend/` directory with the virtual environment activated, PostgreSQL running and database migrations applied:

```powershell
python -m pytest tests/ -v
```

To run an individual test module:

```powershell
python -m pytest tests/test_data_exchange.py -v
```

The test suite covers:

- Application configuration and database connectivity.
- Database models and data integrity.
- Authentication, session security and origin validation.
- Astronomical event and news synchronization.
- Background scheduling.
- REST and gRPC service integrations.
- Asynchronous destination analysis and SSE streaming.
- User preferences and saved items.
- Observation plan management.
- AI recommendations.
- XML and JSON document export.
- Input validation, error handling and user data isolation.

Database tests use transaction rollback to prevent test data from being permanently stored. Background synchronization is disabled during testing.

Tests must not be executed against a production database.

Latest verified result: 176 passed.

## Current Limitations

- Authentication currently supports local email and password accounts.
- Email verification, password recovery and external authentication providers are not implemented.
- Weather suitability does not include astronomical visibility or light pollution.
- Tourism analytics are limited to Slovenian municipalities.
- AI recommendations are advisory and depend on the availability of the LLM service.
- External XML and JSON document import is not supported.
- Additional production deployment hardening is required.

## Further Documentation

- [Functional Specification](../docs/functional-specification.md)
- [System Architecture](../docs/architecture.md)
- [Data Model](../docs/data-model.md)