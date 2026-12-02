-- Tibyan consolidated database schema
-- Generated from the project migration set.
-- Source: 01_initial_schema.sql
-- ==============================================================================
-- 01_INITIAL_SCHEMA.SQL - TIBYAN AI
-- Full Database Schema with pgvector (1536 dims), Multi-Madhhab Support & Strict Constraints
-- Transactional & Fully Idempotent DDL
-- ==============================================================================

BEGIN;

-- 1. Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- 2. Enumerated types (Idempotent creation)
DO $$ BEGIN
    CREATE TYPE madhhab_enum AS ENUM ('hanbali', 'shafii', 'hanafi', 'maliki', 'general', 'usul_fiqh');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE source_status_enum AS ENUM ('VERIFIED_CORPUS', 'DEMO_DATA', 'SOURCE_UNAVAILABLE');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE quiz_type_enum AS ENUM ('VISUAL_TREE', 'MINI_MCQ');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE quiz_status_enum AS ENUM ('IN_PROGRESS', 'COMPLETED', 'EXPIRED');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- 3. Student Profiles
CREATE TABLE IF NOT EXISTS public.student_profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    display_name TEXT NOT NULL,
    avatar_url TEXT,
    preferred_madhhab madhhab_enum NOT NULL DEFAULT 'hanbali',
    is_admin BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Authentic Reference Documents
CREATE TABLE IF NOT EXISTS public.reference_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    madhhab madhhab_enum NOT NULL,
    edition_details TEXT NOT NULL,
    publication_year INTEGER,
    source_status source_status_enum NOT NULL DEFAULT 'DEMO_DATA',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Reference Text Chunks with 1536-dim vector embedding
CREATE TABLE IF NOT EXISTS public.reference_chunks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    document_id UUID NOT NULL REFERENCES public.reference_documents(id) ON DELETE CASCADE,
    madhhab madhhab_enum NOT NULL,
    chapter TEXT NOT NULL,
    section TEXT,
    volume INTEGER NOT NULL DEFAULT 1,
    page_number INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(1536) NOT NULL,
    source_status source_status_enum NOT NULL DEFAULT 'DEMO_DATA',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chunks_embedding_hnsw ON public.reference_chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_chunks_madhhab ON public.reference_chunks(madhhab);
CREATE INDEX IF NOT EXISTS idx_chunks_status ON public.reference_chunks(source_status);
CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON public.reference_chunks(document_id);

