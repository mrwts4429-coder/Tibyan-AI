import React from 'react';
import { EyeOff, Trophy, CheckCircle, XCircle, ArrowLeft } from 'lucide-react';
import { useAppStore } from '../../store/useAppStore';

export const VisualQuizBar: React.FC = () => {
  const {
    isQuizMode,
    maskedNodesCount,
    completedNodesCount,
    currentScore,
    verificationResult,
    exitQuizMode
  } = useAppStore();

  if (!isQuizMode) return null;

  const isFinished = completedNodesCount >= maskedNodesCount && maskedNodesCount > 0;

  return (
    <div className="w-full bg-white border border-tibyan-gold/40 rounded-2xl py-3 px-4 sm:px-6 shadow-sm font-cairo">
      <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
        
        {/* Left: Mode Title */}
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-tibyan-gold/15 text-tibyan-goldDark flex items-center justify-center border border-tibyan-gold/30">
            <EyeOff className="w-4 h-4 animate-pulse" />
          </div>
          <div>
            <h4 className="text-xs font-bold text-tibyan-navy flex items-center gap-1.5">
              <span>وضع الاختبار البصري التفاعلي</span>
              <span className="text-[10px] bg-tibyan-gold/10 text-tibyan-goldDark px-2 py-0.5 rounded-full border border-tibyan-gold/30">
                إجابات محجوبة
              </span>
            </h4>
            <p className="text-[11px] text-slate-500">اكتب إجابتك داخل العقد المحجوبة ثم اضغط «تحقق»</p>
          </div>
        </div>

        {/* Center: Score & Progress */}
        <div className="flex items-center gap-6 text-xs">
          <div className="flex items-center gap-1.5 text-slate-600">
            <span className="text-slate-500">الإنجاز:</span>
            <span className="font-bold text-tibyan-emerald font-mono">{completedNodesCount} / {maskedNodesCount}</span>
          </div>

          <div className="flex items-center gap-1.5 text-slate-600">
            <Trophy className="w-4 h-4 text-tibyan-gold" />
            <span className="text-slate-500">النقاط:</span>
            <span className="font-bold text-tibyan-gold font-mono">{currentScore}</span>
          </div>
        </div>

        {/* Right: Last Action Feedback & Exit */}
        <div className="flex items-center gap-3">
          {verificationResult && (
            <div className={`hidden sm:flex items-center gap-1.5 text-xs font-bold px-3 py-1 rounded-lg ${
              verificationResult.is_correct
                ? 'bg-emerald-50 text-tibyan-emerald border border-emerald-200'
                : 'bg-rose-50 text-rose-700 border border-rose-200'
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
            className="flex items-center gap-1 bg-tibyan-navy hover:bg-tibyan-emerald text-white text-xs font-bold px-3 py-1.5 rounded-lg transition-colors"
          >
            <span>{isFinished ? 'إنهاء ومراجعة' : 'إنهاء الاختبار'}</span>
            <ArrowLeft className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
};
