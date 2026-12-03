
# SkyWatch – Destination Integration

Connects Location Finder and AstroDestination Explorer using RabbitMQ for asynchronous communication. Users can explore tourism statistics for selected astronomical observation locations in Slovenia through the About Destination functionality.

## Architecture

```mermaid
flowchart TB
    UI["Browser · About Destination"]

    subgraph LF["Location Finder · FastAPI Process"]
        API["REST and SSE endpoints"]
        PUB["Request Publisher"]
        CON["Result Consumer · Background Thread"]
        CACHE["Thread-safe Result Dictionary"]

        API --> PUB
        CON --> CACHE
        CACHE --> API
    end

    subgraph RMQ["RabbitMQ"]
        EX["Topic Exchange · skywatch.events"]
        RQ["destination.requests"]
        SQ["destination.results"]

        EX -->|destination.requested| RQ
        EX -->|destination.completed| SQ
    end

    subgraph AD["AstroDestination"]
        WORKER["Destination Worker · Independent Process"]
        RES["Municipality Resolver"]
        REST["FastAPI · Tourism Statistics"]

        WORKER <--> RES
        WORKER <-->|REST / JSON| REST
    end

    GURS["GURS · GeoJSON"]
    SURS["SURS · PC-Axis"]

    UI -->|HTTP POST| API
    API -->|SSE| UI
    PUB --> EX
    RQ --> WORKER
    WORKER --> EX
    SQ --> CON

    GURS --> RES
    SURS --> REST

    classDef frontend fill:#DBEAFE,stroke:#2563EB,color:#172554;
    classDef api fill:#D1FAE5,stroke:#059669,color:#064E3B;
    classDef worker fill:#EDE9FE,stroke:#7C3AED,color:#3B0764;
    classDef broker fill:#FEF3C7,stroke:#D97706,color:#78350F;
    classDef external fill:#F1F5F9,stroke:#64748B,color:#1E293B;

    class UI frontend;
    class API,PUB,CON,CACHE api;
    class WORKER,RES,REST worker;
    class EX,RQ,SQ broker;
    class GURS,SURS external;
```

## Destination Analysis

When the user clicks About Destination, Location Finder publishes a request containing the selected location and its geographic coordinates.

The Destination Worker consumes the request, identifies the corresponding municipality using GURS geographic data and retrieves tourism statistics through the AstroDestination REST API. The result is published back to RabbitMQ.

Location Finder receives the result and delivers it to the browser using Server-Sent Events (SSE), allowing tourism statistics to appear without refreshing the page.

## RabbitMQ Communication

The integration uses a topic exchange (`skywatch.events`) and two message queues.

| Queue | Routing Key | Purpose |
|---|---|---|
| `destination.requests` | `destination.requested` | Destination requests |
| `destination.results` | `destination.completed` | Destination results |

Messages are exchanged in JSON format. Unique request IDs associate requests with their corresponding results.

The exchange and queues are durable. Messages use persistent delivery, publisher confirmations and manual consumer acknowledgements.

## Setup and Running

Requirements: Windows, Python 3.12, Docker Desktop and a configured openrouteservice API key.

Install dependencies and configure both modules:

- [Location Finder](../location-finder/README.md)
- [AstroDestination Explorer](../astro-destination/README.md)

From the `destination-integration/` directory, create the configuration file if it does not already exist:

```powershell
Copy-Item .env.example .env
```

Configure RabbitMQ credentials in `.env`, then start RabbitMQ:

```powershell
docker compose up -d
docker compose ps
```

Start the following processes in separate terminals using the configured Python environments.

**Terminal 1 – AstroDestination API** (from `astro-destination/`):

```powershell
python -m uvicorn main:app --port 8000
```

**Terminal 2 – Destination Worker** (from `astro-destination/`):

```powershell
python destination_worker.py
```

**Terminal 3 – Location Worker** (from `location-finder/backend/`):

```powershell
python -m worker.main
```

**Terminal 4 – Location Finder API** (from `location-finder/backend/`):

```powershell
python -m app.main
```

The result consumer starts automatically within the Location Finder API.

- **Application:** [http://127.0.0.1:8003](http://127.0.0.1:8003)
- **RabbitMQ Management:** [http://127.0.0.1:15672](http://127.0.0.1:15672)

## Limitations

- Tourism statistics are available only for Slovenian municipalities.
- Results are temporarily stored in memory with a five-minute retention period.
- The current implementation supports a single Location Finder API process.

## Technologies

Python, FastAPI, RabbitMQ, Pika, Docker Compose, REST, Server-Sent Events (SSE) and Shapely.
