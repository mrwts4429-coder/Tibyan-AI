import React from 'react';
import { BookMarked, Check, BookOpen, AlertCircle } from 'lucide-react';
import { StudentMistake } from '../../types';

interface MistakesListProps {
  mistakes: StudentMistake[];
  onResolve: (mistakeId: string) => void;
}

export const MistakesList: React.FC<MistakesListProps> = ({ mistakes, onResolve }) => {
  if (mistakes.length === 0) {
    return (
      <div className="bg-white border border-tibyan-navyBorder rounded-2xl p-8 text-center font-cairo shadow-sm">
        <div className="w-12 h-12 rounded-full bg-emerald-50 text-tibyan-emerald flex items-center justify-center mx-auto mb-3 border border-emerald-200">
          <BookMarked className="w-6 h-6" />
        </div>
        <h3 className="text-base font-bold text-tibyan-navy mb-1">دفتر الأخطاء خالٍ تماماً!</h3>
        <p className="text-xs text-slate-500">
          أحسنت! إما أنك أجبت عن جميع المسائل بصورة صحيحة أو تمت مراجعة كافة المسائل السابقة.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4 font-cairo">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-bold text-tibyan-navy flex items-center gap-2">
          <BookMarked className="w-4 h-4 text-tibyan-ruby" />
          <span>دفتر مراجعة المسائل الفقهية غير المستوعبة ({mistakes.length})</span>
        </h3>
        <span className="text-[11px] text-slate-500">راجع خطأك واضغط استوعبت للتحديث</span>
      </div>

      <div className="grid gap-3">
        {mistakes.map((m) => (
          <div
            key={m.id}
            className="p-4 rounded-xl bg-white border border-tibyan-navyBorder hover:border-tibyan-gold/60 transition-all shadow-md shadow-tibyan-navy/5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <span className="text-xs font-bold text-tibyan-goldDark bg-tibyan-gold/10 px-2.5 py-0.5 rounded-full border border-tibyan-gold/30">
                {m.topic}
              </span>
              <button
                onClick={() => onResolve(m.id)}
                className="flex items-center gap-1 bg-white hover:bg-emerald-50 text-slate-600 hover:text-tibyan-emerald border border-tibyan-navyBorder hover:border-emerald-300 text-xs px-2.5 py-1 rounded-lg transition-colors"
              >
                <Check className="w-3.5 h-3.5 text-tibyan-emerald" />
                <span>تمت المراجعة والاستيعاب</span>
              </button>
            </div>

            <div className="grid sm:grid-cols-2 gap-2 text-xs mb-3">
              <div className="bg-rose-50 border border-rose-200 p-2.5 rounded-lg">
                <span className="text-[11px] text-rose-700 font-semibold block mb-0.5">إجابتك السابقة:</span>
                <span className="text-rose-800 font-bold">{m.user_answer}</span>
              </div>
              <div className="bg-emerald-50 border border-emerald-200 p-2.5 rounded-lg">
                <span className="text-[11px] text-tibyan-emerald font-semibold block mb-0.5">الصواب المعتمد في المذهب:</span>
                <span className="text-emerald-800 font-bold">{m.correct_answer}</span>
              </div>
            </div>

            <p className="text-xs text-slate-600 leading-relaxed bg-[#FAF8F3] p-2.5 rounded-lg border border-tibyan-navyBorder mb-2">
              {m.explanation}
            </p>

            {m.book_name && (
              <div className="flex items-center justify-between text-[11px] text-slate-500 pt-1 border-t border-tibyan-navyBorder">
                <span className="flex items-center gap-1.5 text-tibyan-goldDark">
                  <BookOpen className="w-3.5 h-3.5" />
                  <span>المصدر: {m.book_name}</span>
                </span>
                {m.page_number && <span className="font-mono text-tibyan-emerald">ص {m.page_number}</span>}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
