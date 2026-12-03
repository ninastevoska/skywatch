# SkyWatch

SkyWatch is an astronomy-focused project designed to help users plan sky observations by integrating astronomical events, observation locations, weather information, and destination insights.

The project is developed through independent, reusable modules that can be integrated into a unified application using different communication technologies.


## Project Structure

```text
skywatch/
├── astro-destination/         # Tourism statistics and destination insights
├── backend/
├── data-model/                # XML and JSON data processing
├── destination-integration/   # RabbitMQ-based destination integration
├── docs/
├── frontend/
├── llm-observation-planner/   # AI-powered astronomical observation planner
├── location-finder/           # Named Pipes-based location discovery and routing
├── observation-conditions/    # gRPC-based weather assessment
├── parser/                    # NASA astronomy news scraper
└── README.md
```

## Modules

### Data Model

Processes and manages structured astronomical data using XML and JSON.

[View Data Model README](data-model/README.md)

### News Parser

Collects astronomy-related news from NASA through web scraping, validation, and JSON export.

[View Parser README](parser/README.md)

### AstroDestination Explorer

Analyzes official Slovenian tourism statistics using dynamically retrieved PC-Axis data. Provides interactive charts, municipality comparisons, and tourism trends to support astronomy trip planning.

[View AstroDestination README](astro-destination/README.md)

### LLM Observation Planner

Integrates astronomical events from SpaceCatalog with AI-powered recommendations generated through OpenRouter. Provides personalized observation locations, equipment suggestions, observation plans, and astronomical facts using dynamically constructed prompts and structured JSON responses validated with Pydantic.

[View LLM Observation Planner README](llm-observation-planner/README.md)


### Observation Conditions

Provides hourly weather forecasts, observation suitability scores, recommended observation windows, and location comparisons using gRPC and Open-Meteo.

[View Observation Conditions README](observation-conditions/README.md)

### Location Finder

Discovers reachable candidate locations for astronomical observation based on transport mode, travel time, distance, and location categories. Integrates Open-Meteo, openrouteservice, and openpoiservice, using Windows Named Pipes for communication between the FastAPI application and an independent location worker.

Provides destination tourism insights through asynchronous integration with AstroDestination Explorer using RabbitMQ and Server-Sent Events (SSE).

[View Location Finder README](location-finder/README.md)

### Destination Integration

Connects Location Finder and AstroDestination Explorer through RabbitMQ. Enables asynchronous destination analysis, automatic municipality identification based on geographic coordinates, and real-time delivery of tourism statistics to the user interface using Server-Sent Events (SSE).

[View Destination Integration README](destination-integration/README.md)
