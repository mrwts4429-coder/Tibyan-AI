import React from 'react';
import { X, BookOpen, Bookmark, ShieldCheck, AlertCircle, Quote } from 'lucide-react';
import { KnowledgeNodeData } from '../../types';

interface SourceDrawerProps {
  node: KnowledgeNodeData | null;
  isOpen: boolean;
  onClose: () => void;
}

export const SourceDrawer: React.FC<SourceDrawerProps> = ({ node, isOpen, onClose }) => {
  if (!isOpen || !node) return null;

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full sm:w-[420px] bg-[#FAF8F3] border-l border-tibyan-navyBorder shadow-2xl flex flex-col font-cairo transition-all">
      {/* Header */}
      <div className="p-4 border-b border-tibyan-navyBorder flex items-center justify-between bg-white">
        <div className="flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-tibyan-gold" />
          <h2 className="text-base font-bold text-tibyan-navy">بطاقة التوثيق والدليل الفقهي</h2>
        </div>
        <button
          onClick={onClose}
          className="p-1 rounded-lg hover:bg-[#F3F0E7] text-slate-500 hover:text-tibyan-navy transition-colors"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-5 space-y-5">
        {/* Verification Status Banner */}
        {node.source_status === 'VERIFIED_CORPUS' ? (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-tibyan-emerald text-xs font-semibold">
            <ShieldCheck className="w-4 h-4 shrink-0 text-tibyan-emerald" />
            <span>
              مصدر معتمد ومحقق من الطبعة المعتمدة لكتاب {node.book_name || 'المصدر المذكور'}.
            </span>
          </div>
        ) : node.source_status === 'DEMO_DATA' ? (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-xs font-semibold">
            <AlertCircle className="w-4 h-4 shrink-0 text-amber-400" />
            <span>عينة تجريبية أولية - لم يتم تدقيق رقم الصفحة في الطبعة المحققة.</span>
          </div>
        ) : (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-white border border-tibyan-navyBorder text-slate-600 text-xs font-semibold">
            <AlertCircle className="w-4 h-4 shrink-0 text-slate-400" />
            <span>لم يُعثر على نص مباشر مطابق في القاعدة المعتمدة الحالية لهذه المسألة.</span>
          </div>
        )}

        {/* Node Heading */}
        <div>
          <span className="text-xs font-bold text-tibyan-gold bg-tibyan-gold/10 px-2.5 py-1 rounded-full border border-tibyan-gold/30">
            {node.category || 'مسألة فقهية'}
          </span>
          <h1 className="text-lg font-bold text-tibyan-navy mt-2 leading-relaxed">
            {node.label}
          </h1>
        </div>

        {/* Evidence Text */}
        {node.evidence ? (
          <div className="bg-white rounded-xl p-4 border border-tibyan-navyBorder space-y-2 shadow-sm">
            <div className="flex items-center gap-1.5 text-xs font-bold text-tibyan-gold">
              <Quote className="w-4 h-4" />
              <span>نص الدليل أو المتن التراثي:</span>
            </div>
            <p className="text-sm font-amiri text-tibyan-navy leading-loose italic bg-[#FAF8F3] p-3 rounded-lg border-r-2 border-tibyan-gold">
              "{node.evidence}"
            </p>
          </div>
        ) : (
          <div className="p-4 bg-white rounded-xl border border-tibyan-navyBorder text-xs text-slate-500">
            لا يتوفر نص مقتبس مسجل لهذه العقدة حالياً.
          </div>
        )}

        {/* Book Attribution Metadata */}
        {node.source_status === 'VERIFIED_CORPUS' && node.book_name && (
          <div className="bg-white rounded-xl p-4 border border-tibyan-navyBorder space-y-3 shadow-sm">
            <div className="flex items-center gap-2 text-xs font-bold text-tibyan-navy">
              <Bookmark className="w-4 h-4 text-tibyan-gold" />
              <span>بيانات المصدر والطبعة:</span>
            </div>
            <div className="text-xs space-y-1.5 text-slate-600">
              <div className="flex justify-between border-b border-tibyan-navyBorder pb-1">
                <span className="text-slate-400">الكتاب المعتمد:</span>
                <span className="font-semibold text-tibyan-navy">{node.book_name}</span>
              </div>
              {node.volume && (
                <div className="flex justify-between border-b border-tibyan-navyBorder pb-1">
                  <span className="text-slate-400">الجزء / المجلد:</span>
                  <span className="font-mono text-tibyan-navy">{node.volume}</span>
                </div>
              )}
              {node.page_number && (
                <div className="flex justify-between border-b border-tibyan-navyBorder pb-1">
                  <span className="text-slate-400">رقم الصفحة بالمطبوع:</span>
                  <span className="font-mono text-tibyan-emerald font-bold">ص {node.page_number}</span>
                </div>
              )}
              {node.source_chunk_id && (
                <div className="flex justify-between gap-3 pt-1">
                  <span className="text-slate-400 shrink-0">معرّف المقطع:</span>
                  <span className="font-mono text-[10px] text-slate-400 break-all text-left">
                    {node.source_chunk_id}
                  </span>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-tibyan-navyBorder bg-white">
        <button
          onClick={onClose}
          className="w-full py-2 bg-tibyan-navy hover:bg-tibyan-emerald text-white text-xs font-bold rounded-lg transition-colors"
        >
          إغلاق النافذة
        </button>
      </div>
    </div>
  );
};
