# System design

The core API owns identity, listings, claims, messages and durable state. The FastAPI inference/ranking service is private; it never accepts customer credentials. A PostgreSQL outbox records jobs in the same transaction as a listing revision. The worker invokes a service-authenticated endpoint, which claims a lease, performs inference outside the database transaction, then checks the listing revision before saving. RabbitMQ is at-least-once; duplicate jobs are expected. In local direct mode the scheduler processes pending jobs without a broker. Redis rate limiting is enabled via environment, otherwise a process-local bounded limiter is used.

```mermaid
flowchart LR
 PWA[React PWA] --> N[Nginx / TLS proxy]
 N --> API[Spring Boot core API]
 API --> DB[(PostgreSQL)]
 API --> Redis[(Redis limiter)]
 API --> AI[FastAPI encoder and ranker]
 AI --> S3[(MinIO or S3)]
 API --> MQ[RabbitMQ persisted queue]
 MQ --> W[Python worker]
 W --> API
 API --> M[Prometheus]
 M --> G[Grafana]
```

```mermaid
flowchart TD
 A[Validate and decode JPEG/PNG] --> B[Resize and re-encode: remove EXIF]
 B --> S[Private object storage]
 S --> T[Image metadata and revision + outbox transaction]
 T --> Q[Publish job / retry]
 Q --> E[Encode text and all images]
 E --> V[Persist model-versioned vectors]
 V --> R[Retrieve filtered candidates]
 R --> K[Rank and deduplicate top K]
 K --> N[Persist match + notification]
```

```mermaid
sequenceDiagram
 participant F as Finder
 participant API
 participant DB
 F->>API: Approve claim
 API->>DB: Verify participant; lock listing row
 DB-->>API: Current claim status and winner
 API->>DB: Approve one and reject pending alternatives
 API->>DB: Persist notification and audit, commit
 API-->>F: Approved
```

```mermaid
flowchart LR
 E[Claim/message/match event] --> T[Same transaction inserts notification]
 T --> U[Unique user + event key]
 U --> P[Poll unread and history]
 U --> W[WebSocket generic sync for messages]
```

Trade-offs: one core instance and one worker initially; row-level claim locking also protects concurrent instances, but global inference concurrency and race-safe match revision handling need further validation before horizontal scaling. A job ID, listing revision and unique constraints provide idempotency, not exactly-once delivery. Explicit terminal DEAD and manual rematch keep failure visible. A process dying after object write but before metadata commit can orphan an object; periodic inventory cleanup is a future operational task.
