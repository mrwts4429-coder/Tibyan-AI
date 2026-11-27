-- ==============================================================================
-- 05_VERIFICATION_AUDIT.SQL - TIBYAN AI
-- Who uploaded / verified a chunk, when, and against which printed edition.
-- Guards live in the database, so they also hold for edits from the Supabase
-- dashboard or any future code path.
-- ==============================================================================

BEGIN;

-- 1) Audit columns -------------------------------------------------------------
ALTER TABLE public.reference_chunks
    ADD COLUMN IF NOT EXISTS uploaded_by  uuid,
    ADD COLUMN IF NOT EXISTS verified_by  uuid,
    ADD COLUMN IF NOT EXISTS verified_at  timestamptz,
    ADD COLUMN IF NOT EXISTS review_note  text;

-- Duplicate protection: same text on the same page of the same document.
-- (If this fails, you already have duplicate rows: delete them first.)
ALTER TABLE public.reference_chunks
    ADD COLUMN IF NOT EXISTS content_hash text GENERATED ALWAYS AS (md5(content)) STORED;

CREATE UNIQUE INDEX IF NOT EXISTS reference_chunks_no_duplicates
    ON public.reference_chunks (document_id, page_number, content_hash);

-- 2) Status change log (append-only) ------------------------------------------
CREATE TABLE IF NOT EXISTS public.chunk_status_log (
    id           bigserial PRIMARY KEY,
    chunk_id     uuid NOT NULL,
    from_status  text,
    to_status    text NOT NULL,
    changed_by   uuid,
    review_note  text,
    created_at   timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.chunk_status_log ENABLE ROW LEVEL SECURITY;  -- no policies: service_role only
REVOKE ALL ON public.chunk_status_log FROM PUBLIC, anon, authenticated;

-- 3) Guard trigger: runs before every INSERT / UPDATE on a chunk ----------------
CREATE OR REPLACE FUNCTION public.guard_reference_chunk()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = public, extensions
AS $$
DECLARE
    edition text;
BEGIN
    -- New chunks always start as DEMO_DATA, never verified on insert.
    IF TG_OP = 'INSERT' THEN
        IF NEW.source_status = 'VERIFIED_CORPUS' THEN
            RAISE EXCEPTION 'A chunk cannot be created as VERIFIED_CORPUS; verify it after review';
        END IF;
        NEW.verified_by := NULL;
        NEW.verified_at := NULL;
        NEW.review_note := NULL;
        RETURN NEW;
    END IF;

    -- UPDATE ---------------------------------------------------------------
    -- Changing the text requires a fresh embedding (otherwise search would match the old text).
    IF NEW.content IS DISTINCT FROM OLD.content
       AND NEW.embedding IS NOT DISTINCT FROM OLD.embedding THEN
        RAISE EXCEPTION 'content changed without a new embedding';
    END IF;

    -- Anything that is part of the citation or the text invalidates the verification.
    IF OLD.source_status = 'VERIFIED_CORPUS'
       AND NEW.source_status = 'VERIFIED_CORPUS'
       AND (NEW.content     IS DISTINCT FROM OLD.content
         OR NEW.page_number IS DISTINCT FROM OLD.page_number
         OR NEW.volume      IS DISTINCT FROM OLD.volume
         OR NEW.document_id IS DISTINCT FROM OLD.document_id
         OR NEW.madhhab     IS DISTINCT FROM OLD.madhhab
         OR NEW.chapter     IS DISTINCT FROM OLD.chapter) THEN
        NEW.source_status := 'DEMO_DATA';
    END IF;

    -- Moving INTO verified: all conditions must hold.
    IF NEW.source_status = 'VERIFIED_CORPUS'
       AND OLD.source_status IS DISTINCT FROM 'VERIFIED_CORPUS' THEN

        IF NEW.verified_by IS NULL THEN
            RAISE EXCEPTION 'verified_by is required to verify a chunk';
        END IF;
        IF NEW.review_note IS NULL OR length(btrim(NEW.review_note)) < 10 THEN
            RAISE EXCEPTION 'review_note (edition + page compared) is required, at least 10 characters';
        END IF;
        IF NEW.uploaded_by IS NOT NULL AND NEW.verified_by = NEW.uploaded_by THEN
            RAISE EXCEPTION 'the person who uploaded a chunk cannot verify it';
        END IF;

        SELECT d.edition_details INTO edition
        FROM public.reference_documents d WHERE d.id = NEW.document_id;
        IF edition IS NULL OR length(btrim(edition)) = 0 THEN
            RAISE EXCEPTION 'the document has no edition details; page numbers are meaningless without them';
        END IF;

        NEW.verified_at := now();
    END IF;

    -- Anything that is not verified carries no verification data.
    IF NEW.source_status <> 'VERIFIED_CORPUS' THEN
        NEW.verified_by := NULL;
        NEW.verified_at := NULL;
        IF OLD.source_status = 'VERIFIED_CORPUS' THEN
            NEW.review_note := NULL;
        END IF;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_guard_reference_chunk ON public.reference_chunks;
CREATE TRIGGER trg_guard_reference_chunk
    BEFORE INSERT OR UPDATE ON public.reference_chunks
    FOR EACH ROW EXECUTE FUNCTION public.guard_reference_chunk();

-- 4) Log trigger: records every status change ------------------------------------
CREATE OR REPLACE FUNCTION public.log_reference_chunk_status()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = public
AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO public.chunk_status_log (chunk_id, from_status, to_status, changed_by)
        VALUES (NEW.id, NULL, NEW.source_status::text, NEW.uploaded_by);
    ELSIF NEW.source_status IS DISTINCT FROM OLD.source_status THEN
        INSERT INTO public.chunk_status_log (chunk_id, from_status, to_status, changed_by, review_note)
        VALUES (NEW.id, OLD.source_status::text, NEW.source_status::text,
                COALESCE(NEW.verified_by, OLD.verified_by), NEW.review_note);
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_log_reference_chunk_status ON public.reference_chunks;
CREATE TRIGGER trg_log_reference_chunk_status
    AFTER INSERT OR UPDATE ON public.reference_chunks
    FOR EACH ROW EXECUTE FUNCTION public.log_reference_chunk_status();

COMMIT;
