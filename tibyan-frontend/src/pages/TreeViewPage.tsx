import React, { useState } from 'react';
import { Search, Sparkles, EyeOff, Award, RefreshCw, Loader2, BookOpen } from 'lucide-react';
import { KnowledgeFlow } from '../components/flow/KnowledgeFlow';
import { VisualQuizBar } from '../components/quiz/VisualQuizBar';
import { MiniQuizModal } from '../components/quiz/MiniQuizModal';
import { useTreeStore } from '../store/useTreeStore';
import { useQuizStore } from '../store/useQuizStore';
import { ErrorBanner } from '../components/common/ErrorBanner';

export const TreeViewPage: React.FC = () => {
  const { currentTree, selectedMadhhab, generateTree, loading, error: treeError } = useTreeStore();
  const { isQuizMode, startVisualQuiz, fetchMiniQuiz, exitQuizMode, error: quizError } = useQuizStore();
  
  const [topicQuery, setTopicQuery] = useState(currentTree?.topic || 'شروط الصلاة وأركانها');
  const [isMiniQuizOpen, setIsMiniQuizOpen] = useState(false);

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
      <div className="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3 bg-tibyan-navyCard p-4 rounded-2xl border border-tibyan-navyBorder shadow-xl">
        
        {/* Search Input */}
        <form onSubmit={handleGenerate} className="flex-1 flex items-center gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute right-3 top-3" />
            <input
              type="text"
              value={topicQuery}
              onChange={(e) => setTopicQuery(e.target.value)}
              placeholder="اكتب عنوان المسألة للتشجير..."
              className="w-full bg-tibyan-dark/90 border border-slate-700/80 rounded-xl pr-9 pl-3 py-2 text-xs text-white focus:outline-none focus:border-tibyan-gold"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="bg-tibyan-gold hover:bg-tibyan-goldDark disabled:opacity-50 text-slate-950 font-bold px-4 py-2 rounded-xl text-xs flex items-center gap-1.5 shadow transition-all shrink-0"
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
              className="bg-emerald-950/80 hover:bg-emerald-900 border border-emerald-500/40 text-emerald-200 font-bold px-3.5 py-2 rounded-xl text-xs flex items-center gap-2 transition-all shadow"
            >
              <EyeOff className="w-4 h-4 text-tibyan-emerald" />
              <span>بدء الاختبار البصري</span>
            </button>
          ) : (
            <button
              onClick={exitQuizMode}
              className="bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold px-3.5 py-2 rounded-xl text-xs transition-colors"
            >
              عرض الشجرة كاملة
            </button>
          )}

          <button
            onClick={handleOpenMiniQuiz}
            disabled={loading || !currentTree}
            className="bg-tibyan-navyCard hover:bg-slate-800 border border-tibyan-gold/40 text-tibyan-gold font-bold px-3.5 py-2 rounded-xl text-xs flex items-center gap-2 transition-all shadow"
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
        <KnowledgeFlow />
      ) : (
        <div className="text-center text-sm text-slate-400 bg-tibyan-navyCard border border-tibyan-navyBorder rounded-2xl py-24">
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
