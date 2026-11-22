import React, { useState } from 'react';
import { BookOpen, Sparkles, User, LogOut, Shield, ChevronDown } from 'lucide-react';
import { useAuthStore } from '../../store/useAuthStore';
import { useTreeStore } from '../../store/useTreeStore';
import { MadhhabType } from '../../types/tree';

interface HeaderProps {
  onOpenAuth: () => void;
  activeTab: 'home' | 'tree' | 'dashboard' | 'admin';
  setActiveTab: (tab: 'home' | 'tree' | 'dashboard' | 'admin') => void;
}

export const Header: React.FC<HeaderProps> = ({ onOpenAuth, activeTab, setActiveTab }) => {
  const { user, logout } = useAuthStore();
  const { selectedMadhhab, setSelectedMadhhab } = useTreeStore();
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  const madhhabLabels: Record<MadhhabType, string> = {
    hanbali: 'المذهب الحنبلي (المعتمد)',
    shafii: 'المذهب الشافعي',
    hanafi: 'المذهب الحنفي',
    maliki: 'المذهب المالكي',
  };

  return (
    <header className="sticky top-0 z-40 w-full bg-tibyan-navy/90 backdrop-blur-md border-b border-tibyan-navyBorder">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        
        {/* Brand Logo */}
        <div 
          onClick={() => setActiveTab('home')}
          className="flex items-center gap-3 cursor-pointer group"
        >
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-tibyan-gold to-tibyan-goldDark flex items-center justify-center shadow-lg shadow-tibyan-gold/20 group-hover:scale-105 transition-transform">
            <BookOpen className="w-5 h-5 text-slate-950 font-bold" />
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="font-extrabold text-xl text-white tracking-wide">تِـبْـيـَان</span>
              <span className="text-xs font-bold px-1.5 py-0.5 rounded bg-tibyan-emerald/20 text-tibyan-emeraldLight border border-tibyan-emerald/30">AI</span>
            </div>
            <p className="text-[10px] text-slate-400 font-medium">التشجير الفقهي الذكي الموثق</p>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="hidden md:flex items-center gap-1 bg-tibyan-navyCard/60 p-1 rounded-xl border border-tibyan-navyBorder">
          <button
            onClick={() => setActiveTab('home')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
              activeTab === 'home'
                ? 'bg-tibyan-gold text-slate-950 shadow'
                : 'text-slate-300 hover:text-white hover:bg-slate-800/60'
            }`}
          >
            الرئيسية
          </button>
          <button
            onClick={() => setActiveTab('tree')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
              activeTab === 'tree'
                ? 'bg-tibyan-gold text-slate-950 shadow'
                : 'text-slate-300 hover:text-white hover:bg-slate-800/60'
            }`}
          >
            شجرة القرار
          </button>
          <button
            onClick={() => setActiveTab('dashboard')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
              activeTab === 'dashboard'
                ? 'bg-tibyan-gold text-slate-950 shadow'
                : 'text-slate-300 hover:text-white hover:bg-slate-800/60'
            }`}
          >
            لوحة الطالب ودفتر الأخطاء
          </button>
          {user?.is_admin && (
            <button
              onClick={() => setActiveTab('admin')}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
                activeTab === 'admin'
                  ? 'bg-tibyan-gold text-slate-950 shadow'
                  : 'text-slate-300 hover:text-white hover:bg-slate-800/60'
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
              className="flex items-center gap-2 bg-tibyan-navyCard border border-tibyan-navyBorder hover:border-tibyan-gold/60 text-xs text-slate-200 px-3 py-1.5 rounded-lg transition-all"
            >
              <span className="w-2 h-2 rounded-full bg-tibyan-emerald animate-pulse"></span>
              <span className="hidden sm:inline font-medium">{madhhabLabels[selectedMadhhab]}</span>
              <span className="sm:hidden font-medium">المذهب</span>
              <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
            </button>

            {isDropdownOpen && (
              <div className="absolute left-0 mt-2 w-56 bg-tibyan-navyCard border border-tibyan-navyBorder rounded-xl shadow-2xl py-1 z-50 text-xs">
                {(['hanbali', 'shafii', 'hanafi', 'maliki'] as MadhhabType[]).map((m) => (
                  <button
                    key={m}
                    onClick={() => {
                      setSelectedMadhhab(m);
                      setIsDropdownOpen(false);
                    }}
                    className={`w-full text-right px-4 py-2 hover:bg-slate-800 flex items-center justify-between ${
                      selectedMadhhab === m ? 'text-tibyan-gold font-bold bg-slate-800/40' : 'text-slate-300'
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
                className="flex items-center gap-2 bg-slate-800/60 hover:bg-slate-800 border border-slate-700/80 px-2.5 py-1.5 rounded-lg text-xs text-white transition-colors"
              >
                <div className="w-6 h-6 rounded-full bg-tibyan-emerald/20 text-tibyan-emerald flex items-center justify-center font-bold">
                  {user.display_name.charAt(0)}
                </div>
                <span className="hidden sm:inline max-w-[100px] truncate">{user.display_name}</span>
              </button>
              <button
                onClick={logout}
                title="تسجيل الخروج"
                className="p-1.5 rounded-lg hover:bg-rose-950/60 text-slate-400 hover:text-tibyan-ruby transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={onOpenAuth}
              className="flex items-center gap-1.5 bg-gradient-to-r from-tibyan-gold to-tibyan-goldDark hover:brightness-110 text-slate-950 font-bold px-3.5 py-1.5 rounded-lg text-xs shadow-md transition-all"
            >
              <User className="w-3.5 h-3.5" />
              <span>دخول / تسجيل</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
};
