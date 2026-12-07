-- OPTIONAL: Run only if using a 384-dimensional embedding model.
-- For example: paraphrase-multilingual-MiniLM-L12-v2 produces 384-dimensional vectors.
-- Keep JSONB embedding as migration-safe fallback; populate vector after model decision.
BEGIN;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;
ALTER TABLE public.report_extractions
  ADD COLUMN IF NOT EXISTS embedding_vector extensions.vector(384);
-- For the MVP (100-200 reports) exact similarity search is adequate.
-- Later, after collecting more data, evaluate HNSW/IVFFlat indexing.
COMMIT;
