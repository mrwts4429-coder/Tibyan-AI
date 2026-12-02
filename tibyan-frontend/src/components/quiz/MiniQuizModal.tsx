import React, { useState } from 'react';
import { X, CheckCircle2, XCircle, Award, BookOpen, Loader2 } from 'lucide-react';
import confetti from 'canvas-confetti';
import { useAppStore } from '../../store/useAppStore';

interface MiniQuizModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const MiniQuizModal: React.FC<MiniQuizModalProps> = ({ isOpen, onClose }) => {
  const { miniQuizData, miniQuizResults, submitMiniQuiz, loading } = useAppStore();
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, string>>({});

  if (!isOpen || !miniQuizData) return null;

  const handleSelectOption = (questionId: string, optionId: string) => {
    if (miniQuizResults) return; // Locked once submitted
    setSelectedAnswers(prev => ({ ...prev, [questionId]: optionId }));
  };

  const handleSubmit = async () => {
    const answers = Object.entries(selectedAnswers).map(([qId, optId]) => ({
      question_id: qId,
      selected_option_id: optId,
    }));
    const res = await submitMiniQuiz(answers);
    if (res && res.percentage >= 50) {
      confetti({ particleCount: 70, spread: 60, origin: { y: 0.6 } });
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-tibyan-navy/50 backdrop-blur-sm font-cairo">
      <div className="bg-[#FAF8F3] border border-tibyan-navyBorder rounded-2xl w-full max-w-2xl max-h-[85vh] flex flex-col shadow-2xl relative">
        
        {/* Header */}
        <div className="p-5 border-b border-tibyan-navyBorder flex items-center justify-between bg-white">
          <div className="flex items-center gap-2.5">
            <Award className="w-5 h-5 text-tibyan-gold" />
            <h2 className="text-base font-bold text-tibyan-navy">اختبار الاستيعاب الفقهي السريع (Mini Quiz)</h2>
          </div>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-500 hover:text-tibyan-navy hover:bg-[#F3F0E7]">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Questions Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
{miniQuizData.content_status !== 'VERIFIED_CORPUS' && (<div className="p-3 rounded-lg border border-amber-200 bg-amber-50 text-[11px] text-amber-800 leading-relaxed">{'\u0645\u062d\u062a\u0648\u0649 \u062a\u062c\u0631\u064a\u0628\u064a \u063a\u064a\u0631 \u0645\u0648\u062b\u0651\u0642: \u0647\u0630\u0647 \u0627\u0644\u0623\u0633\u0626\u0644\u0629 \u0646\u0645\u0627\u0630\u062c \u062a\u0648\u0636\u064a\u062d\u064a\u0629 \u0648\u0644\u064a\u0633\u062a \u0645\u0623\u062e\u0648\u0630\u0629 \u0645\u0646 \u0645\u0635\u062f\u0631 \u0645\u0648\u062b\u0651\u0642.'}</div>)}
          {miniQuizResults ? (
            /* Results View */
            <div className="space-y-6">
              <div className="text-center p-6 bg-white rounded-xl border border-tibyan-gold/40">
                <span className="text-xs text-tibyan-gold font-bold">النتيجة النهائية</span>
                <div className="text-3xl font-extrabold text-tibyan-navy mt-1">
                  {miniQuizResults.score} <span className="text-lg text-slate-400">/ {miniQuizResults.total}</span>
                </div>
                <div className="text-xs text-tibyan-emerald font-semibold mt-1">
                  نسبة الاستيعاب: {miniQuizResults.percentage}%
                </div>
              </div>

              {miniQuizResults.results.map((res, idx) => (
                <div key={res.question_id} className={`p-4 rounded-xl border ${
                  res.is_correct ? 'bg-emerald-950/20 border-emerald-500/40' : 'bg-rose-950/20 border-rose-500/40'
                }`}>
                  <div className="flex items-center gap-2 mb-2 font-bold text-xs text-tibyan-navy">
                    {res.is_correct ? (
                      <CheckCircle2 className="w-4 h-4 text-tibyan-emerald" />
                    ) : (
                      <XCircle className="w-4 h-4 text-tibyan-ruby" />
                    )}
                    <span>السؤال {idx + 1}</span>
                  </div>
                  <p className="text-xs text-slate-600 leading-relaxed mb-2">{res.explanation}</p>
                  {res.explanation_source === 'AI' && (
                    <p className="text-[10px] text-slate-500 mb-2">صياغة مساعدة بالذكاء الاصطناعي لتفسير معتمد، وليست فتوى.</p>
                  )}
                  {res.reference?.book_name && (
                    <div className="flex items-center gap-2 text-[11px] text-tibyan-goldDark border-t border-tibyan-navyBorder pt-1.5">
                      <BookOpen className="w-3.5 h-3.5" />
                      <span>{res.reference.book_name} (ص {res.reference.page_number})</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            /* Questions View */
            miniQuizData.questions.map((q, idx) => (
              <div key={q.question_id} className="bg-white p-4 rounded-xl border border-tibyan-navyBorder shadow-sm">
                <p className="text-xs text-tibyan-gold font-bold mb-1">السؤال {idx + 1}:</p>
                <h3 className="text-sm font-bold text-tibyan-navy mb-3.5">{q.question_text}</h3>

                <div className="space-y-2">
                  {q.options.map((opt) => {
                    const isSelected = selectedAnswers[q.question_id] === opt.option_id;
                    return (
                      <button
                        key={opt.option_id}
                        type="button"
                        onClick={() => handleSelectOption(q.question_id, opt.option_id)}
                        className={`w-full text-right p-3 rounded-lg border text-xs font-medium transition-all ${
                          isSelected
                            ? 'bg-emerald-50 border-tibyan-emerald text-tibyan-emerald font-bold'
                            : 'bg-[#FAF8F3] border-tibyan-navyBorder text-slate-600 hover:bg-emerald-50'
                        }`}
                      >
                        {opt.text}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-tibyan-navyBorder bg-white flex justify-between items-center">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-white hover:bg-[#F3F0E7] text-tibyan-navy text-xs font-bold rounded-lg border border-tibyan-navyBorder transition-colors"
          >
            إغلاق
          </button>

          {!miniQuizResults && (
            <button
              onClick={handleSubmit}
              disabled={loading || Object.keys(selectedAnswers).length < miniQuizData.questions.length}
              className="bg-tibyan-emerald hover:bg-tibyan-emeraldDark disabled:opacity-50 text-white font-bold px-6 py-2 rounded-lg text-xs flex items-center gap-2 shadow-lg transition-all"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>تسليم وتقييم الإجابات</span>}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
