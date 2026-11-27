import React, { useState, useEffect } from 'react';
import { Shield, BookOpen, Plus, CheckCircle, AlertTriangle, Layers, Loader2 } from 'lucide-react';
import { apiClient, getApiErrorMessage } from '../lib/api';
import { ErrorBanner } from '../components/common/ErrorBanner';

export const AdminPage: React.FC = () => {
  const [documents, setDocuments] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  
  // New Chunk Form
  const [chapter, setChapter] = useState('');
  const [volume, setVolume] = useState('1');
  const [pageNumber, setPageNumber] = useState('');
  const [content, setContent] = useState('');
  const [sourceStatus, setSourceStatus] = useState('VERIFIED_CORPUS');
  const [submitting, setSubmitting] = useState(false);
  const [successMsg, setSuccessMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const fetchDocs = async () => {
      try {
        const res = await apiClient.get('/rag/documents');
        setDocuments(res.data || []);
      } catch (err) {
        setErrorMsg(getApiErrorMessage(err, 'تعذر جلب المصادر'));
      }
    };
    fetchDocs();
  }, []);

  const handleAddChunk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!content.trim() || submitting) return;
    if (!documents[0]?.id) {
      setErrorMsg('لا يوجد مصدر مسجل لربط المقطع به. أضف كتاباً أولاً.');
      return;
    }
    setErrorMsg(null);

    setSubmitting(true);
    setSuccessMsg('');
    try {
      await apiClient.post('/admin/chunks', {
        document_id: documents[0].id,
        madhhab: 'hanbali',
        chapter: chapter || 'كتاب الصلاة',
        volume: parseInt(volume) || 1,
        page_number: parseInt(pageNumber) || 1,
        content: content.trim(),
        source_status: sourceStatus
      });
      setSuccessMsg('تمت فهرسة المقطع وتوليد متجه 1536 بعداً بنجاح في pgvector!');
      setContent('');
      setPageNumber('');
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'فشلت فهرسة المقطع'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 font-cairo">
      
      <ErrorBanner message={errorMsg} />

      {/* Admin Header */}
      <div className="bg-tibyan-navyCard border border-tibyan-gold/40 rounded-2xl p-6 shadow-xl flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-tibyan-gold/10 text-tibyan-gold flex items-center justify-center border border-tibyan-gold/30">
            <Shield className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white">لوحة الإدارة وضبط المراجع الفقهية المحققة</h1>
            <p className="text-xs text-slate-400">إدارة الكتب، فهرسة مقاطع المتون، وضبط حالات التوثيق (VERIFIED_CORPUS)</p>
          </div>
        </div>
        <span className="text-xs bg-tibyan-gold/20 text-tibyan-gold font-bold px-3 py-1 rounded-full border border-tibyan-gold/30">
          صلاحية مسؤول
        </span>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        
        {/* Reference Documents */}
        <div className="bg-tibyan-navyCard border border-tibyan-navyBorder rounded-2xl p-6 space-y-4">
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-tibyan-emerald" />
            <span>المصادر الفقهية المعتمدة في النظام</span>
          </h2>

          <div className="space-y-3">
            {documents.map((doc) => (
              <div key={doc.id} className="p-4 bg-tibyan-dark/70 rounded-xl border border-slate-800 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white">{doc.title}</span>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${
                    doc.source_status === 'VERIFIED_CORPUS'
                      ? 'bg-emerald-950 text-tibyan-emerald border border-emerald-500/30'
                      : 'bg-amber-950 text-amber-300 border border-amber-500/30'
                  }`}>
                    {doc.source_status}
                  </span>
                </div>
                <p className="text-xs text-slate-400">المؤلف: {doc.author}</p>
                <p className="text-[11px] text-slate-500 font-mono">{doc.edition_details}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Index New Chunk Form */}
        <div className="bg-tibyan-navyCard border border-tibyan-navyBorder rounded-2xl p-6 space-y-4">
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <Plus className="w-4 h-4 text-tibyan-gold" />
            <span>فهرسة وتضمين مقطع فقهي جديد (Embedding Indexer)</span>
          </h2>

          {successMsg && (
            <div className="p-3 bg-emerald-950/60 border border-emerald-500/40 text-emerald-300 text-xs rounded-xl flex items-center gap-2">
              <CheckCircle className="w-4 h-4 shrink-0" />
              <span>{successMsg}</span>
            </div>
          )}

          <form onSubmit={handleAddChunk} className="space-y-3 text-xs">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">الباب / الفصل الفقهي</label>
              <input
                type="text"
                value={chapter}
                onChange={(e) => setChapter(e.target.value)}
                placeholder="مثال: كتاب الصلاة - باب أركان الصلاة"
                className="w-full bg-tibyan-dark border border-slate-700 rounded-lg p-2 text-white focus:outline-none focus:border-tibyan-gold"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">المجلد / الجزء</label>
                <input
                  type="number"
                  value={volume}
                  onChange={(e) => setVolume(e.target.value)}
                  className="w-full bg-tibyan-dark border border-slate-700 rounded-lg p-2 text-white font-mono"
                />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">رقم الصفحة بالمطبوع</label>
                <input
                  type="number"
                  required
                  value={pageNumber}
                  onChange={(e) => setPageNumber(e.target.value)}
                  placeholder="مثال: 135"
                  className="w-full bg-tibyan-dark border border-slate-700 rounded-lg p-2 text-white font-mono"
                />
              </div>
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">حالة التوثيق (Source Status)</label>
              <select
                value={sourceStatus}
                onChange={(e) => setSourceStatus(e.target.value)}
                className="w-full bg-tibyan-dark border border-slate-700 rounded-lg p-2 text-white"
              >
                <option value="VERIFIED_CORPUS">VERIFIED_CORPUS (مطابق للطبعة المحققة المعتمدة)</option>
                <option value="DEMO_DATA">DEMO_DATA (عينة تجريبية مؤقتة)</option>
              </select>
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">نص المتن أو الشرح الفقهي</label>
              <textarea
                rows={4}
                required
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder="أدخل النص الأصلي بدقة متناهية..."
                className="w-full bg-tibyan-dark border border-slate-700 rounded-lg p-2.5 text-white font-amiri text-sm leading-relaxed"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full bg-tibyan-gold hover:bg-tibyan-goldDark text-slate-950 font-bold py-2.5 rounded-xl flex items-center justify-center gap-2 shadow-lg transition-all"
            >
              {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>توليد التضمين (1536 بعداً) والحفظ في pgvector</span>}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
