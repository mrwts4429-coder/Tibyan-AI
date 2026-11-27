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
