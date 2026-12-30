# SkyWatch – Data Model

## 1. Overview

SkyWatch uses PostgreSQL and SQLAlchemy to manage persistent application and user data. The current data model consists of nine relational tables and supports the core functionalities of the application, including server-side user authentication. Database schema changes are managed using Alembic.

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o| user_preferences : has
    users ||--o{ saved_events : saves
    users ||--o{ saved_articles : saves
    users ||--o{ saved_locations : saves
    users ||--o{ observation_plans : creates
    users ||--o{ user_sessions : has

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

    user_sessions {
        uuid id PK
        uuid user_id FK
        varchar token_hash UK
        timestamptz created_at
        timestamptz last_activity_at
        timestamptz expires_at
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
        text notes
        varchar google_calendar_event_id
        timestamptz created_at
        timestamptz updated_at
    }
```

## 3. Data Storage and Integrity

- UUIDs are used as internal identifiers and timezone-aware timestamps are used for temporal data.
- Astronomical events and news articles are stored persistently and refreshed periodically.
- Weather, routing, tourism, astronomical observability and AI recommendations are retrieved on demand and are not stored within observation plans.
- Duplicate saved content is prevented through database constraints.
- Astronomical events are uniquely identified by the combination of `source` and `external_id`.
- Synchronization preserves existing internal identifiers and user associations.
- Observation statuses are limited to `planned`, `completed` and `cancelled`.
- Geographical coordinates and temporal intervals are validated.
- Observation plans retain their own location information independently of saved locations.
- Deleting a user removes associated personal data and authentication sessions without affecting shared content.
- Users may have multiple independent authentication sessions.
- Session expiration must occur after the session creation time.
- Observation plans can be exported in XML and JSON formats.
- The optional `google_calendar_event_id` field is reserved for future Google Calendar integration.

## 4. Security and Privacy

- Passwords are hashed using Argon2id with automatically generated salts and are never stored in plaintext.
- Email addresses are validated and case-insensitive uniqueness is enforced.
- Authentication uses server-side sessions stored in PostgreSQL.
- Session tokens are generated using Python's `secrets` module, and only their SHA-256 hashes are stored in the database.
- Session tokens are delivered through HttpOnly cookies with SameSite protection and the Secure attribute enabled in production.
- Sessions have a configurable absolute expiration and inactivity timeout, defaulting to 24 hours and 1 hour respectively.
- Logout revokes the associated session and removes its cookie.
- State-changing authenticated requests are protected through origin validation.
- Login and registration requests are rate limited using in-memory counters.
- Separate input and output schemas restrict exposed user data.
- Resource ownership checks restrict access to personal preferences, saved items and observation plans.
- XML and JSON exports include only observation plans belonging to the authenticated user.
- XML export validates characters to prevent the generation of invalid XML documents.
- Database queries use parameterized statements.
- API keys, credentials and authorization tokens must be excluded from version control.
- Production communication must use HTTPS.
- Automated tests verify essential authentication, authorization and data integrity requirements.

## 5. Future Extensions

The data model may be extended to support external authentication providers, Google Calendar integration, advanced observation history and persistent caching.

Google authentication may be introduced through a dedicated user identities table while retaining the existing server-side session mechanism.