-- Run this file separately, then run 07_seed_additional_reference_documents.sql.
-- New enum values cannot be used until this transaction has committed.
ALTER TYPE public.madhhab_enum ADD VALUE IF NOT EXISTS 'general';
ALTER TYPE public.madhhab_enum ADD VALUE IF NOT EXISTS 'usul_fiqh';