-- 6. Knowledge Trees
CREATE TABLE IF NOT EXISTS public.knowledge_trees (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES public.student_profiles(id) ON DELETE SET NULL,
    topic TEXT NOT NULL,
    madhhab madhhab_enum NOT NULL,
    root_node_id TEXT NOT NULL,
    full_graph_json JSONB NOT NULL,
    is_public BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_trees_user ON public.knowledge_trees(user_id);
CREATE INDEX IF NOT EXISTS idx_trees_madhhab ON public.knowledge_trees(madhhab);

-- 7. Quiz Sessions
CREATE TABLE IF NOT EXISTS public.quiz_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.student_profiles(id) ON DELETE CASCADE,
    tree_id UUID NOT NULL REFERENCES public.knowledge_trees(id) ON DELETE CASCADE,
    quiz_type quiz_type_enum NOT NULL,
    status quiz_status_enum NOT NULL DEFAULT 'IN_PROGRESS',
    total_questions INTEGER NOT NULL CHECK (total_questions > 0),
    score INTEGER NOT NULL DEFAULT 0 CHECK (score >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_quiz_session_user UNIQUE (id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_quiz_sessions_user ON public.quiz_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_quiz_sessions_status ON public.quiz_sessions(status);

-- 8. Secret Answer Keys & Questions (Backend-Only)
CREATE TABLE IF NOT EXISTS public.quiz_session_questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID NOT NULL REFERENCES public.quiz_sessions(id) ON DELETE CASCADE,
    target_node_id TEXT NOT NULL,
    masked_node_id TEXT NOT NULL,
    question_text TEXT NOT NULL,
    secret_expected_answer TEXT NOT NULL,
    secret_evidence TEXT,
    secret_book_name TEXT,
    secret_page_number INTEGER,
    options JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_session_masked_node_secret UNIQUE (session_id, masked_node_id)
);

CREATE INDEX IF NOT EXISTS idx_session_questions_lookup ON public.quiz_session_questions(session_id, masked_node_id);

-- 9. Quiz Attempts (Anti-Replay Protection & Cross-Session Integrity)
CREATE TABLE IF NOT EXISTS public.quiz_attempts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID NOT NULL,
    user_id UUID NOT NULL,
    masked_node_id TEXT NOT NULL,
    submitted_answer TEXT NOT NULL,
    is_correct BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_attempt_per_node UNIQUE (session_id, masked_node_id),
    CONSTRAINT fk_attempts_session_user FOREIGN KEY (session_id, user_id)
        REFERENCES public.quiz_sessions(id, user_id) ON DELETE CASCADE,
    CONSTRAINT fk_attempts_session_question FOREIGN KEY (session_id, masked_node_id)
        REFERENCES public.quiz_session_questions(session_id, masked_node_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_attempts_session ON public.quiz_attempts(session_id);
CREATE INDEX IF NOT EXISTS idx_attempts_user ON public.quiz_attempts(user_id);

-- 10. Student Mistakes Notebook
CREATE TABLE IF NOT EXISTS public.student_mistakes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.student_profiles(id) ON DELETE CASCADE,
    tree_id UUID NOT NULL REFERENCES public.knowledge_trees(id) ON DELETE CASCADE,
    target_node_id TEXT NOT NULL,
    topic TEXT NOT NULL,
    madhhab madhhab_enum NOT NULL,
    user_answer TEXT NOT NULL,
    correct_answer TEXT NOT NULL,
    explanation TEXT NOT NULL,
    book_name TEXT,
    page_number INTEGER,
    is_resolved BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_student_mistakes_active ON public.student_mistakes(user_id, is_resolved);

-- 11. Student Progress Tracking
CREATE TABLE IF NOT EXISTS public.student_progress (
    user_id UUID PRIMARY KEY REFERENCES public.student_profiles(id) ON DELETE CASCADE,
    trees_generated_count INTEGER NOT NULL DEFAULT 0 CHECK (trees_generated_count >= 0),
    quizzes_taken_count INTEGER NOT NULL DEFAULT 0 CHECK (quizzes_taken_count >= 0),
    correct_answers_count INTEGER NOT NULL DEFAULT 0 CHECK (correct_answers_count >= 0),
    total_answers_count INTEGER NOT NULL DEFAULT 0 CHECK (total_answers_count >= 0),
    streak_days INTEGER NOT NULL DEFAULT 1 CHECK (streak_days >= 0),
    last_active_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMIT;


-- Source: 02_security_and_rls.sql
-- ==============================================================================
-- 02_SECURITY_AND_RLS.SQL - TIBYAN AI
-- Hardened Defense-in-Depth: Explicit Grants/Revokes, Strict RLS & Secure Triggers
-- Transactional & Fully Idempotent Configuration
-- ==============================================================================

BEGIN;

-- 1. Default Privileges Revocation for Future Objects
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM anon, authenticated;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON FUNCTIONS FROM PUBLIC, anon, authenticated;

-- 2. Revoke all permissions on all existing tables from client roles
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated;

-- 3. Granular SELECT Grants for Public / Student Reading
GRANT SELECT ON public.reference_documents TO anon, authenticated;
GRANT SELECT ON public.reference_chunks TO anon, authenticated;
GRANT SELECT ON public.knowledge_trees TO authenticated;
GRANT INSERT, UPDATE, DELETE ON public.knowledge_trees TO authenticated;

-- Student Profiles: Read own, update specific non-privileged fields only
GRANT SELECT ON public.student_profiles TO authenticated;
GRANT UPDATE (display_name, preferred_madhhab, avatar_url, updated_at) ON public.student_profiles TO authenticated;

-- Quiz & Progress: Read-only for authenticated students (Inserts/Updates handled strictly by backend via Service Role)
GRANT SELECT ON public.quiz_sessions TO authenticated;
GRANT SELECT ON public.quiz_attempts TO authenticated;
GRANT SELECT ON public.student_mistakes TO authenticated;
GRANT SELECT ON public.student_progress TO authenticated;

-- Secret Answer Keys: Completely inaccessible to anon and authenticated
REVOKE ALL ON public.quiz_session_questions FROM anon, authenticated;

-- 4. Enable Row Level Security on Every Table
ALTER TABLE public.student_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reference_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reference_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.knowledge_trees ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.quiz_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.quiz_session_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.quiz_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.student_mistakes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.student_progress ENABLE ROW LEVEL SECURITY;

-- 5. Strict & Idempotent RLS Policies

-- Reference Documents & Chunks
DROP POLICY IF EXISTS "Public read reference_documents" ON public.reference_documents;
CREATE POLICY "Public read reference_documents" ON public.reference_documents
    FOR SELECT USING (true);

DROP POLICY IF EXISTS "Public read reference_chunks" ON public.reference_chunks;
CREATE POLICY "Public read reference_chunks" ON public.reference_chunks
    FOR SELECT USING (true);

-- Student Profiles
DROP POLICY IF EXISTS "Users read own profile" ON public.student_profiles;
CREATE POLICY "Users read own profile" ON public.student_profiles
    FOR SELECT USING (auth.uid() = id);

DROP POLICY IF EXISTS "Users update own profile" ON public.student_profiles;
CREATE POLICY "Users update own profile" ON public.student_profiles
    FOR UPDATE
    USING (auth.uid() = id)
    WITH CHECK (auth.uid() = id);

-- Knowledge Trees
DROP POLICY IF EXISTS "Users view own or public trees" ON public.knowledge_trees;
CREATE POLICY "Users view own or public trees" ON public.knowledge_trees
    FOR SELECT USING (auth.uid() = user_id OR is_public = true);

DROP POLICY IF EXISTS "Users insert own trees" ON public.knowledge_trees;
CREATE POLICY "Users insert own trees" ON public.knowledge_trees
    FOR INSERT WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users update own trees" ON public.knowledge_trees;
CREATE POLICY "Users update own trees" ON public.knowledge_trees
    FOR UPDATE USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users delete own trees" ON public.knowledge_trees;
CREATE POLICY "Users delete own trees" ON public.knowledge_trees
    FOR DELETE USING (auth.uid() = user_id);

-- Quiz Sessions (Read only for own sessions; creations done by backend)
DROP POLICY IF EXISTS "Users view own quiz sessions" ON public.quiz_sessions;
CREATE POLICY "Users view own quiz sessions" ON public.quiz_sessions
    FOR SELECT USING (auth.uid() = user_id);

-- Quiz Attempts (Read only for own attempts)
DROP POLICY IF EXISTS "Users view own quiz attempts" ON public.quiz_attempts;
CREATE POLICY "Users view own quiz attempts" ON public.quiz_attempts
    FOR SELECT USING (auth.uid() = user_id);

-- Student Mistakes
DROP POLICY IF EXISTS "Users view own mistakes" ON public.student_mistakes;
CREATE POLICY "Users view own mistakes" ON public.student_mistakes
    FOR SELECT USING (auth.uid() = user_id);

-- Student Progress
DROP POLICY IF EXISTS "Users view own progress" ON public.student_progress;
CREATE POLICY "Users view own progress" ON public.student_progress
    FOR SELECT USING (auth.uid() = user_id);

-- Note: quiz_session_questions has RLS enabled with ZERO policies for anon/authenticated roles.
-- It is exclusively queried by backend using the Supabase Service Role key (which has BYPASS RLS).

-- 6. Secure Database Trigger for New User Registration
-- Empty search_path with explicitly qualified objects eliminates search path hijacking
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
SECURITY DEFINER
SET search_path = ''
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO public.student_profiles (id, display_name, avatar_url, preferred_madhhab, is_admin)
    VALUES (
        NEW.id,
        COALESCE(
            NEW.raw_user_meta_data->>'full_name',
            NEW.raw_user_meta_data->>'name',
            pg_catalog.split_part(NEW.email, '@', 1)
        ),
        NEW.raw_user_meta_data->>'avatar_url',
        'hanbali'::public.madhhab_enum,
        FALSE
    )
    ON CONFLICT (id) DO UPDATE
    SET updated_at = pg_catalog.now();

    INSERT INTO public.student_progress (user_id)
    VALUES (NEW.id)
    ON CONFLICT (user_id) DO NOTHING;

    RETURN NEW;
END;
$$;

-- Protect function execution
REVOKE ALL ON FUNCTION public.handle_new_user() FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

COMMIT;


-- Source: 03_seed_data.sql
-- ==============================================================================
-- 03_SEED_DATA.SQL - TIBYAN AI
-- Initial Authentic Hanbali Corpus Seed (Al-Rawd Al-Murbi - Dar Al-Watan)
-- Transactional & Fully Idempotent Seed
-- ==============================================================================

BEGIN;

-- 1. Insert Core Reference Document
INSERT INTO public.reference_documents (
    id, title, author, madhhab, edition_details, publication_year, source_status
) VALUES (
    'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11',
    'الروض المربع بشرح زاد المستقنع',
    'منصور بن يونس بن صلاح الدين البهوتي الحنبلي',
    'hanbali',
    'طبعة دار الوطن للنشر - الرياض (تحقيق: د. عبد الله بن عبد المحسن التركي)',
    1999,
    'DEMO_DATA'
) ON CONFLICT (id) DO NOTHING;

-- 2. Insert Reference Documents for other 3 Madhhabs (Ready for future expansion)
INSERT INTO public.reference_documents (
    id, title, author, madhhab, edition_details, publication_year, source_status
) VALUES
(
    'b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22',
    'كفاية الأخيار في حل غاية الاختصار',
    'تقي الدين أبو بكر بن محمد الحسيني الحصني الشافعي',
    'shafii',
    'دار الخير - دمشق (تحقيق: علي عبد الحميد بلطجي)',
    1994,
    'DEMO_DATA'
),
(
    'c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33',
    'الهداية في شرح بداية المبتدي',
    'علي بن أبي بكر بن عبد الجليل الفرغاني المرغيناني الحنفي',
    'hanafi',
    'دار إحياء التراث العربي - بيروت',
    1995,
    'DEMO_DATA'
),
(
    'd3eebc99-9c0b-4ef8-bb6d-6bb9bd380a44',
    'الثمر الداني شرح رسالة ابن أبي زيد القيرواني',
    'صالح بن عبد السميع الآبي الأزهري المالكي',
    'maliki',
    'المكتبة الثقافية - بيروت',
    1992,
    'DEMO_DATA'
) ON CONFLICT (id) DO NOTHING;

INSERT INTO public.reference_documents (
    id, title, author, madhhab, edition_details, publication_year, source_status
) VALUES
(
    'e4eebc99-9c0b-4ef8-bb6d-6bb9bd380a55',
    'الفقه الميسر في ضوء الكتاب والسنة',
    'نخبة من العلماء',
    'general',
    'مجمع الملك فهد لطباعة المصحف الشريف بالمدينة النبوية (1424 هـ)',
    NULL,
    'DEMO_DATA'
),
(
    'f5eebc99-9c0b-4ef8-bb6d-6bb9bd380a66',
    'الأصول من علم الأصول',
    'الشيخ محمد بن صالح العثيمين',
    'usul_fiqh',
    'دار ابن الجوزي (طبعة معتمدة)',
    NULL,
    'DEMO_DATA'
)
ON CONFLICT (id) DO NOTHING;

COMMIT;


-- Source: 04_match_function.sql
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

-- Source: 05_verification_audit.sql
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
GRANT INSERT ON public.chunk_status_log TO service_role;
GRANT USAGE, SELECT ON SEQUENCE public.chunk_status_log_id_seq TO service_role;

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
