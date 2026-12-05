import React, { useState } from 'react';
import { User, LogOut, ChevronDown } from 'lucide-react';
import { useAppStore } from '../../store/useAppStore';
import { MadhhabType } from '../../types';

interface HeaderProps {
  onOpenAuth: () => void;
  activeTab: 'home' | 'tree' | 'dashboard' | 'admin';
  setActiveTab: (tab: 'home' | 'tree' | 'dashboard' | 'admin') => void;
}

export const Header: React.FC<HeaderProps> = ({ onOpenAuth, activeTab, setActiveTab }) => {
  const { user, logout } = useAppStore();
  const { selectedMadhhab, setSelectedMadhhab } = useAppStore();
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  const madhhabLabels: Record<MadhhabType, string> = {
    hanbali: 'المذهب الحنبلي (المعتمد)',
    shafii: 'المذهب الشافعي',
    hanafi: 'المذهب الحنفي',
    maliki: 'المذهب المالكي',
    general: 'فقه عام',
    usul_fiqh: 'أصول الفقه',
  };
  const mobileTabs: Array<{ tab: HeaderProps['activeTab']; label: string }> = [
    { tab: 'home', label: 'الرئيسية' },
    { tab: 'tree', label: 'شجرة القرار' },
    { tab: 'dashboard', label: 'لوحة الطالب' },
  ];
  if (user?.is_admin) mobileTabs.push({ tab: 'admin', label: 'الإدارة' });

  return (
    <header className="sticky top-0 z-40 w-full bg-tibyan-navy text-white shadow-lg shadow-tibyan-navy/10">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 min-h-16 py-2 flex flex-wrap items-center justify-between gap-y-2">
        
        {/* Brand Logo */}
        <div 
          onClick={() => setActiveTab('home')}
          className="flex items-center gap-3 cursor-pointer group"
        >
          <div className="w-12 h-12 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center overflow-hidden group-hover:scale-105 transition-transform">
            <img src="/logo.png" alt="تبيان AI" className="w-full h-full object-contain" />
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="font-extrabold text-xl text-white tracking-wide">تِـبْـيـَان</span>
              <span className="text-xs font-bold px-1.5 py-0.5 rounded bg-tibyan-emerald/30 text-emerald-100 border border-tibyan-emerald/40">AI</span>
            </div>
            <p className="text-[10px] text-slate-300 font-medium">التشجير الفقهي الذكي الموثق</p>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="hidden md:flex items-center gap-1 bg-tibyan-navyCard/60 p-1 rounded-xl border border-tibyan-navyBorder">
          <button
            onClick={() => setActiveTab('home')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
              activeTab === 'home'
                ? 'bg-tibyan-emerald text-white shadow'
                : 'text-slate-300 hover:text-white hover:bg-white/10'
            }`}
          >
            الرئيسية
          </button>
          <button
            onClick={() => setActiveTab('tree')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
              activeTab === 'tree'
                ? 'bg-tibyan-emerald text-white shadow'
                : 'text-slate-300 hover:text-white hover:bg-white/10'
            }`}
          >
            شجرة القرار
          </button>
          <button
            onClick={() => setActiveTab('dashboard')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
              activeTab === 'dashboard'
                ? 'bg-tibyan-emerald text-white shadow'
                : 'text-slate-300 hover:text-white hover:bg-white/10'
            }`}
          >
            لوحة الطالب ودفتر الأخطاء
          </button>
          {user?.is_admin && (
            <button
              onClick={() => setActiveTab('admin')}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
                activeTab === 'admin'
                  ? 'bg-tibyan-emerald text-white shadow'
                  : 'text-slate-300 hover:text-white hover:bg-white/10'
              }`}
            >
              الإدارة
            </button>
          )}
        </nav>

        {/* Actions: Madhhab Selector & User Profile */}
        <div className="flex items-center gap-3">
          {/* Madhhab Selector */}
          <div className="relative">
            <button
              onClick={() => setIsDropdownOpen(!isDropdownOpen)}
              className="flex items-center gap-2 bg-white/10 border border-white/15 hover:border-tibyan-gold/70 text-xs text-slate-100 px-3 py-1.5 rounded-lg transition-all"
            >
              <span className="w-2 h-2 rounded-full bg-tibyan-emerald animate-pulse"></span>
              <span className="hidden sm:inline font-medium">{madhhabLabels[selectedMadhhab]}</span>
              <span className="sm:hidden font-medium">المذهب</span>
              <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
            </button>

            {isDropdownOpen && (
              <div className="absolute right-0 mt-2 w-56 max-w-[calc(100vw-2rem)] bg-white text-tibyan-navy border border-tibyan-navyBorder rounded-xl shadow-2xl py-1 z-50 text-xs">
                {(['hanbali', 'shafii', 'hanafi', 'maliki', 'general', 'usul_fiqh'] as MadhhabType[]).map((m) => (
                  <button
                    key={m}
                    onClick={() => {
                      setSelectedMadhhab(m);
                      setIsDropdownOpen(false);
                    }}
                    className={`w-full text-right px-4 py-2 hover:bg-[#F3F0E7] flex items-center justify-between ${
                      selectedMadhhab === m ? 'text-tibyan-emerald font-bold bg-emerald-50' : 'text-slate-600'
                    }`}
                  >
                    <span>{madhhabLabels[m]}</span>
                    {m === 'hanbali' && <span className="text-[10px] text-tibyan-emerald font-semibold">محقق</span>}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* User Profile / Auth */}
          {user ? (
            <div className="flex items-center gap-2">
              <button
                onClick={() => setActiveTab('dashboard')}
                className="flex items-center gap-2 bg-white/10 hover:bg-white/15 border border-white/15 px-2.5 py-1.5 rounded-lg text-xs text-white transition-colors"
              >
                <div className="w-6 h-6 rounded-full bg-tibyan-emerald/20 text-tibyan-emerald flex items-center justify-center font-bold">
                  {user.display_name.charAt(0)}
                </div>
                <span className="hidden sm:inline max-w-[100px] truncate">{user.display_name}</span>
              </button>
              <button
                onClick={logout}
                title="تسجيل الخروج"
                className="p-1.5 rounded-lg hover:bg-rose-950/60 text-slate-300 hover:text-rose-200 transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={onOpenAuth}
              className="flex items-center gap-1.5 bg-tibyan-gold hover:bg-tibyan-goldLight text-tibyan-navy font-bold px-3.5 py-1.5 rounded-lg text-xs shadow-md transition-all"
            >
              <User className="w-3.5 h-3.5" />
              <span>دخول / تسجيل</span>
            </button>
          )}
        </div>

        <nav className="md:hidden flex w-full items-center gap-1 overflow-x-auto rounded-xl bg-white/10 p-1" aria-label="التنقل الرئيسي">
          {mobileTabs.map(({ tab, label }) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`shrink-0 rounded-lg px-3 py-1.5 text-xs font-bold transition-colors ${
                activeTab === tab
                  ? 'bg-tibyan-emerald text-white'
                  : 'text-slate-200 hover:bg-white/10'
              }`}
            >
              {label}
            </button>
          ))}
        </nav>
      </div>
    </header>
  );
};
