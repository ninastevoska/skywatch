# SkyWatch – Location Finder

Location Finder discovers reachable outdoor locations for potential astronomical observation. It combines geocoding, points of interest and route planning with an interactive map.

The main focus of this module is **interprocess communication (IPC) using Windows Named Pipes** between a FastAPI application and an independent Location Worker.

The module also integrates with AstroDestination Explorer using RabbitMQ for asynchronous destination analysis and Server-Sent Events (SSE) for delivering tourism statistics to the browser.

## Setup and Running

Requirements: Windows, Python 3.12 and an openrouteservice API key with access to the routing and POI services.

From the `location-finder/` directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

Set `ORS_API_KEY` in `.env`. The remaining settings have defaults in `.env.example`. Do not commit `.env`.

**Terminal 1 – Location Worker** (from `location-finder/`):

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
python -m worker.main
```

**Terminal 2 – FastAPI application** (from `location-finder/`):

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
python -m app.main
```

Open [http://127.0.0.1:8003](http://127.0.0.1:8003) in a browser. Interactive API documentation is available at [/docs](http://127.0.0.1:8003/docs).

The About Destination functionality additionally requires RabbitMQ, the AstroDestination API and the Destination Worker.

The RabbitMQ result consumer starts automatically within the FastAPI application as a background thread.

[View Destination Integration setup instructions](../destination-integration/README.md)

## Architecture

```mermaid
flowchart TB
    UI["Browser · Leaflet map"]

    subgraph API["Process 1 · FastAPI Application"]
        direction TB
        HTTP["REST endpoints"]
        CLIENT["Named Pipe Client"]
        HTTP <--> CLIENT
    end

    PIPE["WINDOWS NAMED PIPE<br/>skywatch_location_finder"]

    subgraph WORKER["Process 2 · Location Worker"]
        direction TB
        SERVER["Named Pipe Server"]
        SERVICES["Discovery and Routing Services"]
        SERVER <--> SERVICES
    end

    GEO["Open-Meteo<br/>Geocoding"]
    ORS["openrouteservice<br/>Isochrones · Matrix · Directions"]
    OPS["openpoiservice<br/>Points of interest"]

    UI <-->|HTTP / JSON| HTTP
    CLIENT <==>|Request / Response| PIPE
    PIPE <==>|Request / Response| SERVER
    HTTP <-->|HTTPS| GEO
    SERVICES <-->|HTTPS| ORS
    SERVICES <-->|HTTPS| OPS

    classDef frontend fill:#DBEAFE,stroke:#2563EB,color:#172554;
    classDef api fill:#D1FAE5,stroke:#059669,color:#064E3B;
    classDef worker fill:#EDE9FE,stroke:#7C3AED,color:#3B0764;
    classDef pipe fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:4px;
    classDef external fill:#F1F5F9,stroke:#64748B,color:#1E293B;
    class UI frontend;
    class HTTP,CLIENT api;
    class SERVER,SERVICES worker;
    class PIPE pipe;
    class GEO,ORS,OPS external;
    style API fill:#ECFDF5,stroke:#059669,color:#064E3B
    style WORKER fill:#F5F3FF,stroke:#7C3AED,color:#3B0764
```

The FastAPI process handles HTTP requests and geocoding. The independent worker handles location discovery and routing. All worker operations are exchanged through the named pipe; no HTTP server is required in the worker.

Destination analysis uses a separate asynchronous communication workflow based on RabbitMQ. This integration operates independently of the Named Pipes communication used for location discovery and routing.

[View Destination Integration architecture](../destination-integration/README.md)

## Named Pipes and Communication Protocol

The application uses a local, duplex Windows named pipe (`\\.\pipe\skywatch_location_finder`) implemented with `pywin32` and overlapped I/O.

- UTF-8 JSON messages with a 4-byte, big-endian length header.
- Pydantic validation, protocol version and matching request IDs.
- Supported operations: `ping`, `find_locations`, `get_route`.
- Connection retries, response deadlines and structured error responses.
- Client acknowledgement after receiving a complete response.
- Cancellation of pending I/O and cleanup of Windows handles on failure.
- Blocking pipe operations run in a background thread to keep the FastAPI event loop responsive.

## Location Discovery

1. Select an origin, transport mode and travel time or distance limit.
2. Calculate a reachable area (isochrone) with openrouteservice.
3. Search for POIs within the area using openpoiservice, splitting large areas when necessary.
4. Deduplicate candidates and filter by geometry and network travel range.
5. Sort by travel time or distance and display results on the map.
6. Request a navigation route to a selected candidate.

Supported POI categories: viewpoints, peaks, saddles, parks and campsites. Transport modes: driving, cycling and walking.

## Destination Analysis

The About Destination functionality provides tourism insights for selected observation locations in Slovenia.

1. Select a candidate location and click **About Destination**.
2. Publish a destination request to RabbitMQ and return a unique request ID.
3. Establish an SSE connection to receive the result.
4. Receive the processed tourism statistics through the background result consumer.
5. Display monthly overnight stays, busiest and quietest months, and annual tourism trends without refreshing the page.

Results are temporarily stored in a thread-safe in-memory dictionary with a retention period of five minutes. The SSE endpoint waits for a result for up to 60 seconds.

Locations outside Slovenia remain available for discovery and routing, but destination tourism statistics are not supported.


## Project Structure

```text
location-finder/
├── .env.example
├── .gitignore
├── README.md
│
├── backend/
│   ├── requirements.txt
│   │
│   ├── app/                         # FastAPI process
│   │   ├── api/
│   │   │   ├── health.py
│   │   │   ├── locations.py
│   │   │   ├── discovery.py
│   │   │   ├── routes.py
│   │   │   └── destinations.py      # Destination REST and SSE endpoints
│   │   ├── clients/
│   │   │   └── geocoding.py
│   │   ├── pipes/
│   │   │   └── client.py            # Named Pipe client
│   │   ├── destination_messaging.py # RabbitMQ publisher and result consumer
│   │   ├── config.py
│   │   └── main.py
│   │
│   ├── worker/                      # Independent worker process
│   │   ├── clients/
│   │   │   ├── openrouteservice.py
│   │   │   └── openpoiservice.py
│   │   ├── pipes/
│   │   │   └── server.py            # Named Pipe server
│   │   ├── services/
│   │   │   ├── candidates.py        # POI processing and filtering
│   │   │   ├── discovery.py         # Location discovery workflow
│   │   │   ├── geometry.py
│   │   │   └── routing.py
│   │   ├── config.py
│   │   └── main.py
│   │
│   ├── shared/                      # Shared by both processes
│   │   ├── models/
│   │   │   ├── location.py
│   │   │   ├── messages.py          # Named Pipe message models
│   │   │   ├── requests.py
│   │   │   └── responses.py
│   │   ├── config.py
│   │   ├── constants.py
│   │   ├── errors.py
│   │   └── protocol.py             # Message framing and serialization
│   │
│   └── tests/
│       ├── conftest.py              # Isolated test environment
│       ├── test_api.py
│       ├── test_candidates.py
│       ├── test_destinations.py
│       ├── test_geometry.py
│       ├── test_pipes.py
│       └── test_protocol.py
│
└── frontend/
    ├── css/
    ├── js/
    │   ├── api.js
    │   ├── app.js                   # Application state and coordination
    │   ├── destination.js           # Destination insights and SSE handling
    │   ├── map.js
    │   └── ui.js
    └── index.html
```


## API Endpoints

### REST

- `GET /api/health` – API and worker availability.
- `GET /api/locations?name=Maribor` – geocoding search.
- `POST /api/discover` – reachable candidate locations.
- `POST /api/route` – navigation route to a selected destination.
- `POST /api/destinations` – submit an asynchronous destination request and return a unique request ID (HTTP 202).

### Server-Sent Events (SSE)

- `GET /api/destinations/{request_id}/stream` – deliver the destination analysis result when available.


## Testing

**65 tests passed** across the protocol, geometry, candidate processing, Named Pipes, REST API, RabbitMQ messaging and SSE test suites.

Run all automated tests from `location-finder/backend/`:

```powershell
python -m pytest tests/ -v
```

The tests use isolated Named Pipes and automatically manage test worker processes. REST API tests use FastAPI TestClient, eliminating the need to manually start the application.

Named Pipe tests cover normal communication, repeated requests, delayed worker startup, connection and active I/O timeouts, and recovery after timeouts or worker restarts.

Destination integration tests cover message publishing, result processing, result expiration, input validation, RabbitMQ unavailability and SSE delivery.

All 65 tests were successfully executed with the application both running and stopped. External geographic API integration tests require an internet connection and a valid openrouteservice API key.


## Technologies

Python, FastAPI, Pydantic, httpx, pywin32, Shapely, PyProj, RabbitMQ, Pika, Server-Sent Events (SSE), pytest, HTML, CSS, JavaScript and Leaflet.

