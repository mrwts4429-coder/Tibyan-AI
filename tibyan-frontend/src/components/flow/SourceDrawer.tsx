import React from 'react';
import { X, BookOpen, Bookmark, ShieldCheck, AlertCircle, Quote } from 'lucide-react';
import { KnowledgeNodeData } from '../../types/tree';

interface SourceDrawerProps {
  node: KnowledgeNodeData | null;
  isOpen: boolean;
  onClose: () => void;
}

export const SourceDrawer: React.FC<SourceDrawerProps> = ({ node, isOpen, onClose }) => {
  if (!isOpen || !node) return null;

  return (
    <div className="fixed inset-y-0 left-0 z-50 w-full sm:w-[420px] bg-tibyan-navyCard border-r border-tibyan-navyBorder shadow-2xl flex flex-col font-cairo transition-all">
      {/* Header */}
      <div className="p-4 border-b border-tibyan-navyBorder flex items-center justify-between bg-tibyan-dark/60">
        <div className="flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-tibyan-gold" />
          <h2 className="text-base font-bold text-white">بطاقة التوثيق والدليل الفقهي</h2>
        </div>
        <button
          onClick={onClose}
          className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-5 space-y-5">
        {/* Verification Status Banner */}
        {node.source_status === 'VERIFIED_CORPUS' ? (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-emerald-950/60 border border-tibyan-emerald/40 text-emerald-300 text-xs font-semibold">
            <ShieldCheck className="w-4 h-4 shrink-0 text-tibyan-emerald" />
            <span>مصدر معتمد ومحقق من الطبعة المعتمدة لكتاب الروض المربع.</span>
          </div>
        ) : node.source_status === 'DEMO_DATA' ? (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-amber-950/60 border border-amber-500/40 text-amber-200 text-xs font-semibold">
            <AlertCircle className="w-4 h-4 shrink-0 text-amber-400" />
            <span>عينة تجريبية أولية - لم يتم تدقيق رقم الصفحة في الطبعة المحققة.</span>
          </div>
        ) : (
          <div className="flex items-center gap-2 p-3 rounded-lg bg-slate-800/80 border border-slate-700 text-slate-300 text-xs font-semibold">
            <AlertCircle className="w-4 h-4 shrink-0 text-slate-400" />
            <span>لم يُعثر على نص مباشر مطابق في القاعدة المعتمدة الحالية لهذه المسألة.</span>
          </div>
        )}

        {/* Node Heading */}
        <div>
          <span className="text-xs font-bold text-tibyan-gold bg-tibyan-gold/10 px-2.5 py-1 rounded-full border border-tibyan-gold/30">
            {node.category || 'مسألة فقهية'}
          </span>
          <h1 className="text-lg font-bold text-white mt-2 leading-relaxed">
            {node.label}
          </h1>
        </div>

        {/* Evidence Text */}
        {node.evidence ? (
          <div className="bg-tibyan-dark/80 rounded-xl p-4 border border-tibyan-navyBorder space-y-2">
            <div className="flex items-center gap-1.5 text-xs font-bold text-tibyan-gold">
              <Quote className="w-4 h-4" />
              <span>نص الدليل أو المتن التراثي:</span>
            </div>
            <p className="text-sm font-amiri text-slate-200 leading-loose italic bg-slate-900/40 p-3 rounded-lg border-r-2 border-tibyan-gold">
              "{node.evidence}"
            </p>
          </div>
        ) : (
          <div className="p-4 bg-slate-900/40 rounded-xl border border-slate-800 text-xs text-slate-400">
            لا يتوفر نص مقتبس مسجل لهذه العقدة حالياً.
          </div>
        )}

        {/* Book Attribution Metadata */}
        {node.source_status === 'VERIFIED_CORPUS' && node.book_name && (
          <div className="bg-slate-900/60 rounded-xl p-4 border border-tibyan-navyBorder space-y-3">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-300">
              <Bookmark className="w-4 h-4 text-tibyan-gold" />
              <span>بيانات المصدر والطبعة:</span>
            </div>
            <div className="text-xs space-y-1.5 text-slate-300">
              <div className="flex justify-between border-b border-slate-800 pb-1">
                <span className="text-slate-400">الكتاب المعتمد:</span>
                <span className="font-semibold text-white">{node.book_name}</span>
              </div>
              {node.volume && (
                <div className="flex justify-between border-b border-slate-800 pb-1">
                  <span className="text-slate-400">الجزء / المجلد:</span>
                  <span className="font-mono text-white">{node.volume}</span>
                </div>
              )}
              {node.page_number && (
                <div className="flex justify-between border-b border-slate-800 pb-1">
                  <span className="text-slate-400">رقم الصفحة بالمطبوع:</span>
                  <span className="font-mono text-tibyan-emerald font-bold">ص {node.page_number}</span>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-tibyan-navyBorder bg-tibyan-dark/40">
        <button
          onClick={onClose}
          className="w-full py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold rounded-lg transition-colors"
        >
          إغلاق النافذة
        </button>
      </div>
    </div>
  );
};
