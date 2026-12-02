import React, { useState } from 'react';
import { Search, EyeOff, Award, RefreshCw, Loader2 } from 'lucide-react';
import { KnowledgeFlow } from '../components/flow/KnowledgeFlow';
import { VisualQuizBar } from '../components/quiz/VisualQuizBar';
import { MiniQuizModal } from '../components/quiz/MiniQuizModal';
import { useAppStore } from '../store/useAppStore';
import { ErrorBanner } from '../components/common/ErrorBanner';
import type { TreeLayoutDirection } from '../types';

export const TreeViewPage: React.FC = () => {
  const { currentTree, selectedMadhhab, generateTree, loading, error: treeError } = useAppStore();
  const { isQuizMode, startVisualQuiz, fetchMiniQuiz, exitQuizMode, error: quizError } = useAppStore();
  
  const [topicQuery, setTopicQuery] = useState(currentTree?.topic || 'شروط الصلاة وأركانها');
  const [isMiniQuizOpen, setIsMiniQuizOpen] = useState(false);
  const [layoutDirection, setLayoutDirection] = useState<TreeLayoutDirection>('TB');

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topicQuery.trim() || loading) return;
    exitQuizMode();
    await generateTree(topicQuery.trim(), selectedMadhhab);
  };

  const handleStartVisualQuiz = async () => {
    if (!currentTree) return;
    await startVisualQuiz(currentTree.tree_id);
  };

  const handleOpenMiniQuiz = async () => {
    if (!currentTree) return;
    await fetchMiniQuiz(currentTree.tree_id);
    setIsMiniQuizOpen(true);
  };

  return (
    <div className="space-y-4 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 font-cairo">
      
      {/* Top Search & Actions Bar */}
      <div className="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3 bg-white p-4 rounded-2xl border border-tibyan-navyBorder shadow-lg shadow-tibyan-navy/5">
        
        {/* Search Input */}
        <form onSubmit={handleGenerate} className="flex-1 flex items-center gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute right-3 top-3" />
            <input
              type="text"
              value={topicQuery}
              onChange={(e) => setTopicQuery(e.target.value)}
              placeholder="اكتب عنوان المسألة للتشجير..."
              className="w-full bg-[#FAF8F3] border border-tibyan-navyBorder rounded-xl pr-9 pl-3 py-2 text-xs text-tibyan-navy placeholder:text-slate-400 focus:outline-none focus:border-tibyan-emerald"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="bg-tibyan-emerald hover:bg-tibyan-emeraldDark disabled:opacity-50 text-white font-bold px-4 py-2 rounded-xl text-xs flex items-center gap-1.5 shadow transition-all shrink-0"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
            <span>{loading ? 'جاري التوليد...' : 'تحديث الشجرة'}</span>
          </button>
        </form>

        {/* Quiz Actions */}
        <div className="flex items-center gap-2 shrink-0">
          {!isQuizMode ? (
            <button
              onClick={handleStartVisualQuiz}
              disabled={loading || !currentTree}
              className="bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-tibyan-emerald font-bold px-3.5 py-2 rounded-xl text-xs flex items-center gap-2 transition-all shadow-sm"
            >
              <EyeOff className="w-4 h-4 text-tibyan-emerald" />
              <span>بدء الاختبار البصري</span>
            </button>
          ) : (
            <button
              onClick={exitQuizMode}
              className="bg-tibyan-navy hover:bg-slate-700 text-white font-bold px-3.5 py-2 rounded-xl text-xs transition-colors"
            >
              عرض الشجرة كاملة
            </button>
          )}

          <button
            type="button"
            onClick={() => setLayoutDirection((direction) => direction === 'TB' ? 'RL' : 'TB')}
            aria-label={layoutDirection === 'TB' ? 'التبديل إلى التخطيط الأفقي' : 'التبديل إلى التخطيط الرأسي'}
            className="bg-white hover:bg-[#F3F0E7] text-tibyan-navy border border-tibyan-navyBorder font-bold px-3 py-2 rounded-xl text-xs transition-colors"
          >
            {layoutDirection === 'TB' ? 'تخطيط رأسي' : 'تخطيط أفقي'}
          </button>

          <button
            onClick={handleOpenMiniQuiz}
            disabled={loading || !currentTree}
            className="bg-[#FCF8ED] hover:bg-[#F5EEDC] border border-tibyan-gold/50 text-tibyan-goldDark font-bold px-3.5 py-2 rounded-xl text-xs flex items-center gap-2 transition-all shadow-sm"
          >
            <Award className="w-4 h-4 text-tibyan-gold" />
            <span>اختبار قصير (Mini Quiz)</span>
          </button>
        </div>
      </div>

      <ErrorBanner message={treeError || quizError} />

      {/* Visual Quiz Active Bar */}
      <VisualQuizBar />

      {/* Interactive Flow Canvas */}
      {currentTree ? (
        <KnowledgeFlow layoutDirection={layoutDirection} />
      ) : (
        <div className="text-center text-sm text-slate-500 bg-white border border-tibyan-navyBorder rounded-2xl py-24 shadow-sm">
          اكتب مسألة فقهية في الأعلى واضغط «تحديث الشجرة» لتوليد الشجرة.
        </div>
      )}

      {/* Mini Quiz Modal */}
      <MiniQuizModal
        isOpen={isMiniQuizOpen}
        onClose={() => setIsMiniQuizOpen(false)}
      />
    </div>
  );
};
