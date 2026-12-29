# SkyWatch – System Architecture

## 1. Architectural Overview

SkyWatch follows a modular, service-oriented architecture consisting of a central application backend, a unified frontend, a relational database and specialized integration components.

The architecture builds upon the existing components developed throughout the course. Their business logic and integration mechanisms are reused wherever appropriate, while unnecessary complexity and duplication are avoided.

The central backend coordinates application functionality, manages persistent data and provides a unified interface for communication between the frontend and the underlying services.

## 2. Technology Stack

The application is based on the following technologies:

- **Frontend:** React, TypeScript, Vite and Leaflet.
- **Backend:** Python, FastAPI and Pydantic.
- **Database:** PostgreSQL and SQLAlchemy.
- **Integration:** REST, gRPC, Windows Named Pipes, RabbitMQ and Server-Sent Events (SSE).
- **Data formats:** XML, JSON, GeoJSON, PC-Axis and Protocol Buffers.
- **Web scraping:** Node.js and Puppeteer.
- **Artificial intelligence:** OpenRouter API.
- **Infrastructure:** Docker Compose and native Windows processes where required.

## 3. Application Components

### 3.1. Frontend

The frontend provides a unified and interactive user experience across all SkyWatch functionalities.

It communicates with the central backend through REST APIs and uses SSE where asynchronous or streamed results are required. The existing standalone user interfaces are replaced by a single application.

### 3.2. Core Backend

The central backend is responsible for:

- User authentication, profiles and preferences.
- Management of astronomical events and news.
- Coordination of observation planning and location exploration.
- Integration with existing services and external APIs.
- Management of saved content and observation plans.
- XML and JSON export of observation plans.
- Google Calendar integration.
- Coordination of data synchronization and refresh operations.

The backend is organized into modules with clearly defined responsibilities.

### 3.3. Database

PostgreSQL provides persistent storage for application and user data, including astronomical events, news articles, user accounts, preferences, saved content and observation plans.

External data is stored when persistence improves availability, performance or usability. Time-sensitive information, such as weather forecasts and routing results, is retrieved on demand or temporarily cached.

### 3.4. Existing Integration Components

The existing components are incorporated into the final application as follows:

- **Data Model:** serialization logic adapted to support XML and JSON export of observation plans.
- **News Parser:** reused for automated collection of NASA news, with database integration and periodic execution.
- **AstroDestination:** retained for processing tourism statistics and geographical municipality data.
- **Observation Conditions:** retained as a gRPC service for weather forecasts, condition evaluation and location comparison.
- **Location Finder:** retained for reachable area calculation, candidate location discovery and routing, preserving its Named Pipes communication mechanism.
- **LLM Observation Planner:** adapted to generate recommendations using astronomical data, user preferences and verified results from other services.
- **Destination Integration:** retained for asynchronous communication between Location Finder and AstroDestination through RabbitMQ.

Existing implementations may be refactored where necessary without compromising their required integration mechanisms.

## 4. Integration Architecture

The central backend acts as the main entry point for the frontend and coordinates communication with specialized services.

REST is used for communication with external APIs and existing REST-based components. The Observation Conditions service is accessed through gRPC, while Location Finder retains its internal Named Pipes communication between the API and worker processes.

The existing RabbitMQ integration supports asynchronous retrieval of tourism information for selected observation locations. SSE is used to deliver asynchronous results and streamed data to the frontend.

XML and JSON support structured data exchange, while Protocol Buffers define the communication contract of the gRPC service.

The architecture preserves the integration technologies developed during the course without introducing unnecessary additional services.

## 5. External Data Sources

SkyWatch integrates the following external data sources and services:

- **SpaceCatalog:** astronomical events and observation-related data.
- **Open-Meteo:** weather forecasts.
- **NASA Watch the Skies:** astronomical news collected through web scraping.
- **SURS:** tourism statistics in PC-Axis format.
- **GURS:** geographical municipality boundaries.
- **openrouteservice:** reachable areas, travel distances and routes.
- **openpoiservice:** candidate observation locations.
- **OpenRouter:** AI-generated recommendations.
- **Google Calendar:** calendar events and reminders.

## 6. Data Freshness and Reliability

Astronomical events, news and tourism statistics are refreshed periodically. Weather forecasts, location searches, routing information and AI recommendations are retrieved on demand.

Where appropriate, previously retrieved data is retained to reduce unnecessary external requests and maintain application functionality when an external service is temporarily unavailable.

External requests must include appropriate validation, timeout handling and error management. Failures in individual integrations should not prevent unrelated application functionalities from operating.

## 7. Deployment

The application is initially designed for local deployment in a Windows environment.

Docker Compose is used for supporting infrastructure, including PostgreSQL and RabbitMQ. Components that depend on Windows Named Pipes run as native Windows processes.

Existing services remain independently executable and testable.

## 8. Open Architectural Decisions

The architecture may be adjusted during implementation based on technical requirements and course feedback.

The following aspects remain subject to further verification:

- The exact astronomical visibility capabilities of SpaceCatalog.
- The requirement to integrate SOAP and any additional technologies introduced during the course.
- The acceptance of internal service communication mechanisms as part of the final project requirements.
- Detailed database schemas, API contracts and data refresh intervals.

Development prioritizes a functional, maintainable and coherent application, with additional architectural complexity introduced only when justified by actual requirements.