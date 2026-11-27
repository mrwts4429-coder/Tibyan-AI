-- ==============================================================================
-- 04_MATCH_FUNCTION.SQL - TIBYAN AI
-- Semantic search over VERIFIED_CORPUS chunks only.
-- ==============================================================================

BEGIN;

CREATE OR REPLACE FUNCTION public.match_reference_chunks(
    query_embedding vector(1536),
    match_threshold float,
    match_count int,
    filter_madhhab madhhab_enum
)
RETURNS TABLE (
    id uuid,
    document_id uuid,
    document_title text,
    author text,
    madhhab madhhab_enum,
    chapter text,
    section text,
    volume int,
    page_number int,
    content text,
    similarity float,
    source_status source_status_enum
)
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = public, extensions
AS $$
    SELECT
        c.id,
        c.document_id,
        d.title,
        d.author,
        c.madhhab,
        c.chapter,
        c.section,
        c.volume,
        c.page_number,
        c.content,
        (1 - (c.embedding <=> query_embedding))::float AS similarity,
        c.source_status
    FROM public.reference_chunks c
    JOIN public.reference_documents d ON d.id = c.document_id
    WHERE c.source_status = 'VERIFIED_CORPUS'
      AND c.madhhab = filter_madhhab
      AND (1 - (c.embedding <=> query_embedding)) >= match_threshold
    ORDER BY c.embedding <=> query_embedding
    LIMIT match_count;
$$;

REVOKE ALL ON FUNCTION public.match_reference_chunks(vector, float, int, madhhab_enum) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.match_reference_chunks(vector, float, int, madhhab_enum) TO service_role;

COMMIT;