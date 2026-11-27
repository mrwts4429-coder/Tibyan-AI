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

COMMIT;
