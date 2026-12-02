-- Run only after 06_add_general_madhhab_values.sql has completed.
INSERT INTO public.reference_documents (
    id, title, author, madhhab, edition_details, publication_year, source_status
)
SELECT
    'e4eebc99-9c0b-4ef8-bb6d-6bb9bd380a55',
    'الفقه الميسر في ضوء الكتاب والسنة',
    'نخبة من العلماء',
    'general',
    'مجمع الملك فهد لطباعة المصحف الشريف بالمدينة النبوية (1424 هـ)',
    NULL,
    'DEMO_DATA'
WHERE NOT EXISTS (
    SELECT 1 FROM public.reference_documents
    WHERE title = 'الفقه الميسر في ضوء الكتاب والسنة'
)
UNION ALL
SELECT
    'f5eebc99-9c0b-4ef8-bb6d-6bb9bd380a66',
    'الأصول من علم الأصول',
    'الشيخ محمد بن صالح العثيمين',
    'usul_fiqh',
    'دار ابن الجوزي (طبعة معتمدة)',
    NULL,
    'DEMO_DATA'
WHERE NOT EXISTS (
    SELECT 1 FROM public.reference_documents
    WHERE title = 'الأصول من علم الأصول'
)
ON CONFLICT (id) DO NOTHING;
