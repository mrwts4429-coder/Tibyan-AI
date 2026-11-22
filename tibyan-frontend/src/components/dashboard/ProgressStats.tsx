import React from 'react';
import { Network, Trophy, CheckCircle, Flame } from 'lucide-react';
import { StudentProgress } from '../../types/auth';

interface ProgressStatsProps {
  stats: StudentProgress | null;
}

export const ProgressStats: React.FC<ProgressStatsProps> = ({ stats }) => {
  const cards = [
    {
      title: 'الشجرات الفقهية',
      value: stats?.trees_generated_count ?? 1,
      sub: 'مباحث تم تشجيرها',
      icon: Network,
      color: 'text-tibyan-gold',
      bg: 'bg-tibyan-gold/10',
      border: 'border-tibyan-gold/30',
    },
    {
      title: 'الاختبارات المنجزة',
      value: stats?.quizzes_taken_count ?? 1,
      sub: 'جلسات تقييم منتهية',
      icon: Trophy,
      color: 'text-tibyan-emerald',
      bg: 'bg-tibyan-emerald/10',
      border: 'border-tibyan-emerald/30',
    },
    {
      title: 'نسبة الدقة',
      value: `${stats?.accuracy_percentage ?? 100}%`,
      sub: 'صحة الإجابات الفقهية',
      icon: CheckCircle,
      color: 'text-emerald-400',
      bg: 'bg-emerald-950/60',
      border: 'border-emerald-500/30',
    },
    {
      title: 'أيام المواظبة',
      value: `${stats?.streak_days ?? 1} يوم`,
      sub: 'استمرارية المدارسة',
      icon: Flame,
      color: 'text-amber-400',
      bg: 'bg-amber-950/60',
      border: 'border-amber-500/30',
    },
  ];

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 font-cairo">
      {cards.map((card, idx) => {
        const Icon = card.icon;
        return (
          <div
            key={idx}
            className={`p-4 rounded-xl bg-tibyan-navyCard border ${card.border} shadow-lg shadow-black/20`}
          >
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs text-slate-400 font-semibold">{card.title}</span>
              <div className={`p-2 rounded-lg ${card.bg} ${card.color}`}>
                <Icon className="w-4 h-4" />
              </div>
            </div>
            <div className="text-2xl font-extrabold text-white font-mono">{card.value}</div>
            <div className="text-[11px] text-slate-400 mt-1">{card.sub}</div>
          </div>
        );
      })}
    </div>
  );
};
