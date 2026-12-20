# Interview guide — Reclaim

## Two-minute explanation

Reclaim is a lost-and-found network designed to reduce manual browsing. Users create approximate-location reports and optionally upload photos. The core validates and sanitizes the uploads, persists listing metadata, and writes a revision-specific outbox event. A worker runs a private matching service with CPU image and text encoders. In full configuration it uses CLIP and MiniLM plus pgvector and PostGIS, while a lightweight feature encoder allows development without model downloads. The ranking engine filters opposite-type items, combines five normalized relevance signals, renormalizes missing modalities and uses a bounded heap for top-K. It explains which signals agreed, without claiming ownership. Participants then submit encrypted verification evidence and communicate privately. Atomic claim approval locks the item and uses a partial unique index, preventing two approved claims. We've tested both pretrained neural and lightweight local HTTP flows against PostgreSQL, compared synthetic ranking baselines and recorded actual results; additional broker/vector/model/deployment tests are identified in the limitations. The main engineering trade-off is recall versus bounded inference/retrieval cost, alongside protecting private information.

## Technical questions and answers

1. **Why separate core and inference?** The core stays responsive and owns transactional data; CPU inference can be deployed and scaled independently.
2. **What is an embedding?** A numerical vector representation of text or images. Similar representations can be compared via cosine similarity.
3. **Which dimensions?** MiniLM produces 384 and CLIP B/32 produces 512; lightweight mode deliberately uses matching dimensions, but different model IDs.
4. **Why cosine?** It compares vector direction rather than magnitude, useful for normalized descriptors. It is not probability.
5. **What happens without an image?** Remove the missing component and renormalize remaining weights.
6. **How are multiple photos compared?** Calculate cosine for each pair and take maximum. First photo provides ANN candidate retrieval only.
7. **Why use a heap?** Maintain top K in O(C log K) time rather than sorting everything.
8. **Where is deduplication?** Candidate maps by listing ID, Python set and persistent unique match key.
9. **What is HNSW?** Approximate nearest-neighbor graph structure supplied by pgvector; not custom implemented.
10. **What is the drawback of ANN?** May miss relevant candidates; graph memory and insertion overhead.
11. **How would you check HNSW?** Compare EXPLAIN ANALYZE exact and ANN queries on identical corpus and measure recall@K plus p95 latency.
12. **Why PostGIS geography?** Distance in meters and index-assisted radius predicate using geographical coordinates.
13. **Why not store exact coordinates?** Coarse location is adequate for matching and reduces privacy exposure.
14. **How is temporal matching achieved?** Reject chronologically inconsistent items beyond one-day tolerance and apply exponential decay.
15. **How do you handle typos?** Word/trigram lightweight features plus Levenshtein title similarity; MiniLM semantics in neural mode.
16. **What is the role of outbox?** Persist work in same transaction as mutation so broker publishing cannot silently lose the intent.
17. **Exactly-once delivery?** No. At-least-once with unique event keys, job leases and revision checks.
18. **What if worker dies?** Lease expires and scheduler requeues; retry backoff with jitter and max five attempts.
19. **Why need row lock?** Serialize claim decision for one listing while concurrent requests may target different claim rows.
20. **Is row lock enough?** Partial unique index also prevents a second approved/completed claim; transaction keeps update and notification together.
21. **What does idempotent notification mean?** Same user and event key cannot insert twice, even if match processing repeats.
22. **How are photos sanitized?** Detect valid decoder, cap file bytes/pixels, convert/rescale and re-encode JPG, dropping EXIF.
23. **How do you protect claim evidence?** AES-GCM encryption using separate secret; only authorized participants receive decrypted values.
24. **How is authentication implemented?** Signed 15-minute JWT, BCrypt password, rotated hashed refresh token, HttpOnly cookie.
25. **How does logout work?** Refresh token revoked, existing access token expires normally; immediate access revocation could be added.
26. **How are WebSockets authenticated?** First frame must contain valid JWT; server sends generic user-scoped sync signal, reads still authorized by REST. Polling fallback.
27. **Why no precise identity verification?** Image/text similarity does not prove ownership; human review required without collecting identity documents.
28. **What is the Redis role?** Atomic rate limiter when configured; local dev uses fixed-window process memory.
29. **What is the trie used for?** Category prefix retrieval, traversal O(prefix + outputs).
30. **How do you evaluate matching?** Ground-truth synthetic pairs, hard negatives, separate reserved pairs and held-out metrics, compare baselines.
31. **Why not claim 100% accuracy?** Synthetic data with correlated text and small pool is not representative; no calibrated confidence.
32. **How would you scale?** Increase worker capacity carefully, tune ANN candidate sizes, separate object store, use pooled DB connections, measure queue latency and handle model rollout.
33. **What is the PWA offline policy?** Cache only static bundle/shell; do not cache APIs; reject offline writes rather than replaying private mutations.
34. **What actual challenges occurred?** Missing Docker/extension infrastructure required a direct PostgreSQL runtime and lightweight encoder; browser wrapper lacked binary; TypeScript handler syntax and Java static method ambiguity were fixed during compilation.
35. **What did the local test prove?** It performed registration, two listings, images, ranked match, private claim, messages, competing approvals and completed return against live local services.
36. **What remains before public launch?** Verify full compose and broker/storage/vector runtime, load/recovery tests, moderation and security review, HTTPS production workflow; follow repo verification report.
