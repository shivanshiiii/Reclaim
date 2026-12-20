# Multimodal matching

Default weights: image 0.40, text 0.25, location 0.15, time 0.10, attributes 0.10. Per-pair missing components are removed and remaining weights normalized. Cosine values are clipped to [0,1], geographical score decays by distance, temporal score decays over 14 days, attribute agreement is fraction of present category/brand/color values. Hard category, opposite type, radius and chronology constraints apply. Fuzzy title similarity boosts lexical matching. Suggested relevance is **not** a probability of ownership. Candidate score threshold is 0.42, a heuristic not calibrated validation.

```mermaid
flowchart TD
 A[Source embedding] --> B[Filter opposite type/category/radius/time]
 B --> C[Text vector ANN]
 B --> D[First image vector ANN]
 C --> E[Deduplicate by ID]
 D --> E
 E --> F[Compare every available photo and detailed score signals]
 F --> G[Bounded heap top 20]
 G --> H[Deterministic explanations and match suggestions]
```

Production mode uses local pretrained openai/clip-vit-base-patch32 and sentence-transformers/all-MiniLM-L6-v2, downloads model weights on first use and stores in models volume. No paid API. Local lightweight mode is a functional deterministic feature encoder, NOT CLIP or semantic AI. The model identifiers prevent comparisons across encoder families. Pin model revisions for a release and perform versioned backfill before switching modes; this repo does not implement zero-downtime dual indexing. Set ENCODER_MODE=lightweight with NEURAL_BUILD=false for resource-limited local demo.

Default immutable revisions: CLIP `3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268`; MiniLM `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. Override CLIP_REVISION/MINILM_REVISION only with explicit re-indexing; both IDs are stored with embeddings.
