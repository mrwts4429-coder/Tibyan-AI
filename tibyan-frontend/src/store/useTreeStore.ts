import { create } from 'zustand';
import { apiClient, getApiErrorMessage } from '../lib/api';
import { TreeResponse, KnowledgeNodeData, MadhhabType } from '../types/tree';

interface TreeState {
  currentTree: TreeResponse | null;
  selectedNode: KnowledgeNodeData | null;
  selectedMadhhab: MadhhabType;
  isDrawerOpen: boolean;
  loading: boolean;
  error: string | null;
  setSelectedMadhhab: (madhhab: MadhhabType) => void;
  setSelectedNode: (node: KnowledgeNodeData | null) => void;
  openDrawer: (node: KnowledgeNodeData) => void;
  closeDrawer: () => void;
  fetchTree: (treeId: string) => Promise<void>;
  generateTree: (topic: string, madhhab?: MadhhabType) => Promise<TreeResponse | null>;
}

export const useTreeStore = create<TreeState>((set, get) => ({
  currentTree: null,
  selectedNode: null,
  selectedMadhhab: 'hanbali',
  isDrawerOpen: false,
  loading: false,
  error: null,

  setSelectedMadhhab: (madhhab) => set({ selectedMadhhab: madhhab }),

  setSelectedNode: (node) => set({ selectedNode: node }),

  openDrawer: (node) => set({ selectedNode: node, isDrawerOpen: true }),

  closeDrawer: () => set({ isDrawerOpen: false }),

  fetchTree: async (treeId: string) => {
    set({ loading: true, error: null });
    try {
      const res = await apiClient.get<TreeResponse>(`/trees/${treeId}`);
      set({ currentTree: res.data, loading: false });
    } catch (err: any) {
      set({ error: getApiErrorMessage(err, 'تعذر جلب الشجرة الفقهية'), loading: false });
    }
  },

  generateTree: async (topic: string, madhhab) => {
    set({ loading: true, error: null });
    const targetMadhhab = madhhab || get().selectedMadhhab;
    try {
      const res = await apiClient.post<TreeResponse>('/trees/generate', {
        topic,
        madhhab: targetMadhhab,
        detail_level: 'intermediate'
      });
      set({ currentTree: res.data, loading: false });
      return res.data;
    } catch (err: any) {
      set({ error: getApiErrorMessage(err, 'فشل في تشجير المسألة الفقهية'), loading: false });
      return null;
    }
  }
}));
