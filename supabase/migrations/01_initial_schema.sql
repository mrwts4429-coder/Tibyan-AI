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
    CREATE TYPE madhhab_enum AS ENUM ('hanbali', 'shafii', 'hanafi', 'maliki');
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
