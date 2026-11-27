import React, { useState, useEffect } from 'react';
import { User, Award, BookMarked, Network, Clock, ArrowLeft, Loader2 } from 'lucide-react';
import { ProgressStats } from '../components/dashboard/ProgressStats';
import { MistakesList } from '../components/dashboard/MistakesList';
import { useAuthStore } from '../store/useAuthStore';
import { useTreeStore } from '../store/useTreeStore';
import { apiClient, getApiErrorMessage } from '../lib/api';
import { ErrorBanner } from '../components/common/ErrorBanner';
import { StudentProgress, StudentMistake } from '../types/auth';
import { TreeResponse } from '../types/tree';

interface DashboardPageProps {
  onOpenTree: (treeId: string) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ onOpenTree }) => {
  const { user } = useAuthStore();
  const { fetchTree } = useTreeStore();
  
  const [progress, setProgress] = useState<StudentProgress | null>(null);
  const [mistakes, setMistakes] = useState<StudentMistake[]>([]);
  const [savedTrees, setSavedTrees] = useState<TreeResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const loadDashboardData = async () => {
      setLoading(true);
      try {
        setErrorMsg(null);
        const [progRes, mistRes, treesRes] = await Promise.all([
          apiClient.get<StudentProgress>('/dashboard/progress'),
          apiClient.get<{ mistakes: StudentMistake[] }>('/dashboard/mistakes'),
          apiClient.get<TreeResponse[]>('/trees/user/saved'),
        ]);

        if (progRes.data) setProgress(progRes.data);
        if (mistRes.data) setMistakes(mistRes.data.mistakes || []);
        if (treesRes.data) setSavedTrees(treesRes.data || []);
      } catch (err) {
        setErrorMsg(getApiErrorMessage(err, 'تعذر تحميل لوحة التحكم'));
      } finally {
        setLoading(false);
      }
    };

    loadDashboardData();
  }, []);

  const handleResolveMistake = async (mistakeId: string) => {
    try {
      await apiClient.patch(`/dashboard/mistakes/${mistakeId}/resolve`, { is_resolved: true });
      setMistakes(prev => prev.filter(m => m.id !== mistakeId));
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'تعذر تحديث الخطأ'));
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 font-cairo">
      
      <ErrorBanner message={errorMsg} />

      {/* Student Profile Header */}
      <div className="bg-tibyan-navyCard border border-tibyan-navyBorder rounded-2xl p-6 shadow-xl flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-tibyan-gold to-tibyan-goldDark flex items-center justify-center text-slate-950 font-extrabold text-xl shadow-lg">
            {user?.display_name.charAt(0) || 'ط'}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold text-white">{user?.display_name || 'طالب علم'}</h1>
              <span className="text-[11px] bg-tibyan-emerald/20 text-tibyan-emerald border border-tibyan-emerald/30 px-2 py-0.5 rounded-full font-bold">
                المذهب الحنبلي
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1">{user?.email || 'student@tibyan.ai'}</p>
          </div>
        </div>

        <div className="text-left">
          <span className="text-[11px] text-slate-400 block">حالة الحساب</span>
          <span className="text-xs font-bold text-tibyan-emerald">نشط - مسار الفقه الحنبلي</span>
        </div>
      </div>

      {/* Progress Cards */}
      <ProgressStats stats={progress} />

      {/* Mistakes Notebook */}
      <MistakesList
        mistakes={mistakes}
        onResolve={handleResolveMistake}
      />

      {/* Saved Trees Library */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Network className="w-4 h-4 text-tibyan-gold" />
            <span>شجراتك الفقهية المحفوظة ({savedTrees.length})</span>
          </h3>
        </div>

        {savedTrees.length === 0 ? (
          <div className="p-8 bg-tibyan-navyCard/40 border border-tibyan-navyBorder rounded-2xl text-center text-xs text-slate-400">
            لم تقم بحفظ أي شجرات بعد. ابدأ بتشجير مسألة فقهية جديدة!
          </div>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {savedTrees.map((tree) => (
              <div
                key={tree.tree_id}
                className="bg-tibyan-navyCard border border-tibyan-navyBorder rounded-xl p-4 hover:border-tibyan-gold/40 transition-all shadow-lg flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[11px] font-bold text-tibyan-gold bg-tibyan-gold/10 px-2 py-0.5 rounded-full">
                      {tree.madhhab === 'hanbali' ? 'حنبلي' : tree.madhhab}
                    </span>
                    <span className="text-[10px] text-slate-500 font-mono">
                      {tree.nodes.length} عقدة
                    </span>
                  </div>
                  <h4 className="text-sm font-bold text-white mb-2 line-clamp-1">{tree.topic}</h4>
                  <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                    تشجير منهجي مستند إلى نصوص المتون المعتمدة.
                  </p>
                </div>

                <button
                  onClick={() => onOpenTree(tree.tree_id)}
                  className="mt-4 w-full bg-slate-800 hover:bg-tibyan-gold hover:text-slate-950 text-slate-200 text-xs font-bold py-2 rounded-lg flex items-center justify-center gap-1.5 transition-all"
                >
                  <span>استعراض الشجرة</span>
                  <ArrowLeft className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
