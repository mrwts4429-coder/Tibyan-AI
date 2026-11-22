import { create } from 'zustand';
import { apiClient } from '../lib/api';
import { VisualQuizStartResponse, VerifyAnswerResponse, MiniQuizResponse, SubmitMiniQuizResponse } from '../types/quiz';

interface QuizState {
  isQuizMode: boolean;
  activeSessionId: string | null;
  maskedNodesCount: number;
  completedNodesCount: number;
  currentScore: number;
  loading: boolean;
  verifyLoading: boolean;
  verificationResult: VerifyAnswerResponse | null;
  miniQuizData: MiniQuizResponse | null;
  miniQuizResults: SubmitMiniQuizResponse | null;
  startVisualQuiz: (treeId: string) => Promise<VisualQuizStartResponse | null>;
  verifyNodeAnswer: (maskedNodeId: string, answer: string) => Promise<VerifyAnswerResponse | null>;
  exitQuizMode: () => void;
  fetchMiniQuiz: (treeId: string) => Promise<void>;
  submitMiniQuiz: (answers: { question_id: string; selected_option_id: string }[]) => Promise<SubmitMiniQuizResponse | null>;
}

export const useQuizStore = create<QuizState>((set, get) => ({
  isQuizMode: false,
  activeSessionId: null,
  maskedNodesCount: 0,
  completedNodesCount: 0,
  currentScore: 0,
  loading: false,
  verifyLoading: false,
  verificationResult: null,
  miniQuizData: null,
  miniQuizResults: null,

  startVisualQuiz: async (treeId: string) => {
    set({ loading: true, verificationResult: null });
    try {
      const res = await apiClient.post<VisualQuizStartResponse>('/quiz/visual/start', { tree_id: treeId });
      set({
        isQuizMode: true,
        activeSessionId: res.data.quiz_session_id,
        maskedNodesCount: res.data.total_questions,
        completedNodesCount: 0,
        currentScore: 0,
        loading: false
      });
      return res.data;
    } catch (err: any) {
      set({ loading: false });
      return null;
    }
  },

  verifyNodeAnswer: async (maskedNodeId: string, answer: string) => {
    const sessionId = get().activeSessionId;
    if (!sessionId) return null;

    set({ verifyLoading: true });
    try {
      const res = await apiClient.post<VerifyAnswerResponse>('/quiz/visual/verify', {
        quiz_session_id: sessionId,
        masked_node_id: maskedNodeId,
        user_answer: answer
      });

      const isCorr = res.data.is_correct;
      set((state) => ({
        verifyLoading: false,
        verificationResult: res.data,
        completedNodesCount: state.completedNodesCount + 1,
        currentScore: isCorr ? state.currentScore + 1 : state.currentScore
      }));
      return res.data;
    } catch (err: any) {
      set({ verifyLoading: false });
      return null;
    }
  },

  exitQuizMode: () => {
    set({
      isQuizMode: false,
      activeSessionId: null,
      maskedNodesCount: 0,
      completedNodesCount: 0,
      currentScore: 0,
      verificationResult: null
    });
  },

  fetchMiniQuiz: async (treeId: string) => {
    set({ loading: true, miniQuizResults: null });
    try {
      const res = await apiClient.get<MiniQuizResponse>(`/quiz/mini/${treeId}`);
      set({ miniQuizData: res.data, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  submitMiniQuiz: async (answers) => {
    const session = get().miniQuizData;
    if (!session) return null;
    set({ loading: true });
    try {
      const res = await apiClient.post<SubmitMiniQuizResponse>('/quiz/mini/submit', {
        quiz_session_id: session.quiz_session_id,
        answers
      });
      set({ miniQuizResults: res.data, loading: false });
      return res.data;
    } catch {
      set({ loading: false });
      return null;
    }
  }
}));
