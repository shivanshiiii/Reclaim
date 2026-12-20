# Algorithms and complexity

| Mechanism | Actual implementation | Complexity / trade-off |
|---|---|---|
| Top-K min heap | Python heapq keeps at most K scored candidates | O(C log K) time, O(K) heap space, versus O(C log C) full sorting |
| Candidate deduplication | dictionary/set keyed by listing UUID | expected O(C) time and O(C) space |
| Edit distance | row-wise Levenshtein on bounded 100-character titles | O(mn) time, O(n) space; useful for typos, not semantics |
| Text embedding | MiniLM 384-dimensional normalized sentence vectors (neural mode); deterministic hash of words and character trigrams (lightweight) | cosine O(d); neural inference cost depends on sequence length and CPU |
| Images | CLIP ViT-B/32 512-dimensional neural features, or RGB histogram and spatial mean/std features in explicit lightweight mode | image pair maximization O(IJd); capped five images per listing |
| HNSW | pgvector database indexes on normalized text and first image | approximate query cost depends on graph/search settings and data, index uses extra memory; not implemented from scratch |
| Spatial | PostGIS GiST index with ST_DWithin on geography | index-assisted pruning; worst case scans many candidates |
| Local candidate pruning | SQL type/category/time/bounding-box filter then bounded 240 recent candidates | bounded re-ranking, recall may suffer on dense datasets |
| Retry ordering | durable outbox next_at ordered query; RabbitMQ durable queue, one prefetched job | avoids unbounded memory; duplicate redelivery safe |
| Trie | CategoryTrie on category labels; GET /categories?q=prefix | O(prefix length + outputs) traversal, O(total characters) nodes |
| Time decay | exp(-abs(days)/tau) with chronology rejection | O(1), configurable, uncalibrated |

HNSW first-image indexing is a speed/recall trade-off: subsequent photos participate in exact re-ranking but not the initial ANN stage. The PostgreSQL optimizer may select exact scan for small/filtered sets; examine EXPLAIN ANALYZE before claiming index use. No claim of implementing HNSW or GiST ourselves.
