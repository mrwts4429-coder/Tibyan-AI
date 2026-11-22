import React from 'react';
import { BookMarked, Check, BookOpen, AlertCircle } from 'lucide-react';
import { StudentMistake } from '../../types/auth';

interface MistakesListProps {
  mistakes: StudentMistake[];
  onResolve: (mistakeId: string) => void;
}

export const MistakesList: React.FC<MistakesListProps> = ({ mistakes, onResolve }) => {
  if (mistakes.length === 0) {
    return (
      <div className="bg-tibyan-navyCard/60 border border-tibyan-navyBorder rounded-2xl p-8 text-center font-cairo">
        <div className="w-12 h-12 rounded-full bg-emerald-950/60 text-tibyan-emerald flex items-center justify-center mx-auto mb-3 border border-emerald-500/30">
          <BookMarked className="w-6 h-6" />
        </div>
        <h3 className="text-base font-bold text-white mb-1">دفتر الأخطاء خالٍ تماماً!</h3>
        <p className="text-xs text-slate-400">
          أحسنت! إما أنك أجبت عن جميع المسائل بصورة صحيحة أو تمت مراجعة كافة المسائل السابقة.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4 font-cairo">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <BookMarked className="w-4 h-4 text-tibyan-ruby" />
          <span>دفتر مراجعة المسائل الفقهية غير المستوعبة ({mistakes.length})</span>
        </h3>
        <span className="text-[11px] text-slate-400">راجع خطأك واضغط استوعبت للتحديث</span>
      </div>

      <div className="grid gap-3">
        {mistakes.map((m) => (
          <div
            key={m.id}
            className="p-4 rounded-xl bg-tibyan-navyCard border border-tibyan-navyBorder hover:border-tibyan-gold/40 transition-all shadow-lg"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <span className="text-xs font-bold text-tibyan-gold bg-tibyan-gold/10 px-2.5 py-0.5 rounded-full border border-tibyan-gold/30">
                {m.topic}
              </span>
              <button
                onClick={() => onResolve(m.id)}
                className="flex items-center gap-1 bg-slate-800 hover:bg-emerald-900/60 text-slate-300 hover:text-emerald-200 border border-slate-700 hover:border-emerald-500/50 text-xs px-2.5 py-1 rounded-lg transition-colors"
              >
                <Check className="w-3.5 h-3.5 text-tibyan-emerald" />
                <span>تمت المراجعة والاستيعاب</span>
              </button>
            </div>

            <div className="grid sm:grid-cols-2 gap-2 text-xs mb-3">
              <div className="bg-rose-950/30 border border-rose-500/30 p-2.5 rounded-lg">
                <span className="text-[11px] text-rose-300 font-semibold block mb-0.5">إجابتك السابقة:</span>
                <span className="text-rose-200 font-bold">{m.user_answer}</span>
              </div>
              <div className="bg-emerald-950/30 border border-emerald-500/30 p-2.5 rounded-lg">
                <span className="text-[11px] text-emerald-300 font-semibold block mb-0.5">الصواب المعتمد في المذهب:</span>
                <span className="text-emerald-200 font-bold">{m.correct_answer}</span>
              </div>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed bg-slate-900/60 p-2.5 rounded-lg border border-slate-800/80 mb-2">
              {m.explanation}
            </p>

            {m.book_name && (
              <div className="flex items-center justify-between text-[11px] text-slate-400 pt-1 border-t border-slate-800/80">
                <span className="flex items-center gap-1.5 text-tibyan-goldLight">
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
