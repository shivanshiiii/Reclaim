# PostgreSQL schema

Flyway migrations V1 and V2 define durable entities. An optional extension setup plus vector.sql adds pgvector HNSW indexes and a PostGIS geography index. Local verification ran the direct SQL setup against PostgreSQL 16.8 without those extensions. In compose, the core uses Flyway migrations and enables vector storage. SQL is parameterized through JDBC rather than JPA; explicit transactions simplify the locking and outbox design.

```mermaid
erDiagram
 USERS ||--o{ LISTINGS : owns
 USERS ||--o{ REFRESH_TOKENS : holds
 USERS ||--o{ PASSWORD_RESETS : requests
 LISTINGS ||--o{ LISTING_IMAGES : contains
 LISTINGS ||--o| LISTING_EMBEDDINGS : embeds
 LISTINGS ||--o{ POTENTIAL_MATCHES : suggested
 LISTINGS ||--o{ OWNERSHIP_CLAIMS : receives
 USERS ||--o{ OWNERSHIP_CLAIMS : submits
 OWNERSHIP_CLAIMS ||--o{ MESSAGES : conversation
 USERS ||--o{ NOTIFICATIONS : receives
 LISTINGS ||--o{ OUTBOX_EVENTS : enqueues
 LISTINGS ||--o{ ABUSE_REPORTS : receives
```

A listing's metadata and private details are stored in a JSONB column; public projection strips both verification fields, and private details plus claim evidence are AES-GCM encrypted with a deployment data key. Profile fields are on users; conversations are represented by claim IDs, participants are derived from the claimant and listing owner. Component score details are on potential_matches JSONB; job and outbox state share outbox_events. No separate tables for these logical entities. Claims use partial unique indexes to prevent conflicting approved/completed claims; locking listing row serializes developers' concurrent approval attempts. DB cascades delete records when accounts or listings are deleted. Public coordinates are rounded before persistence.
