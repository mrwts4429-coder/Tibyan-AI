import React, { useRef, useState } from 'react';
import { Handle } from '@xyflow/react';
import { HelpCircle, Send, CheckCircle2, XCircle, Loader2 } from 'lucide-react';
import { KnowledgeNodeData } from '../../../types';
import { getNodeHandlePositions } from '../layout';

export const MaskedQuizNode: React.FC<{ data: KnowledgeNodeData }> = ({ data }) => {
  const [inputVal, setInputVal] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const result = data.quizResult;
  const handles = getNodeHandlePositions(data.layoutDirection);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputVal.trim() || submitting || result) return;

    setSubmitting(true);
    try {
      await data.onVerifyAnswer?.(data.id, inputVal.trim());
    } finally {
      setSubmitting(false);
    }
  };

  const handleNodeClick = () => {
    if (result) {
      data.onSelectNode?.(data);
    } else {
      inputRef.current?.focus();
    }
  };

  return (
    <div
      onClick={handleNodeClick}
      className={`bg-white border-2 shadow-xl rounded-xl p-3.5 w-[280px] transition-all ${
      result?.is_correct
        ? 'border-tibyan-emerald bg-emerald-50'
        : result
        ? 'border-tibyan-ruby bg-rose-50'
        : 'border-tibyan-gold shadow-tibyan-gold/15 animate-pulse'
    }`}>
      <Handle type="target" position={handles.target} className="!bg-amber-400 w-3 h-3" />

      <div className="flex items-center justify-between mb-2">
        <span className="flex items-center gap-1.5 text-xs font-bold text-tibyan-goldDark bg-tibyan-gold/10 px-2 py-0.5 rounded-full border border-tibyan-gold/30">
          <HelpCircle className="w-3.5 h-3.5" />
          {data.category || 'موضع اختبار'}
        </span>
        {result?.is_correct && (
          <span className="flex items-center gap-1 text-xs text-tibyan-emerald font-bold">
            <CheckCircle2 className="w-3.5 h-3.5" /> إجابة صحيحة
          </span>
        )}
        {result && !result.is_correct && (
          <span className="flex items-center gap-1 text-xs text-tibyan-ruby font-bold">
            <XCircle className="w-3.5 h-3.5" /> مسجلة للمراجعة
          </span>
        )}
      </div>

      <p className="text-xs text-slate-600 font-medium mb-2.5">
        {data.prompt_question || 'ما هو هذا الحكم أو الشرط وفق المذهب؟'}
      </p>

      {data.isMasked && !result ? (
        <form onSubmit={handleSubmit} className="flex gap-1.5">
          <input
            ref={inputRef}
            type="text"
            dir="rtl"
            value={inputVal}
            onChange={(e) => setInputVal(e.target.value)}
            placeholder="اكتب إجابتك هنا..."
            disabled={submitting}
            aria-label="إجابتك على العقدة المحجوبة"
            className="flex-1 bg-[#FAF8F3] border border-tibyan-navyBorder rounded-lg px-2.5 py-1.5 text-xs text-tibyan-navy placeholder-slate-400 focus:outline-none focus:border-tibyan-emerald"
          />
          <button
            type="submit"
            disabled={submitting || !inputVal.trim()}
            className="bg-tibyan-emerald hover:bg-tibyan-emeraldDark disabled:opacity-50 text-white px-2.5 py-1.5 rounded-lg flex items-center justify-center gap-1.5 transition-colors"
          >
            {submitting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
            <span>تحقق</span>
          </button>
        </form>
      ) : (
        <div className="mt-1 text-xs font-semibold">
          <div>
            <span className="text-slate-400">إجابتك: </span>
            <span className="text-tibyan-navy">{result?.submitted_answer || inputVal}</span>
          </div>
          {result && !result.is_correct && (
            <div className="mt-1 text-tibyan-emerald">
              <span>الصواب: </span>
              <span>{result.correct_answer}</span>
            </div>
          )}
        </div>
      )}

      <Handle type="source" position={handles.source} className="!bg-amber-400 w-3 h-3" />
    </div>
  );
};
