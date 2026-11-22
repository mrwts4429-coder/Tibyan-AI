import React from 'react';
import { AlertTriangle, BookCheck } from 'lucide-react';

export const DisclaimerBanner: React.FC = () => {
  return (
    <aside aria-label="تنبيه شرعي" className="bg-tibyan-navyCard/90 border-b border-tibyan-navyBorder/80 py-2 px-4 text-xs">
      <div className="max-w-7xl mx-auto flex items-center justify-between gap-3 text-slate-300">
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-tibyan-gold shrink-0" />
          <p className="leading-snug">
            <strong className="text-tibyan-gold font-bold">تنبيه شرعي وتعليمي:</strong> منصة «تبيان AI» أداة تعليمية لمدارسة الفقه وأصوله بصرياً، وليست مرجعاً لإصدار الفتاوى. يُرجع في الفتوى للهيئات والعلماء المعتمدين.
          </p>
        </div>
        <div className="hidden lg:flex items-center gap-1.5 text-tibyan-emeraldLight bg-emerald-950/60 px-2.5 py-0.5 rounded-full border border-emerald-500/30 text-[11px] whitespace-nowrap">
          <BookCheck className="w-3.5 h-3.5" />
          <span>المتون موثقة بالطبعات المعتمدة</span>
        </div>
      </div>
    </aside>
  );
};
