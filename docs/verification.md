# Implementation checklist and verification

This is a functioning local portfolio implementation with real pretrained inference and a tested vertical slice. It is not a fully production-verified deployment. All observations below were measured on the same restricted Linux execution environment, not a public server.

## Verified locally

| Requirement | Evidence |
|---|---|
| Java source compilation and live Spring Boot service | Java 21 compiler module; Spring Boot 3.4.5 and PostgreSQL 16.8 direct JDBC runtime |
| Registration/login/refresh, listing create, secure upload, search, matching | Actual HTTP tests in lightweight mode and pretrained neural mode |
| Image/text embeddings | Real CPU CLIP ViT-B/32 (512) and MiniLM (384) executed with pinned downloaded weights |
| Claim approval concurrency | Competing requests on same found item yielded one 200 and one 409; partial unique index commits one approved claim |
| Private details/claim/match/message access | HTTP checks: unauthorized 403, public data excludes verification, rounded coordinates |
| Notifications, messaging, completed return | Persisted and retrieved during HTTP test; finder completes approved claim |
| Frontend | Vite production build and TypeScript checks succeeded; two actual Playwright tests passed with desktop/mobile screenshots |
| Automated test counts | 11 Python unit tests, 6 Java JUnit tests, 2 Playwright tests (19 total); separate live API integration scripts executed |
| Evaluation | Both encoders evaluated against 40 procedural pairs, 30 held-out queries and 4 ranking baselines; raw results provided |
| API search benchmark | 1,000 synthetic matching search rows, 200/200 successful HTTP requests with 8 workers, p95 ~37.8 ms; very short local non-ANN run |

See raw logs and JSON under benchmarks/results. Neural and lightweight HTTP runs exercise direct scheduling and local file storage. Neural image comparison uses real model weights, **not mock embeddings**. The model cache and dependency folders are intentionally excluded from ZIP; Docker or Python installs retrieve dependencies and weights.

## Implemented but not verified end-to-end in this environment
- Docker Compose, production Dockerfiles, Flyway PostgreSQL plugin, pgvector HNSW and PostGIS queries on extended database, Redis limiter, MinIO/S3 gateway, RabbitMQ and DLQ worker, TLS Caddy, Prometheus/Grafana provisioning, Vercel template, GitHub Actions deployment, AWS scripts. Docker was not available here. Exact-vs-ANN, MinIO and broker failure tests require Docker.
- Maven build configuration is supplied. Java source was compiled using the JDK compiler module and runtime libraries, and JUnit executed; full Maven dependency resolution/package was not confirmed here.
- Password reset through opt-in Mailpit, profile update/delete, listing edit/delete, rematch/image deletion, account deletion, administrative reporting queue, WebSocket sync and service worker installation/offline mode have source, but only the specified HTTP/browser workflow has been verified. Browser tests did not exercise all screens or service worker lifecycle, geolocation permission, map tile availability or WebSocket upgrade.
- Browser tests use a direct API + dev Vite server. Production build succeeds; no browser test against deployed TLS host.
- No GitHub remote was created or pushed, CI not executed remotely, no AWS or paid resources created, and no live website URL.

## Partial or deliberately changed from the requested design
- Custom CSS instead of Tailwind; explicit JDBC transactions instead of JPA. PostgreSQL schema uses JSONB for profile-adjacent/listing metadata and match scores, claim IDs as conversation IDs, and outbox table for job state. Some logical tables are consolidated.
- Claim states implemented PENDING/APPROVED/REJECTED/CANCELLED/COMPLETED, not separate UNDER_REVIEW. Listing EXPIRED and expiration reminders are not implemented. Finder-approved return marks found listing RETURNED; lost-report owner can close their report separately.
- Text-only handling, multi-image compare, score explanation, top-K and pagination for public listings are implemented. ANN candidate retrieval indexes first image only; exact re-ranking compares every image; small local mode filters 240 candidates via SQL bbox and time. No measured ANN recall or vector retrieval latency. No automatic model revision backfill.
- Public browsing has server-side type/category/keyword/date/radius/sort and pagination; map basic markers, no clustering. Report form gallery/camera via device file picker and optional geolocation/manual map selection. No dedicated native camera capture flow.
- Messages persisted/read by authorized participants; WebSocket emits only generic user-scoped invalidation (polling fallback). No per-message delivery/read status, unread per-conversation count, typing receipts, or push notifications. Notification preferences, expiration reminders and production email are not complete.
- Private verification questions and evidence text available, but no supporting file/evidence upload. Admin report/resolve and block exist; rule-based suspicious-claim scoring and spam classifier not implemented.
- Basic metrics plus infrastructure dashboard; no measured queue depth, worker throughput, object-store duration, memory consumption or production observability validation.
- Unit tests use unittest and JUnit; HTTP integration uses httpx; Playwright browser tests. Maven includes Testcontainers dependency but no Docker-backed Testcontainers tests executed; no Mockito, Vitest, Pytest-specific suite or coverage claim. k6 script provided but not executed; Python concurrent HTTP benchmark executed. 10k/50k search seed script available; larger corpus and exact-vs-ANN benchmark not run.
- Default passwords and data tokens are development only. Password reset revokes refresh, but existing short-lived JWT remains valid until expiry. No automatic secret-key rotation, orphan cleanup after crash, automated backup verification, clustering or production security audit.

