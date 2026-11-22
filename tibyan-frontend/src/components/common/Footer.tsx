import React from 'react';
import { BookOpen, ShieldCheck, Heart } from 'lucide-react';

export const Footer: React.FC = () => {
  return (
    <footer className="w-full bg-tibyan-dark border-t border-tibyan-navyBorder py-8 mt-auto text-xs text-slate-400 font-cairo">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-4">
        
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-tibyan-gold/20 flex items-center justify-center text-tibyan-gold border border-tibyan-gold/30">
            <BookOpen className="w-4 h-4" />
          </div>
          <div>
            <p className="font-bold text-white text-sm">تبيان AI | Tibyan AI</p>
            <p className="text-[11px] text-slate-500">منظومة التشجير الفقهي الذكي والتقييم البصري المحمي</p>
          </div>
        </div>

        <div className="flex items-center gap-6 text-[11px]">
          <span className="flex items-center gap-1.5 text-slate-300">
            <ShieldCheck className="w-4 h-4 text-tibyan-emerald" />
            صفر تلفيق ديني مع توثيق أرقام الصفحات
          </span>
          <span>•</span>
          <span>جميع الحقوق محفوظة © {new Date().getFullYear()}</span>
        </div>
      </div>
    </footer>
  );
};
