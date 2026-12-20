# Reclaim — Intelligent Lost & Found Matching Network
> Find what matters. Production-inspired portfolio project for a software development engineering internship.

Reclaim connects lost and found belongings using bounded, explainable multimodal ranking rather than relying only on keyword search. It combines image features, text relevance, geographical distance, reporting time and matching attributes, with human ownership verification.

## Core workflow

Register → report lost/found items → upload sanitized photos → generate vectors asynchronously → retrieve and rank candidates → receive a suggestion → submit private verification claim → message finder → approve a single claim → record return.

## Quick start (recommended)
Requires Docker Engine and Compose v2.24+, internet for base images/model weights, and several GB of disk. A planning estimate for neural mode is 8–16 GB RAM; actual production memory must be measured. No GPU, paid AI API or AWS account is required.

```bash
cp .env.example .env
docker compose up --build
```

Open **http://localhost:8080** after services are ready. Default compose attempts neural inference; for a quick local demo set `ENCODER_MODE=lightweight` and `NEURAL_BUILD=false` in .env. Do not use development secrets for public hosting. Local sample data can be added by installing dependencies and running:

```bash
python -m pip install httpx Pillow numpy
python scripts/seed.py
```

Use demo accounts **owner@reclaim.test** and **finder@reclaim.test**, password **ReclaimDemo123!**. Synthetic listings are marked with “Demo:” in their title. Only seed a disposable local environment. Open separate browser profiles for claimant and finder.

## Stack and architecture
React 18.3 + TypeScript + Vite + TanStack Query + Router + Leaflet responsive PWA; custom CSS. Java 21 Spring Boot 3.4.5 with Spring Security, JDBC, BCrypt, JWT, Flyway migration configuration; Python FastAPI, NumPy, Pillow, optional real pretrained CLIP/MiniLM. Production configuration includes PostgreSQL/pgvector/PostGIS, Redis, RabbitMQ, S3-compatible object storage, Docker, Nginx/Caddy, Actuator and Prometheus/Grafana.

```mermaid
flowchart LR
 UI[Responsive PWA] --> API[Spring Boot API]
 API --> PG[(PostgreSQL / vectors / spatial)]
 API --> Q[RabbitMQ]
 Q --> W[Worker]
 W --> API
 API --> AI[FastAPI encoders + ranking]
 AI --> OS[(Private S3 storage)]
 API --> REDIS[(Redis)]
```

**Scoring:** 0.40 image + 0.25 text + 0.15 location + 0.10 time + 0.10 attributes. Remove missing components and renormalize. Filter by type, state, category, radius and time; merge ANN candidate lists; use a bounded heap for top 20. The score is relevance, not ownership probability.

## Verified results and reproducibility

- Real local HTTP workflow executed with Java 21, Spring Boot, PostgreSQL 16.8 and FastAPI in both [lightweight](benchmarks/results/local-vertical-slice.json) and [pretrained neural](benchmarks/results/neural-vertical-slice.json) ranking mode.
- Python ranking unit tests: [actual output](benchmarks/results/engine-tests.txt).
- Java compilation and unit test output: [Java tests](benchmarks/results/java-tests.txt).
- TypeScript and Vite build: [build log](benchmarks/results/frontend-build.txt).
- Synthetic baseline comparisons: [lightweight](benchmarks/results/evaluation.json) and [pretrained neural](benchmarks/results/neural-evaluation.json). Each uses 40 labeled pairs (10 held aside, 30 for evaluation). Scores are synthetic benchmark results only.
- Actual brief [HTTP search benchmark](benchmarks/results/http-search.json): 200/200 successful requests, 1,000 synthetic search rows, 8 workers, p95 37.8 ms.
- Two Playwright tests passed; see [browser result](benchmarks/results/browser-tests.txt), genuine [desktop screenshot](docs/screenshots/landing-desktop.png) and [mobile screenshot](docs/screenshots/landing-mobile.png). See [verification report](docs/verification.md) for all limitations.

