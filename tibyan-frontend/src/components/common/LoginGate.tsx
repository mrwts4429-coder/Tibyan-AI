import React from 'react';
import { Lock } from 'lucide-react';

export const LoginGate: React.FC<{ onLogin: () => void; message?: string }> = ({ onLogin, message }) => (
  <div className="max-w-md mx-auto my-20 text-center bg-white border border-tibyan-navyBorder rounded-2xl p-8 font-cairo space-y-4 shadow-lg shadow-tibyan-navy/5">
    <Lock className="w-8 h-8 text-tibyan-gold mx-auto" />
    <h2 className="text-lg font-bold text-tibyan-navy">سجّل دخولك للمتابعة</h2>
    <p className="text-xs text-slate-500">{message || 'هذه الصفحة متاحة للطلاب المسجلين فقط.'}</p>
    <button onClick={onLogin} className="bg-tibyan-navy hover:bg-tibyan-emerald text-white font-bold px-5 py-2 rounded-xl text-sm">
      تسجيل الدخول
    </button>
  </div>
);
