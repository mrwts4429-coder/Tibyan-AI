# تِـبْـيـَان AI | Tibyan AI
### المنظومة الذكية للتشجير الفقهي الموثق والاختبار البصري التفاعلي

منصة تعليمية إسلامية تفاعلية تحول مباحث الفقه الإسلامي وأصول الفقه إلى **شجرات قرار تفاعلية بصرية** مع التزام صارم بالنزاهة العلمية وصفر اختلاق للمصادر، مدعومة بنظام استرجاع معرفي حقيقي (RAG)، ونموذج Gemini ونظام اختبارات بصري محمي بالكامل.

---

## 🌟 الميزات الجوهرية (Core Features)

1. **التشجير الفقهي المنطقي والتوجيه العربي (RTL Tree Layout):**
   - بناء شجرات قرار تفاعلية متعددة المستويات باستخدام React Flow ومحرك التخطيط `@dagrejs/dagre`؛ التخطيط الرأسي (`TB`) افتراضي ويمكن تبديله إلى الأفقي (`RL`).
   - تلوين منهجي للعقد: الأركان والشروط (أخضر زمردي)، الأحكام (ذهب عتيق)، والمبطلات والموانع (أحمر ياقوتي).
2. **النزاهة التوثيقية وصفر تلفيق ديني (Zero Religious Fabrication):**
   - استرجاع مقيد من المتون الفقهية المعتمدة (بدأنا بمتن *زاد المستقنع* وشرحه *الروض المربع* للإمام البهوتي - طبعة دار الوطن للنشر، تحقيق د. عبد الله بن عبد المحسن التركي).
   - توثيق الأدلة بنصها الحرفي مع الإشارة إلى رقم المجلد والصفحة بالمطبوع.
   - في حال غياب النص المعتمد، تُوسم العقدة بـ `SOURCE_UNAVAILABLE` دون أي افتراض.
3. **وضع الاختبار البصري الآمن (Masked Visual Quiz Mode):**
   - حجب نصوص وأدلة العقد المستهدفة للاختبار على الشجرة مع حماية مفاتيح الإجابات في الخادم.
   - التحقق السري الحصري من الخادم لمنع الغش وحظر هجمات إعادة الإرسال والتزوير.
4. **دفتر الأخطاء الذكي ولوحة الطالب (Student Mistakes Notebook):**
   - تسجيل تلقائي للمسائل غير المستوعبة لمراجعتها لاحقاً ومطابقتها بالصواب الفقهي المعتمد.
5. **معمارية تدعم المذاهب الأربعة (Multi-Madhhab Ready):**
   - دعم المذاهب الحنبلي، الشافعي، الحنفي، والمالكي، إضافة إلى الفقه العام وأصول الفقه.

---

## 🏗️ البنية التقنية (Tech Stack)

- **الواجهة الأمامية (Frontend):** React 18, Vite, TypeScript, Tailwind CSS (RTL), React Flow (`@xyflow/react`), `@dagrejs/dagre`, Zustand, Axios, Lucide Icons.
- **الخادم الخلفي (Backend):** Python 3.10+, FastAPI, Uvicorn, Pydantic V2, `google-genai` SDK, `PyJWT`.
- **توليد الشجرات:** `gemini-3.5-flash-lite` عبر Google Gen AI SDK.
- **قاعدة البيانات والتخزين المتجهي:** Supabase (PostgreSQL 15+ مع امتداد `pgvector` بأبعاد 1536، وتضمينات `gemini-embedding-001`).
- **الحماية والأمان:** تجريد الصلاحيات الصريح (`REVOKE` / `GRANT`)، سياسات `Row Level Security`، مشغلات `SECURITY DEFINER`، وفحص توقيعات JWKS.

---

## 🚀 دليل التشغيل المحلي (Local Development Setup)

