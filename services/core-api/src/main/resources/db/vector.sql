ALTER TABLE listing_embeddings ADD COLUMN IF NOT EXISTS text_vector vector(384);
ALTER TABLE listing_embeddings ADD COLUMN IF NOT EXISTS image_vector vector(512);
CREATE INDEX IF NOT EXISTS text_hnsw ON listing_embeddings USING hnsw(text_vector vector_cosine_ops);
CREATE INDEX IF NOT EXISTS image_hnsw ON listing_embeddings USING hnsw(image_vector vector_cosine_ops);
CREATE INDEX IF NOT EXISTS geo_listing ON listings USING gist ((ST_SetSRID(ST_MakePoint(lon,lat),4326)::geography));
CREATE TABLE IF NOT EXISTS listing_image_vectors(listing_id text NOT NULL REFERENCES listings ON DELETE CASCADE,image_index integer NOT NULL,embedding vector(512) NOT NULL,PRIMARY KEY(listing_id,image_index));
CREATE INDEX IF NOT EXISTS multi_image_hnsw ON listing_image_vectors USING hnsw(embedding vector_cosine_ops);
