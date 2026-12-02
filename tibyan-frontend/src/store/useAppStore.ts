import { create } from 'zustand';
import { supabase } from '../lib/supabase';
import { apiClient, getApiErrorMessage } from '../lib/api';
import {
  UserProfile,
  KnowledgeNodeData,
  MadhhabType,
  TreeResponse,
  VisualQuizStartResponse,
  VerifyAnswerResponse,
  MiniQuizResponse,
  SubmitMiniQuizResponse,
} from '../types';

interface AppState {
  user: UserProfile | null;
  loading: boolean;
  initialized: boolean;
  error: string | null;
  currentTree: TreeResponse | null;
  selectedNode: KnowledgeNodeData | null;
  selectedMadhhab: MadhhabType;
  isDrawerOpen: boolean;
  isQuizMode: boolean;
  activeSessionId: string | null;
  quizMaskedNodes: Record<string, string>;
  quizNodeResults: Record<string, VerifyAnswerResponse>;
  maskedNodesCount: number;
  completedNodesCount: number;
  currentScore: number;
  verifyLoading: boolean;
  verificationResult: VerifyAnswerResponse | null;
  miniQuizData: MiniQuizResponse | null;
  miniQuizResults: SubmitMiniQuizResponse | null;
  checkSession: () => Promise<void>;
  loginWithEmail: (email: string, password: string) => Promise<boolean>;
  signUpWithEmail: (email: string, password: string, name: string) => Promise<boolean>;
  loginWithGoogle: () => Promise<void>;
  logout: () => Promise<void>;
  setProfile: (profile: Partial<UserProfile>) => void;
  setSelectedMadhhab: (madhhab: MadhhabType) => void;
  setSelectedNode: (node: KnowledgeNodeData | null) => void;
  openDrawer: (node: KnowledgeNodeData) => void;
  closeDrawer: () => void;
  fetchTree: (treeId: string) => Promise<void>;
  generateTree: (topic: string, madhhab?: MadhhabType) => Promise<TreeResponse | null>;
  startVisualQuiz: (treeId: string) => Promise<VisualQuizStartResponse | null>;
  verifyNodeAnswer: (nodeId: string, answer: string) => Promise<VerifyAnswerResponse | null>;
  exitQuizMode: () => void;
  fetchMiniQuiz: (treeId: string) => Promise<void>;
  submitMiniQuiz: (answers: { question_id: string; selected_option_id: string }[]) => Promise<SubmitMiniQuizResponse | null>;
}

