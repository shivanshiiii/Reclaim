# Resume — Reclaim

**Reclaim — Intelligent Lost & Found Matching Network**  
Java 21, Spring Boot, React/TypeScript, PostgreSQL, Python/FastAPI, PyTorch, CLIP, MiniLM

- Built an explainable multimodal retrieval engine combining 5 relevance signals with 512-dimensional CLIP and 384-dimensional MiniLM embeddings, evaluated against 40 synthetic lost/found pairs across 4 ranking baselines.
- Implemented an asynchronous listing-to-return pipeline in Spring Boot and PostgreSQL, validating transactional claim approval with 2 concurrent competing requests and preventing conflicting approved claims.
- Served 200/200 successful local search requests over 1,000 synthetic listings with 37.8 ms p95 latency at 8 concurrent workers through paginated queries and parameterized SQL.
- Delivered a responsive React/TypeScript PWA and API workflow with 19 passing automated unit and browser tests, implementing JWT sessions, sanitized image uploads and private ownership verification.

Notes: All measurements refer to the supplied local test environment. The benchmark was brief, synthetic and not a production workload. Do not claim public deployment, real customers, calibrated matching accuracy or verified ANN/container performance.
