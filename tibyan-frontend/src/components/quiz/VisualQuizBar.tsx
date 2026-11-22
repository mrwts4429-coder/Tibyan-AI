import React from 'react';
import { EyeOff, Trophy, CheckCircle, XCircle, ArrowLeft } from 'lucide-react';
import { useQuizStore } from '../../store/useQuizStore';

export const VisualQuizBar: React.FC = () => {
  const {
    isQuizMode,
    maskedNodesCount,
    completedNodesCount,
    currentScore,
    verificationResult,
    exitQuizMode
  } = useQuizStore();

  if (!isQuizMode) return null;

  const isFinished = completedNodesCount >= maskedNodesCount && maskedNodesCount > 0;

  return (
    <div className="w-full bg-gradient-to-r from-tibyan-navyCard via-slate-900 to-tibyan-navyCard border-b border-tibyan-gold/40 py-3 px-4 sm:px-6 shadow-xl font-cairo">
      <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
        
        {/* Left: Mode Title */}
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-amber-500/20 text-amber-300 flex items-center justify-center border border-amber-500/30">
            <EyeOff className="w-4 h-4 animate-pulse" />
          </div>
          <div>
            <h4 className="text-xs font-bold text-white flex items-center gap-1.5">
              <span>وضع الاختبار البصري التفاعلي</span>
              <span className="text-[10px] bg-amber-950 text-amber-300 px-2 py-0.5 rounded-full border border-amber-500/30">
                إجابات محجوبة
              </span>
            </h4>
            <p className="text-[11px] text-slate-400">انقر على العقد المحجوبة واكتب مسمى الحكم أو الشرط لاختبار استيعابك</p>
          </div>
        </div>

        {/* Center: Score & Progress */}
        <div className="flex items-center gap-6 text-xs">
          <div className="flex items-center gap-1.5 text-slate-300">
            <span className="text-slate-400">الإنجاز:</span>
            <span className="font-bold text-tibyan-emerald font-mono">{completedNodesCount} / {maskedNodesCount}</span>
          </div>

          <div className="flex items-center gap-1.5 text-slate-300">
            <Trophy className="w-4 h-4 text-tibyan-gold" />
            <span className="text-slate-400">النقاط:</span>
            <span className="font-bold text-tibyan-gold font-mono">{currentScore}</span>
          </div>
        </div>

        {/* Right: Last Action Feedback & Exit */}
        <div className="flex items-center gap-3">
          {verificationResult && (
            <div className={`hidden sm:flex items-center gap-1.5 text-xs font-bold px-3 py-1 rounded-lg ${
              verificationResult.is_correct
                ? 'bg-emerald-950/80 text-emerald-300 border border-emerald-500/40'
                : 'bg-rose-950/80 text-rose-300 border border-rose-500/40'
            }`}>
              {verificationResult.is_correct ? (
                <>
                  <CheckCircle className="w-3.5 h-3.5" />
                  <span>إجابة صحيحة بارك الله فيك!</span>
                </>
              ) : (
                <>
                  <XCircle className="w-3.5 h-3.5" />
                  <span>الصواب: {verificationResult.correct_answer}</span>
                </>
              )}
            </div>
          )}

          <button
            onClick={exitQuizMode}
            className="flex items-center gap-1 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold px-3 py-1.5 rounded-lg border border-slate-700 transition-colors"
          >
            <span>{isFinished ? 'إنهاء ومراجعة' : 'إنهاء الاختبار'}</span>
            <ArrowLeft className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
};