export const useAppStore = create<AppState>((set, get) => ({
  user: null,
  loading: true,
  initialized: false,
  error: null,
  currentTree: null,
  selectedNode: null,
  selectedMadhhab: 'hanbali',
  isDrawerOpen: false,
  isQuizMode: false,
  activeSessionId: null,
  quizMaskedNodes: {},
  quizNodeResults: {},
  maskedNodesCount: 0,
  completedNodesCount: 0,
  currentScore: 0,
  verifyLoading: false,
  verificationResult: null,
  miniQuizData: null,
  miniQuizResults: null,

  checkSession: async () => {
    try {
      const { data: { session } } = await supabase.auth.getSession();
      if (session?.user) {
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
            initialized: true,
            error: null,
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
            initialized: true,
          });
          return;
        }
      }
    } catch (err) {
      console.warn('Session check fallback:', err);
    }
    set({ user: null, loading: false, initialized: true });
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
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'فشل تسجيل الدخول';
      set({ error: message, loading: false });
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
        options: { data: { full_name: name } },
      });
      if (error) throw error;
      if (data.user) {
        await get().checkSession();
        return true;
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'فشل إنشاء الحساب';
      set({ error: message, loading: false });
      return false;
    }
    set({ loading: false });
    return false;
  },

  loginWithGoogle: async () => {
    try {
      await supabase.auth.signInWithOAuth({
        provider: 'google',
        options: { redirectTo: window.location.origin },
      });
    } catch (err: unknown) {
      set({ error: err instanceof Error ? err.message : 'فشل تسجيل الدخول عبر Google' });
    }
  },

  logout: async () => {
    try {
      await supabase.auth.signOut();
    } catch {
      // Local state still logs out even if the provider request fails.
    }
    set({ user: null, loading: false });
  },

  setProfile: (profile) => {
    const current = get().user;
    if (current) set({ user: { ...current, ...profile } });
  },

  setSelectedMadhhab: (madhhab) => set({ selectedMadhhab: madhhab }),
  setSelectedNode: (node) => set({ selectedNode: node }),
  openDrawer: (node) => set({ selectedNode: node, isDrawerOpen: true }),
  closeDrawer: () => set({ isDrawerOpen: false }),

  fetchTree: async (treeId) => {
    get().exitQuizMode();
    set({
      loading: true,
      error: null,
      currentTree: null,
      selectedNode: null,
      isDrawerOpen: false,
    });
    try {
      const res = await apiClient.get<TreeResponse>(`/trees/${treeId}`);
      set({
        currentTree: { ...res.data, tree_id: treeId },
        loading: false,
        error: null,
      });
    } catch (err) {
      set({ error: getApiErrorMessage(err, 'تعذر جلب الشجرة الفقهية'), loading: false });
    }
  },

  generateTree: async (topic, madhhab) => {
    set({ loading: true, error: null });
    const targetMadhhab = madhhab || get().selectedMadhhab;
    try {
      const res = await apiClient.post<TreeResponse>('/trees/generate', {
        topic,
        madhhab: targetMadhhab,
        detail_level: 'intermediate',
      });
      set({ currentTree: res.data, loading: false, error: null });
      return res.data;
    } catch (err) {
      set({ error: getApiErrorMessage(err, 'فشل في تشجير المسألة الفقهية'), loading: false });
      return null;
    }
  },

  startVisualQuiz: async (treeId) => {
    set({ loading: true, verificationResult: null, error: null });
    try {
      const res = await apiClient.post<VisualQuizStartResponse>('/quiz/visual/start', { tree_id: treeId });
      const currentTree = get().currentTree;
      const visibleNodeIds = new Set(
        (currentTree?.nodes || [])
          .filter((node) => node.type !== 'topic_root')
          .map((node) => node.id)
      );
      const maskedNodes = res.data.masked_nodes || [];
      const validMappings = maskedNodes.filter((mapping) => visibleNodeIds.has(mapping.node_id));
      const quizMaskedNodes = Object.fromEntries(
        validMappings.map((mapping) => [mapping.node_id, mapping.masked_node_id])
      );

      if (
        currentTree?.tree_id !== treeId ||
        validMappings.length !== res.data.total_questions ||
        Object.keys(quizMaskedNodes).length !== res.data.total_questions
      ) {
        set({
          loading: false,
          error: 'تعذر مطابقة العقد المحجوبة مع الشجرة الحالية. أعد تحميل الشجرة وحاول مجدداً.',
        });
        return null;
      }

      set({
        isQuizMode: true,
        activeSessionId: res.data.quiz_session_id,
        quizMaskedNodes,
        quizNodeResults: {},
        maskedNodesCount: Object.keys(quizMaskedNodes).length,
        completedNodesCount: 0,
        currentScore: 0,
        selectedNode: null,
        isDrawerOpen: false,
        loading: false,
      });
      return res.data;
    } catch (err) {
      set({ loading: false, error: getApiErrorMessage(err, 'تعذر بدء الاختبار') });
      return null;
    }
  },

  verifyNodeAnswer: async (nodeId, answer) => {
    const { activeSessionId: sessionId, quizMaskedNodes, quizNodeResults } = get();
    const maskedNodeId = quizMaskedNodes[nodeId];
    if (!sessionId || !maskedNodeId || quizNodeResults[nodeId]) return null;
    set({ verifyLoading: true, error: null });
    try {
      const res = await apiClient.post<VerifyAnswerResponse>('/quiz/visual/verify', {
        quiz_session_id: sessionId,
        masked_node_id: maskedNodeId,
        user_answer: answer,
      });
      set((state) => {
        const nodeResults = { ...state.quizNodeResults, [nodeId]: res.data };
        return {
          verifyLoading: false,
          verificationResult: res.data,
          quizNodeResults: nodeResults,
          completedNodesCount: Object.keys(nodeResults).length,
          currentScore: res.data.current_score,
        };
      });
      return res.data;
    } catch (err) {
      set({ verifyLoading: false, error: getApiErrorMessage(err, 'تعذر التحقق من الإجابة') });
      return null;
    }
  },

  exitQuizMode: () => set({
    isQuizMode: false,
    activeSessionId: null,
    quizMaskedNodes: {},
    quizNodeResults: {},
    maskedNodesCount: 0,
    completedNodesCount: 0,
    currentScore: 0,
    verificationResult: null,
  }),

  fetchMiniQuiz: async (treeId) => {
    set({ loading: true, miniQuizResults: null, error: null });
    try {
      const res = await apiClient.get<MiniQuizResponse>(`/quiz/mini/${treeId}`);
      set({ miniQuizData: res.data, loading: false });
    } catch (err) {
      set({ loading: false, error: getApiErrorMessage(err, 'تعذر جلب الاختبار القصير') });
    }
  },

  submitMiniQuiz: async (answers) => {
    const session = get().miniQuizData;
    if (!session) return null;
    set({ loading: true, error: null });
    try {
      const res = await apiClient.post<SubmitMiniQuizResponse>('/quiz/mini/submit', {
        quiz_session_id: session.quiz_session_id,
        answers,
      });
      set({ miniQuizResults: res.data, loading: false });
      return res.data;
    } catch (err) {
      set({ loading: false, error: getApiErrorMessage(err, 'تعذر تسليم الإجابات') });
      return null;
    }
  },
}));
