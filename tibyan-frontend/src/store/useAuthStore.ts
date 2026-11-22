import { create } from 'zustand';
import { supabase } from '../lib/supabase';
import { apiClient } from '../lib/api';
import { UserProfile } from '../types/auth';

interface AuthState {
  user: UserProfile | null;
  loading: boolean;
  initialized: boolean;
  error: string | null;
  loginWithEmail: (email: string, pass: string) => Promise<boolean>;
  signUpWithEmail: (email: string, pass: string, name: string) => Promise<boolean>;
  loginWithGoogle: () => Promise<void>;
  logout: () => Promise<void>;
  checkSession: () => Promise<void>;
  setProfile: (profile: Partial<UserProfile>) => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  loading: true,
  initialized: false,
  error: null,

  checkSession: async () => {
    try {
      const { data: { session } } = await supabase.auth.getSession();
      if (session?.user) {
        // Fetch student profile
        try {
          const res = await apiClient.get('/dashboard/profile');
          set({
            user: {
              id: session.user.id,
              email: session.user.email || '',
              display_name: res.data.display_name || session.user.user_metadata?.full_name || 'طالب علم',
              avatar_url: res.data.avatar_url || session.user.user_metadata?.avatar_url,
              preferred_madhhab: res.data.preferred_madhhab || 'hanbali',
              is_admin: res.data.is_admin || false,
            },
            loading: false,
            initialized: true
          });
          return;
        } catch {
          set({
            user: {
              id: session.user.id,
              email: session.user.email || '',
              display_name: session.user.user_metadata?.full_name || 'طالب علم',
              preferred_madhhab: 'hanbali',
              is_admin: false,
            },
            loading: false,
            initialized: true
          });
          return;
        }
      }
    } catch (e: any) {
      console.warn('Session check fallback:', e);
    }
    
    // Default demo student user if not authenticated in Supabase
    set({
      user: {
        id: 'demo-student-id',
        email: 'student@tibyan.ai',
        display_name: 'طالب علم تجريبي',
        preferred_madhhab: 'hanbali',
        is_admin: true,
      },
      loading: false,
      initialized: true
    });
  },

  loginWithEmail: async (email, password) => {
    set({ loading: true, error: null });
    try {
      const { data, error } = await supabase.auth.signInWithPassword({ email, password });
      if (error) throw error;
      if (data.user) {
        await get().checkSession();
        return true;
      }
    } catch (err: any) {
      set({ error: err.message || 'فشل تسجيل الدخول', loading: false });
      return false;
    }
    set({ loading: false });
    return false;
  },

  signUpWithEmail: async (email, password, name) => {
    set({ loading: true, error: null });
    try {
      const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: { data: { full_name: name } }
      });
      if (error) throw error;
      if (data.user) {
        await get().checkSession();
        return true;
      }
    } catch (err: any) {
      set({ error: err.message || 'فشل إنشاء الحساب', loading: false });
      return false;
    }
    set({ loading: false });
    return false;
  },

  loginWithGoogle: async () => {
    try {
      await supabase.auth.signInWithOAuth({
        provider: 'google',
        options: { redirectTo: window.location.origin }
      });
    } catch (err: any) {
      set({ error: err.message });
    }
  },

  logout: async () => {
    try {
      await supabase.auth.signOut();
    } catch {}
    set({ user: null, loading: false });
  },

  setProfile: (profile) => {
    const cur = get().user;
    if (cur) {
      set({ user: { ...cur, ...profile } });
    }
  }
}));