### 1. إعداد الخادم الخلفي (Backend):
```bash
cd tibyan-backend

# إنشاء وتفعيل البيئة الافتراضية
python -m venv venv

# نظام Windows:
.\venv\Scripts\activate
# نظام Linux / macOS:
source venv/bin/activate

# تثبيت الاعتماديات
pip install -r requirements.txt

# إعداد ملف البيئة
# Windows PowerShell:
Copy-Item .env.example .env
# Linux / macOS:
cp .env.example .env
# (قم بإدخال GEMINI_API_KEY وبيانات مشروع Supabase الخاص بك)

# تشغيل الخادم
uvicorn app.main:app --reload --port 8000
```
- واجهة Swagger التوثيقية متاحة محلياً على: `http://localhost:8000/docs`

### 2. إعداد الواجهة الأمامية (Frontend):
```bash
cd tibyan-frontend

# تثبيت الاعتماديات
npm install

# إعداد ملف البيئة
# Windows PowerShell:
Copy-Item .env.example .env
# Linux / macOS:
cp .env.example .env

# تشغيل خادم التطوير
npm run dev
```
- المنصة متاحة على المتصفح عبر: `http://localhost:5173`

---

## 🗄️ ترحيلات قاعدة البيانات (Database Migrations Order)

عند إعداد مشروع Supabase جديد، نفّذ [ملف المخطط الموحد](supabase/schema.sql) مرة واحدة داخل SQL Editor.

لتحديث قاعدة موجودة، نفّذ `supabase/migrations/06_add_general_madhhab_values.sql` أولاً، وانتظر اكتماله، ثم نفّذ `supabase/migrations/07_seed_additional_reference_documents.sql` و`supabase/migrations/08_grant_chunk_audit_insert.sql`.

### استيراد فقرات الكتب

بعد تطبيق الترحيلين وإضافة `GEMINI_API_KEY` إلى `tibyan-backend/.env`، تحقّق من ملفات JSON:
```bash
cd tibyan-backend
python scripts/import_reference_chunks.py
```

ولرفعها مع تسجيل مسؤول الاستيراد:
```bash
python scripts/import_reference_chunks.py --upload --uploaded-by <ADMIN_USER_UUID>
```

تُرفع المقاطع دائماً بحالة `DEMO_DATA`. يجب على مسؤول آخر مراجعة كل مقطع وبيانات طبقته وصفحته قبل تحويله إلى `VERIFIED_CORPUS`.

---

## 🧪 تشغيل حزمة الاختبارات الآلية (Testing Suite)

```bash
cd tibyan-backend
pytest -v
```

آخر تشغيل محلي للحزمة اجتاز **90 اختباراً**. الحزمة تغطي:
- حظر تسرب الإجابات المحجوبة في ردود الـ API (`test_quiz_security.py`).
- منع هجمات إعادة الإرسال والتكرار (`test_quiz_security.py`).
- سلامة أبعاد التضمين 1536 بعداً وعتبات الـ RAG (`test_rag_embedding.py`).
- دقة تطبيع ومطابقة المصطلحات الفقهية العربية الحساسة وتفريق الهاء عن التاء المربوطة (`test_arabic_normalizer.py`).

فحص مخطط Supabase واتصال قاعدة البيانات الفعلي:
```bash
cd tibyan-backend
python scripts/check_supabase.py
```

---

## ☁️ النشر السحابي (Production Deployment)

- **الخادم الخلفي (Render):** يتم ربط المستودع واختيار بيئة `Docker` وتعيين المتغيرات من `tibyan-backend/.env.example`.
- **الواجهة الأمامية (Vercel):** يتم استيراد مجلد `tibyan-frontend` كـ `Vite Preset` وتعيين `VITE_API_BASE_URL` إلى أصل الخادم فقط (مثال: `https://tibyan-backend.vercel.app`) مع `VITE_SUPABASE_URL` و `VITE_SUPABASE_ANON_KEY`. يضيف العميل `/api/v1` تلقائياً.

---
© تِـبْـيـَان AI — جميع الحقوق محفوظة.