## Setup and handoff
Run docker compose according to README; use disposable demo accounts and check actual workflow before publishing. Use production TLS configuration only after personal authorization, valid domain and secrets. For an interview describe actual test outcomes and distinguish the configured infrastructure from the locally verified paths.

## Update: expanded community workflows (2026-12-19)
The original Java/Spring Boot, Python, PostgreSQL and React architecture is retained. No alternate demo backend is substituted.

- The updated Java source compiled with the Java 21 compiler module and the resolved Spring Boot dependency classpath. The six original JUnit tests passed; the JRE in this environment lacks the full JDK's release archive, so Maven test failed at --release 21 here. The actual production Docker build includes the full JDK.
- The updated TypeScript and Vite build succeeded. All 11 existing Python engine tests passed.
- A real Spring Boot/PostgreSQL 16.8/FastAPI local HTTP run exercised the expanded flow in tests/e2e_community.py: expiry timestamp, evidence upload and participant-only access, UNDER_REVIEW transition, risk visibility, typing, unread counters and read receipts, notification preferences/read-all, concurrent claim exclusion, linked lost report return and admin denial. See benchmarks/results/community-e2e.txt.
- The full original API vertical slice reran successfully in actual lightweight encoding mode after revision-guard changes. See benchmarks/results/updated-local-vertical-slice.json. The prior real neural evaluation/vertical slice results are retained as historical observations; model weights were not rerun in this turn.
- Scheduled expiry + renewal is implemented; a 30-day real-time expiry was not tested. Evidence photos use sanitized private object storage and participant-only API; evidence text is encrypted. Browser alerts are foreground app notifications, not closed-app push.
- Multi-image HNSW candidate union and model-change reindex are implemented; vector/PostGIS, RabbitMQ, Redis, Flyway-in-Docker, MinIO, production SMTP, provider deployment and the updated browser UX still need dedicated integration/acceptance checks. The original documented Docker and infrastructure gaps remain until proven in a container environment.
- Production config requires stronger secret variables and a public domain, with a safe secret-generation script. No container hosting account was connected and no production service or live public link was created. Do not advertise the app as publicly deployed until a real HTTPS URL has passed the smoke test.

## Update: public Railway deployment (2026-12-20)

All five services (Java/React web, Python matching with RabbitMQ worker, PostgreSQL with vector and PostGIS, Redis, RabbitMQ) reached Railway SUCCESS. Flyway applied all three migrations. Public HTTPS returned 200 on the home page, direct explore route, health endpoint, listings and categories APIs. A real hosted smoke test passed the full registration → report → S3 image upload → neural image/text matching → claim/evidence/messages → linked return workflow; the synthetic match score was 1.000, observed wait 3.9 seconds. Three temporary accounts were deleted successfully. This is one synthetic production test, not an accuracy or latency benchmark.

Public link: https://web-production-6aef132f.up.railway.app/

Railway's private object bucket, production secrets and HTTPS are used. The local Compose image was switched to a pinned SeaweedFS MinIO-compatible image with a separate volume because the older MinIO community image is unavailable. Frontend upgraded to patched React Router and Playwright versions; TypeScript/Vite build succeeded and npm audit reported zero vulnerabilities. CI status is recorded in the repository's Actions tab. Closed-app push, production SMTP delivery, multi-node load testing and independent security audit remain unverified/unimplemented as described above. Trial credit funding is not guaranteed ongoing.
