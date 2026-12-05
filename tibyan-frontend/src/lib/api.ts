import axios from 'axios';
import { supabase } from './supabase';

const configuredApiOrigin = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000')
  .trim()
  .replace(/\/+$/, '')
  .replace(/\/api(?:\/v1)?$/i, '');
const API_BASE_URL = `${configuredApiOrigin || 'http://localhost:8000'}/api/v1`;

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach the real Supabase JWT only. No fake/dev token: without a session the backend answers 401.
apiClient.interceptors.request.use(async (config) => {
  try {
    const { data: { session } } = await supabase.auth.getSession();
    if (session?.access_token) {
      config.headers.Authorization = `Bearer ${session.access_token}`;
    }
  } catch {
    // no session available -> request goes out unauthenticated and the API returns 401
  }
  return config;
});

/** Turns an axios error into a clear Arabic message for the UI. */
export function getApiErrorMessage(err: unknown, fallback = 'حدث خطأ غير متوقع'): string {
  const e = err as { response?: { status?: number }; code?: string; request?: unknown };
  const status = e?.response?.status;
  if (status === 401) return 'يجب تسجيل الدخول أولاً';
  if (status === 403) return 'غير مصرح لك بهذا الإجراء';
  if (status === 404) return 'العنصر المطلوب غير موجود';
  if (status === 409) return 'تمت هذه العملية مسبقاً';
  if (status === 422) return 'البيانات المدخلة غير صالحة';
  if (status === 503) return 'الخدمة غير متاحة مؤقتاً، حاول لاحقاً';
  if (status && status >= 500) return 'خطأ في الخادم، حاول لاحقاً';
  if (!e?.response) return 'تعذر الاتصال بالخادم';
  return fallback;
}
