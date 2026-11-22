import React, { useState } from 'react';
import { Handle, Position } from '@xyflow/react';
import { HelpCircle, Send, CheckCircle2, XCircle, Loader2 } from 'lucide-react';
import { KnowledgeNodeData } from '../../../types/tree';

export const MaskedQuizNode: React.FC<{ data: KnowledgeNodeData }> = ({ data }) => {
  const [inputVal, setInputVal] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submittedStatus, setSubmittedStatus] = useState<'idle' | 'correct' | 'incorrect'>('idle');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputVal.trim() || submitting || submittedStatus !== 'idle') return;

    setSubmitting(true);
    try {
      if (data.onVerifyAnswer && data.masked_node_id) {
        const isCorrect = await data.onVerifyAnswer(data.masked_node_id, inputVal.trim());
        setSubmittedStatus(isCorrect ? 'correct' : 'incorrect');
      }
    } catch {
      setSubmittedStatus('incorrect');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={`bg-tibyan-navyCard border-2 shadow-xl rounded-xl p-3.5 w-[280px] transition-all ${
      submittedStatus === 'correct' 
        ? 'border-tibyan-emerald bg-emerald-950/30' 
        : submittedStatus === 'incorrect'
        ? 'border-tibyan-ruby bg-rose-950/30'
        : 'border-amber-400/80 shadow-amber-400/10 animate-pulse'
    }`}>
      <Handle type="target" position={Position.Right} className="!bg-amber-400 w-3 h-3" />

      <div className="flex items-center justify-between mb-2">
        <span className="flex items-center gap-1.5 text-xs font-bold text-amber-300 bg-amber-950/60 px-2 py-0.5 rounded-full border border-amber-400/30">
          <HelpCircle className="w-3.5 h-3.5" />
          {data.category || 'موضع اختبار'}
        </span>
        {submittedStatus === 'correct' && (
          <span className="flex items-center gap-1 text-xs text-tibyan-emerald font-bold">
            <CheckCircle2 className="w-3.5 h-3.5" /> إجابة صحيحة
          </span>
        )}
        {submittedStatus === 'incorrect' && (
          <span className="flex items-center gap-1 text-xs text-tibyan-ruby font-bold">
            <XCircle className="w-3.5 h-3.5" /> مسجلة للمراجعة
          </span>
        )}
      </div>

      <p className="text-xs text-slate-300 font-medium mb-2.5">
        {data.prompt_question || 'ما هو هذا الحكم أو الشرط وفق المذهب؟'}
      </p>

      {submittedStatus === 'idle' ? (
        <form onSubmit={handleSubmit} className="flex gap-1.5">
          <input
            type="text"
            value={inputVal}
            onChange={(e) => setInputVal(e.target.value)}
            placeholder="اكتب إجابتك هنا..."
            disabled={submitting}
            className="flex-1 bg-tibyan-dark/90 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-tibyan-gold"
          />
          <button
            type="submit"
            disabled={submitting || !inputVal.trim()}
            className="bg-tibyan-gold hover:bg-tibyan-goldDark disabled:opacity-50 text-slate-900 px-2.5 py-1.5 rounded-lg flex items-center justify-center transition-colors"
          >
            {submitting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
          </button>
        </form>
      ) : (
        <div className="mt-1 text-xs font-semibold">
          <span className="text-slate-400">إجابتك: </span>
          <span className="text-white">{inputVal}</span>
        </div>
      )}

      <Handle type="source" position={Position.Left} className="!bg-amber-400 w-3 h-3" />
    </div>
  );
};
