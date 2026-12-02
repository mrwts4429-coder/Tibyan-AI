import React, { useState } from 'react';
import { X, Mail, Lock, User, Loader2, ArrowRight } from 'lucide-react';
import { useAppStore } from '../../store/useAppStore';

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const AuthModal: React.FC<AuthModalProps> = ({ isOpen, onClose }) => {
  const [mode, setMode] = useState<'login' | 'signup'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  
  const { loginWithEmail, signUpWithEmail, loginWithGoogle, loading, error } = useAppStore();

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (mode === 'login') {
      const ok = await loginWithEmail(email, password);
      if (ok) onClose();
    } else {
      const ok = await signUpWithEmail(email, password, name);
      if (ok) onClose();
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-tibyan-navy/50 backdrop-blur-sm font-cairo">
      <div className="bg-[#FAF8F3] border border-tibyan-navyBorder rounded-2xl w-full max-w-md p-6 shadow-2xl relative">
        <button
          onClick={onClose}
          className="absolute top-4 left-4 p-1.5 rounded-lg text-slate-500 hover:text-tibyan-navy hover:bg-white transition-colors"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="text-center mb-6">
          <img src="/logo.png" alt="تبيان AI" className="w-36 h-24 object-contain mx-auto mb-2" />
          <h2 className="text-xl font-bold text-tibyan-navy">
            {mode === 'login' ? 'تسجيل الدخول إلى تبيان' : 'إنشاء حساب طالب جديد'}
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            {mode === 'login' ? 'تابع مسيرتك التعليمية واستكشف شجرات الفقه' : 'انضم لحفظ شجراتك ومتابعة دفتر الأخطاء التفاعلي'}
          </p>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-xl">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'signup' && (
            <div>
              <label className="block text-xs font-semibold text-tibyan-navy mb-1.5">الاسم الكريم</label>
              <div className="relative">
                <User className="w-4 h-4 text-slate-500 absolute right-3 top-3" />
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="محمد أحمد"
                  className="w-full bg-white border border-tibyan-navyBorder rounded-xl pr-10 pl-3 py-2 text-xs text-tibyan-navy focus:outline-none focus:border-tibyan-emerald"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-tibyan-navy mb-1.5">البريد الإلكتروني</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-500 absolute right-3 top-3" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@example.com"
                className="w-full bg-white border border-tibyan-navyBorder rounded-xl pr-10 pl-3 py-2 text-xs text-tibyan-navy focus:outline-none focus:border-tibyan-emerald"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-tibyan-navy mb-1.5">كلمة المرور</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-500 absolute right-3 top-3" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full bg-white border border-tibyan-navyBorder rounded-xl pr-10 pl-3 py-2 text-xs text-tibyan-navy focus:outline-none focus:border-tibyan-emerald"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-tibyan-navy hover:bg-tibyan-emerald text-white font-bold py-2.5 rounded-xl text-xs flex items-center justify-center gap-2 shadow-lg transition-all"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : (
              <>
                <span>{mode === 'login' ? 'دخول' : 'إنشاء الحساب'}</span>
                <ArrowRight className="w-4 h-4 rotate-180" />
              </>
            )}
          </button>
        </form>

        <div className="relative my-5">
          <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-tibyan-navyBorder"></div></div>
          <div className="relative flex justify-center text-[11px]"><span className="bg-[#FAF8F3] px-2 text-slate-500">أو عبر</span></div>
        </div>

        <button
          onClick={loginWithGoogle}
          type="button"
          className="w-full bg-white hover:bg-[#F3F0E7] text-tibyan-navy text-xs font-bold py-2.5 rounded-xl border border-tibyan-navyBorder flex items-center justify-center gap-2 transition-colors"
        >
          <span>المتابعة بحساب Google</span>
        </button>

        <div className="text-center mt-5 text-xs text-slate-500">
          {mode === 'login' ? (
            <p>
              ليس لديك حساب؟{' '}
              <button onClick={() => setMode('signup')} className="text-tibyan-emerald hover:underline font-bold">
                أنشئ حساباً الآن
              </button>
            </p>
          ) : (
            <p>
              لديك حساب بالفعل؟{' '}
              <button onClick={() => setMode('login')} className="text-tibyan-emerald hover:underline font-bold">
                سجل الدخول
              </button>
            </p>
          )}
        </div>
      </div>
    </div>
  );
};
