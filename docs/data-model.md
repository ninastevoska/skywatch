# SkyWatch – Data Model

## 1. Overview

SkyWatch uses PostgreSQL and SQLAlchemy to manage persistent application and user data. The initial data model consists of eight relational tables and supports the core functionalities of the application.

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o| user_preferences : has
    users ||--o{ saved_events : saves
    users ||--o{ saved_articles : saves
    users ||--o{ saved_locations : saves
    users ||--o{ observation_plans : creates

    astronomical_events ||--o{ saved_events : referenced_by
    astronomical_events ||--o{ observation_plans : associated_with
    news_articles ||--o{ saved_articles : referenced_by

    users {
        uuid id PK
        varchar email UK
        text password_hash
        varchar first_name
        varchar last_name
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    user_preferences {
        uuid user_id PK, FK
        varchar location_name
        float latitude
        float longitude
        varchar transport_mode
        integer max_travel_minutes
        varchar experience_level
        jsonb equipment
    }

    astronomical_events {
        uuid id PK
        varchar external_id
        varchar source
        varchar title
        varchar event_type
        text description
        timestamptz start_at
        timestamptz end_at
        jsonb event_data
        timestamptz synced_at
    }

    news_articles {
        uuid id PK
        varchar title
        text summary
        varchar source
        text source_url UK
        text image_url
        timestamptz published_at
        timestamptz synced_at
    }

    saved_events {
        uuid user_id PK, FK
        uuid event_id PK, FK
        timestamptz saved_at
    }

    saved_articles {
        uuid user_id PK, FK
        uuid article_id PK, FK
        timestamptz saved_at
    }

    saved_locations {
        uuid id PK
        uuid user_id FK
        varchar external_id
        varchar source
        varchar name
        varchar category
        float latitude
        float longitude
        timestamptz saved_at
    }

    observation_plans {
        uuid id PK
        uuid user_id FK
        uuid event_id FK
        varchar title
        varchar location_name
        float latitude
        float longitude
        timestamptz planned_start
        timestamptz planned_end
        varchar status
        jsonb weather_data
        jsonb route_data
        jsonb ai_recommendations
        text notes
        varchar google_calendar_event_id
        timestamptz created_at
        timestamptz updated_at
    }
```

## 3. Data Storage and Integrity

- UUIDs are used as internal identifiers and timezone-aware timestamps are used for temporal data.
- Astronomical events and news articles are stored persistently and refreshed periodically.
- Weather, routing, tourism and AI data are retrieved on demand. Selected results may be stored as JSONB snapshots within observation plans.
- Duplicate saved content is prevented through database constraints.
- Astronomical events are uniquely identified by the combination of `source` and `external_id`.
- Synchronization preserves existing internal identifiers and user associations.
- Observation statuses are limited to `planned`, `completed` and `cancelled`.
- Geographical coordinates and temporal intervals must be validated.
- Deleting a user removes associated personal data without affecting shared content.
- Observation plans retain their own location information independently of saved locations.

## 4. Security and Privacy

- Passwords are hashed using Argon2id and never stored in plaintext.
- Email addresses are validated and case-insensitive uniqueness is enforced.
- Authentication and resource ownership are verified when accessing personal data.
- Separate input and output schemas prevent unauthorized property modification and sensitive data exposure.
- Database queries use parameterized statements.
- Authentication and resource-intensive endpoints use appropriate rate limiting.
- API keys, credentials and authorization tokens are securely managed and excluded from version control.
- XML and JSON imports are validated, with protection against unsafe XML processing.
- Production communication uses HTTPS.
- Automated tests verify essential authentication, authorization and data protection requirements.

## 5. Future Extensions

The data model may be extended when required by additional functionality, including advanced observation history, persistent caching and Google Calendar authorization.

Detailed field constraints, indexes and authentication mechanisms will be finalized during implementation.