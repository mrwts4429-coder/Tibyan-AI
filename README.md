# تِـبْـيـَان AI | Tibyan AI
### المنظومة الذكية للتشجير الفقهي الموثق والاختبار البصري التفاعلي

منصة تعليمية إسلامية تفاعلية تحول مباحث الفقه الإسلامي وأصول الفقه إلى **شجرات قرار تفاعلية بصرية** مع التزام صارم بالنزاهة العلمية وصفر اختلاق للمصادر، مدعومة بنظام استرجاع معرفي حقيقي (RAG)، ونموذج Gemini ونظام اختبارات بصري محمي بالكامل.

---

## 🌟 الميزات الجوهرية (Core Features)

1. **التشجير الفقهي المنطقي والتوجيه العربي (RTL Tree Layout):**
   - بناء شجرات قرار تفاعلية باستخدام React Flow ومحرك التخطيط `@dagrejs/dagre` بالاتجاه من اليمين إلى اليسار (`rankdir: 'RL'`).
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
   - دعم المذهب الحنبلي، الشافعي، الحنفي، والمالكي.

---

## 🏗️ البنية التقنية (Tech Stack)

- **الواجهة الأمامية (Frontend):** React 18, Vite, TypeScript, Tailwind CSS (RTL), React Flow (`@xyflow/react`), `@dagrejs/dagre`, Zustand, Axios, Lucide Icons.
- **الخادم الخلفي (Backend):** Python 3.10+, FastAPI, Uvicorn, Pydantic V2, `google-genai` SDK, `PyJWT`, `slowapi`.
- **قاعدة البيانات والتخزين المتجهي:** Supabase (PostgreSQL 15+ مع امتداد `pgvector` بأبعاد 1536 متطابقة مع نموذج `gemini-embedding-001`).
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
cp .env.example .env

# تشغيل خادم التطوير
npm run dev
```
- المنصة متاحة على المتصفح عبر: `http://localhost:5173`

---

## 🗄️ ترحيلات قاعدة البيانات (Database Migrations Order)

عند إعداد مشروع Supabase جديد، قم بتطبيق الملفات الموجودة في مجلد `supabase/migrations/` داخل نافذة SQL Editor بالترتيب التالي:
1. `01_initial_schema.sql`: تعريف الأنواع، الجداول، وأبعاد متجهات `vector(1536)` مع فهرس HNSW.
2. `02_security_and_rls.sql`: تجريد الصلاحيات، تفعيل RLS، وتثبيت مشغل التسجيل الآمن `handle_new_user`.
3. `03_seed_data.sql`: بذر كتاب الروض المربع والكتب المعتمدة للمذاهب الأخرى.

---

## 🧪 تشغيل حزمة الاختبارات الآلية (Testing Suite)

```bash
cd tibyan-backend
pytest -v
```

الحزمة تغطي:
- حظر تسرب الإجابات المحجوبة في ردود الـ API (`test_quiz_security.py`).
- منع هجمات إعادة الإرسال والتكرار (`test_quiz_security.py`).
- سلامة أبعاد التضمين 1536 بعداً وعتبات الـ RAG (`test_rag_embedding.py`).
- دقة تطبيع ومطابقة المصطلحات الفقهية العربية الحساسة وتفريق الهاء عن التاء المربوطة (`test_arabic_normalizer.py`).

---

## ☁️ النشر السحابي (Production Deployment)

- **الخادم الخلفي (Render):** يتم ربط المستودع واختيار بيئة `Docker` وتعيين المتغيرات من `tibyan-backend/.env.example`.
- **الواجهة الأمامية (Vercel):** يتم استيراد مجلد `tibyan-frontend` كـ `Vite Preset` وتعيين `VITE_API_BASE_URL` و `VITE_SUPABASE_URL` و `VITE_SUPABASE_ANON_KEY`.

---
© {new Date().getFullYear()} تِـبْـيـَان AI — جميع الحقوق محفوظة لخدمة ونشر الفقه الإسلامي الميسر.
