import React, { useState } from 'react';
import { BookOpen, Sparkles, Network, ShieldCheck, Trophy, ArrowLeft, Search, Layers, CheckCircle2 } from 'lucide-react';
import { useAppStore } from '../store/useAppStore';
import { MadhhabType } from '../types';

interface LandingPageProps {
  onStartExploring: (topic?: string) => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({ onStartExploring }) => {
  const [topicInput, setTopicInput] = useState('');
  const { selectedMadhhab, setSelectedMadhhab, generateTree, loading } = useAppStore();

  const handleSearchSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const query = topicInput.trim() || 'شروط الصلاة وأركانها';
    await generateTree(query, selectedMadhhab);
    onStartExploring(query);
  };

  const sampleTopics = [
    'شروط الصلاة وأركانها',
    'فروض الوضوء ونواقضه',
    'شروط وجوب صلاة الجمعة',
    'مبطلات الصيام ومفطراته',
  ];

  return (
    <div className="space-y-12 pb-16 font-cairo">
      
      {/* Hero Section */}
      <section className="relative pt-10 pb-12 text-center max-w-5xl mx-auto px-4">
        <img src="/logo.png" alt="شعار تبيان AI" className="w-44 h-28 object-contain mx-auto mb-4" />
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-tibyan-emerald/10 border border-tibyan-emerald/20 text-tibyan-emerald text-xs font-bold mb-6">
          <Sparkles className="w-4 h-4" />
          <span>منظومة الذكاء الاصطناعي الفقهية التوثيقية الأولى</span>
        </div>

        <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-tibyan-navy tracking-tight leading-tight">
          حول مباحث الفقه وأصوله إلى{' '}
          <span className="text-tibyan-emerald">
            شجرات قرار تفاعلية موثقة
          </span>
        </h1>

        <p className="mt-6 text-sm sm:text-base text-slate-600 max-w-2xl mx-auto leading-relaxed">
          استكشف المسائل الفقهية بتسلسل منطقي من الجذور إلى الفروع، طالع نصوص الأدلة من أمهات المتون الفقهية برقم الجزء والصفحة بالمطبوع، واختبر استيعابك عبر شاشات تفاعلية آمنة.
        </p>

        {/* Topic Input Generator */}
        <div className="mt-8 max-w-2xl mx-auto">
          <form onSubmit={handleSearchSubmit} className="relative flex items-center shadow-xl shadow-tibyan-navy/10 rounded-2xl bg-white border border-tibyan-navyBorder focus-within:border-tibyan-emerald transition-all p-1.5">
            <Search className="w-5 h-5 text-slate-400 mr-3 shrink-0" />
            <input
              type="text"
              value={topicInput}
              onChange={(e) => setTopicInput(e.target.value)}
              placeholder="اكتب أي مسألة فقهية (مثلاً: شروط وجوب صلاة الجماعة)..."
              className="flex-1 bg-transparent border-none text-tibyan-navy text-xs sm:text-sm placeholder-slate-400 focus:outline-none px-2"
            />
            <button
              type="submit"
              disabled={loading}
              className="bg-tibyan-emerald hover:bg-tibyan-emeraldDark text-white font-bold px-5 py-2.5 rounded-xl text-xs sm:text-sm flex items-center gap-2 shadow-lg transition-all"
            >
              <span>{loading ? 'جاري التشجير...' : 'تشجير المسألة'}</span>
              <ArrowLeft className="w-4 h-4" />
            </button>
          </form>

          {/* Quick Topics */}
          <div className="flex flex-wrap items-center justify-center gap-2 mt-4 text-xs">
            <span className="text-slate-500">موضوعات نموذجية:</span>
            {sampleTopics.map((top) => (
              <button
                key={top}
                onClick={async () => {
                  setTopicInput(top);
                  await generateTree(top, selectedMadhhab);
                  onStartExploring(top);
                }}
                className="bg-white hover:bg-emerald-50 text-slate-600 hover:text-tibyan-emerald px-2.5 py-1 rounded-lg border border-tibyan-navyBorder transition-colors"
              >
                {top}
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* Feature Highlights Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-10">
          <h2 className="text-2xl font-bold text-tibyan-navy">لماذا منصة «تبيان AI»؟</h2>
          <p className="text-xs text-slate-500 mt-1">أربعة أركان أساسية تضمن الأصالة المنهجية والفاعلية التعليمية</p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="p-6 rounded-2xl bg-white border border-tibyan-navyBorder hover:border-tibyan-gold/60 transition-all shadow-lg shadow-tibyan-navy/5">
            <div className="w-10 h-10 rounded-xl bg-tibyan-gold/15 text-tibyan-goldDark flex items-center justify-center mb-4 border border-tibyan-gold/30">
              <Network className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-base text-tibyan-navy mb-2">التشجير البصري العربي</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              تخطيط انسيابي من اليمين لليسار يربط الشروط، الأركان، الأحكام، والمبطلات بألوان إسلامية مميزة وتدرج دقيق.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-white border border-tibyan-navyBorder hover:border-tibyan-emerald/50 transition-all shadow-lg shadow-tibyan-navy/5">
            <div className="w-10 h-10 rounded-xl bg-tibyan-emerald/10 text-tibyan-emerald flex items-center justify-center mb-4 border border-tibyan-emerald/30">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-base text-tibyan-navy mb-2">صفر اختلاق للمراجع</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              استرجاع مقيد من كتب المتون المحققة (كالروض المربع طبعة دار الوطن) مع الإشارة الدقيقة لاسم الكتاب ورقم الصفحة بالمطبوع.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-white border border-tibyan-navyBorder hover:border-tibyan-gold/60 transition-all shadow-lg shadow-tibyan-navy/5">
            <div className="w-10 h-10 rounded-xl bg-amber-500/10 text-amber-400 flex items-center justify-center mb-4 border border-amber-500/30">
              <Trophy className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-base text-tibyan-navy mb-2">وضع الاختبار البصري الآمن</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              حجب العقد على الشجرة مع حماية مفاتيح الإجابات في الخادم لمنع الغش واختبار ملكة الاستحضار الفقهي.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-white border border-tibyan-navyBorder hover:border-tibyan-ruby/40 transition-all shadow-lg shadow-tibyan-navy/5">
            <div className="w-10 h-10 rounded-xl bg-tibyan-ruby/10 text-tibyan-ruby flex items-center justify-center mb-4 border border-tibyan-ruby/30">
              <Layers className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-base text-tibyan-navy mb-2">دفتر مراجعة الأخطاء</h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              تسجيل تلقائي للمسائل غير المستوعبة مع مقارنة إجابة الطالب بالصواب المعتمد في المذهب ومتابعة حلها.
            </p>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="max-w-5xl mx-auto px-4">
        <div className="p-8 sm:p-10 rounded-3xl bg-tibyan-navy border border-tibyan-gold/40 shadow-xl shadow-tibyan-navy/15 text-center">
          <h3 className="text-2xl font-bold text-white mb-3">ابدأ مدارسة فقهية بصرية متقنة الآن</h3>
          <p className="text-xs sm:text-sm text-slate-300 max-w-xl mx-auto mb-6 leading-relaxed">
            استفد من خلاصة الفقه الحنبلي في زاد المستقنع والروض المربع بشاشات سهلة الاستيعاب مدعومة بأحدث تقنيات RAG.
          </p>
          <button
            onClick={() => onStartExploring()}
            className="bg-tibyan-gold hover:bg-tibyan-goldLight text-tibyan-navy font-bold px-8 py-3 rounded-xl text-sm shadow-xl inline-flex items-center gap-2 transition-all"
          >
            <span>استكشاف شجرة شروط الصلاة</span>
            <ArrowLeft className="w-4 h-4" />
          </button>
        </div>
      </section>
    </div>
  );
};
