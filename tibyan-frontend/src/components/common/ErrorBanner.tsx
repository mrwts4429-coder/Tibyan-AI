import React from 'react';
import { AlertTriangle } from 'lucide-react';

export const ErrorBanner: React.FC<{ message: string | null }> = ({ message }) =>
  message ? (
    <div role="alert" className="flex items-center gap-2 bg-rose-950/60 border border-rose-500/40 text-rose-200 text-xs font-semibold rounded-xl px-4 py-3 font-cairo">
      <AlertTriangle className="w-4 h-4 shrink-0" />
      <span>{message}</span>
    </div>
  ) : null;
