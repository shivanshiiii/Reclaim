# Reclaim on Railway

Three independent Docker build contexts deploy the original application on Railway:

| Service | Root directory | Port |
| --- | --- | --- |
| web | /railway-deploy/web | 8080 |
| matching + worker | /railway-deploy/matching | 8000 (private) |
| database | /railway-deploy/database | 5432 (private) |
| redis | Docker image redis:7.4-alpine | 6379 (private) |
| rabbitmq | Docker image rabbitmq:4.0-management-alpine | 5672 (private) |

Configure a persistent database volume at /var/lib/postgresql/data (PGDATA=/var/lib/postgresql/data/pgdata) and broker volume at /var/lib/rabbitmq. The database initializes the vector and spatial extensions. Configure a private Railway S3 bucket and attach its credentials to matching. The web service serves React and the Spring Boot API under the same HTTPS origin. Only expose web publicly. Production credentials must be supplied in Railway variables, not the repository.

Matching uses the pinned original pretrained CLIP and MiniLM models, cached in the Docker image. It runs FastAPI and the RabbitMQ worker in one container. Build requires outbound access to Python package repositories and model weights, and sufficient memory/disk. Java uses Java 21 and Spring Boot; the frontend releases through the Java image.

Required web variables: DB_URL, DB_USER, DB_PASSWORD, JWT_SECRET, DATA_SECRET, SERVICE_TOKEN, MATCH_URL, RABBIT_URL, RABBIT_ENABLED, REDIS_HOST, REDIS_PORT, REDIS_PASSWORD, VECTOR_DB, MIGRATION_MODE, STORAGE_MODE, PUBLIC_URL, COOKIE_SECURE, PORT.

Required matching variables: SERVICE_TOKEN, ENCODER_MODE, NEURAL, PORT, CORE_URL, RABBIT_URL, RABBIT_WORKER, S3_ENDPOINT, S3_BUCKET, S3_URL_STYLE, S3_AUTO_CREATE, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION. See source for their formats.

Verify all deployments are healthy, then test /actuator/health, /api/v1/listings, registration, reporting, image uploads, matching, claims and messaging. Do not expose test credentials or internal service domains. Trial plans may have memory, build, storage and credit limits; confirm resource usage before relying on the public address.
