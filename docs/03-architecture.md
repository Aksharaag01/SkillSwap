# 3. System Architecture

## Overview

SkillSwap is a **modular monolith**: one Django codebase, one PostgreSQL database, and separate processes for web, background work and scheduling. Each business area is its own Django app with its own models, services and API.

```mermaid
flowchart LR
  B[Browser<br/>React SPA] -->|HTTPS: pages, REST, uploads| N[Caddy]
  B <-->|WebSocket /ws/| N
  N -->|static files| S[Built React app]
  N -->|/api, /ws| A[Django ASGI<br/>DRF + Channels]
  A --> P[(PostgreSQL)]
  A <--> R[(Redis<br/>cache, channel layer, queue)]
  R --> W[Celery worker]
  T[Celery beat] --> R
  W --> P
  W --> M[SMTP]
```

## Layers inside each backend app

| Layer | File | Responsibility |
|---|---|---|
| HTTP / WebSocket | `api.py`, `consumers.py` | Parse input, check permissions, return output |
| Serialization | `serializers.py` | Field validation and response shape |
| Business rules | `services.py` | All writes and state transitions, in transactions |
| Data | `models.py` | Schema, constraints, indexes |
| Background | `tasks.py` | Celery tasks that call services |

REST and WebSocket code call the same service functions, so each rule exists once. For example, `messaging.services.send_message` is used by both the chat socket and the REST endpoint.

## Key decisions

| Decision | Choice | Why |
|---|---|---|
| Authentication | Server-side sessions in an HttpOnly cookie, plus CSRF tokens | The SPA and API share one origin. JavaScript cannot read the credential, sessions can be revoked at once, and WebSockets authenticate with the same cookie. JWTs in browser storage would be weaker |
| Matching | Precomputed `Match` rows for learning matches, live scoring for project teams and opportunities | Learning matches need filtering, ranking and pagination over many students. Team matching works on a small filtered set |
| Match freshness | A profile change sets a `matches_stale` flag and queues a refresh. Reading a stale list refreshes it first | Results are right even if the worker is down |
| Real-time | One WebSocket per browser, one channel group per user | Chat and notifications share a connection |
| Primary keys | UUID | IDs in URLs cannot be guessed or counted |
| Reputation | Cached on the profile, always recomputed from source records by one function | Ranking needs an indexed column. The breakdown is computed when it is read |
| Microservices | None | One team, one database, and no part with a separate scaling need |

## Request example: accepting a collaboration request

```mermaid
sequenceDiagram
  participant B as Recipient
  participant API
  participant DB as PostgreSQL
  participant Q as Redis
  participant A as Sender
  B->>API: POST /requests/{id}/accept/
  API->>DB: lock row, check recipient and PENDING
  API->>DB: ACCEPTED, conversation, notification (one transaction)
  DB-->>API: commit
  API->>Q: publish to sender's group, queue email
  Q-->>A: notification over WebSocket
  API-->>B: 200
```

Notifications and emails are sent only after the transaction commits, so a rolled-back change never notifies anyone.

## Scaling path

1. Add web and worker containers. They hold no local state.
2. Move media to S3-compatible storage through Django's storage setting.
3. Add a PostgreSQL read replica for analytics.
4. Split out matching only if its load ever justifies it. Its code depends on other apps through a small service interface.

## Prepared for later versions

- **College portal:** `COLLEGE_ADMIN` role, `InstitutionAdmin` membership, and campus scoping on the verification queue.
- **Company portal:** `COMPANY` role, `Company` and `Opportunity` models. Portfolios already expose evidence-based skill labels.
- **AI recommendations:** the scoring interface returns a score and reasons. A model can replace the formula behind it.
- **Mobile apps:** the versioned REST API (`/api/v1/`) and socket protocol are client-independent. A token login would be added for native clients.