```bash
python -m pip install -r services/matching-service/requirements.txt httpx
python -m unittest discover -s tests -p 'test_engine.py' -v
python scripts/evaluate.py --pairs 40
mvn -f services/core-api/pom.xml verify
cd frontend && npm ci && npm run build
```

With services running, `BASE_URL=http://localhost:8080 python tests/e2e_api.py` and `BASE_URL=http://localhost:8080 python tests/e2e_community.py` exercise the API and expanded community workflow. To run UI tests, install Playwright Chromium, run the dev server or configured stack, then `cd frontend && BASE_URL=http://localhost:8080 npm test` (test target must be isolated development data). Benchmarks: `k6 run benchmarks/search.js`. The k6 scenario is provided, not a measured result.

## Security, privacy and limits
Rounded public location, sanitized JPGs, service-authenticated private API, encrypted private verification and claim evidence, JWT access and rotating refresh, row-level locking and unique claim constraint, participant-only messages. This repo is portfolio-scale and not security audited. Model accuracy is not scientifically validated. The Railway production deployment is live; see the deployment and verification sections below.

The full production Compose integration with vector/spatial extensions, RabbitMQ, Redis, Flyway and object storage requires verification in a Docker environment. JDBC is used instead of JPA; CSS instead of Tailwind. Claim IDs represent conversations rather than separate member tables. File storage and direct scheduler are explicitly supported non-container local alternatives. The updated release adds private photo evidence, UNDER_REVIEW, linked returns, notification preferences, expiration and 30-day renewal, read/unread and typing state, location clusters, risk flags, admin metrics, multi-image ANN queries and model-change backfill. See the update in docs/verification.md. Closed-app browser push, multi-node inference orchestration, automated backup/restore verification and production security hardening remain incomplete. See [verification](docs/verification.md).

## Documentation
- [System design](docs/system-design.md), [database](docs/database-design.md), [algorithms](docs/algorithms.md), [matching engine](docs/matching-engine.md)
- [API reference](docs/api-reference.md), [security](docs/security.md)
- [Evaluation](docs/evaluation.md), [performance](docs/performance.md)
- [Deployment](docs/deployment.md), [optional AWS](docs/aws-deployment.md)
- [Interview guide (36 Q&A)](docs/interview-guide.md), [resume bullets](docs/resume-bullets.md)
- [Verification and checklist](docs/verification.md)

## Deployment
Generate production secrets with `infrastructure/aws/configure-production.sh your-domain.example` on an authorized server before deployment. Optional single-host production configuration is included (same-origin proxy with Caddy HTTPS). Vercel template is supplied, but backend must actually run and route API requests. The Railway deployment uses the exact Java/Python stack; public access is not considered verified until the deployed health and functional smoke tests pass. GitHub Actions has CI and manually gated deployment configuration.

## Railway deployment

Public website: **https://web-production-6aef132f.up.railway.app/**

All five Railway services reached SUCCESS on 2026-12-20. Public HTTPS served the homepage, /explore, /actuator/health and public listings/category APIs. A disposable-account live test passed registration, spatial search, private image storage, pretrained neural matching, private verification evidence, claim review, messaging/read receipts, return completion and refresh; test accounts were deleted. See [live smoke result](benchmarks/results/railway-live-smoke.txt). The trial-hosted link depends on remaining hosting credits. This is a portfolio deployment, not an uptime SLA or a full security audit.

Local Docker Compose uses the SeaweedFS MinIO-compatible S3 image because the prior MinIO community image is no longer publicly pullable. A new volume name separates its disk format from existing MinIO data. If migrating an existing installation, copy objects via the S3 API; do not mount a MinIO volume in SeaweedFS. Railway continues to use its own private S3-compatible bucket.

The [Railway build contexts](railway-deploy/README.md) package the same Java and Python application for hosted deployment. React is compiled into the Java service to serve a same-origin web application. Configure Railway with PostgreSQL (pgvector/PostGIS), matching + worker, Redis, RabbitMQ and its private S3-compatible bucket. Production secrets are set only in the hosting environment, never committed.

## License
MIT for original source code. External pretrained weights and libraries keep their own licenses.
