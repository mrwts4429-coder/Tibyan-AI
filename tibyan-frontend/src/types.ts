export type MadhhabType = 'hanbali' | 'shafii' | 'hanafi' | 'maliki' | 'general' | 'usul_fiqh';
export type SourceStatusType = 'VERIFIED_CORPUS' | 'DEMO_DATA' | 'SOURCE_UNAVAILABLE';
export type NodeType = 'topic_root' | 'condition' | 'pillar' | 'ruling' | 'prohibition' | 'exception' | 'masked_quiz_node';
export type TreeLayoutDirection = 'TB' | 'RL';

export interface NodePosition {
  x: number;
  y: number;
}

export interface KnowledgeNodeData {
  id: string;
  type: NodeType;
  label: string;
  category: string;
  parent_id?: string | null;
  source_status: SourceStatusType;
  source_chunk_id?: string | null;
  evidence?: string | null;
  book_name?: string | null;
  volume?: number | null;
  page_number?: number | null;
  position?: NodePosition;
  layoutDirection?: TreeLayoutDirection;
  is_masked?: boolean;
  isMasked?: boolean;
  masked_node_id?: string;
  quizResult?: VerifyAnswerResponse | null;
  prompt_question?: string;
  onSelectNode?: (node: KnowledgeNodeData) => void;
  onVerifyAnswer?: (nodeId: string, answer: string) => Promise<VerifyAnswerResponse | null>;
}

export interface KnowledgeEdgeData {
  id: string;
  source: string;
  target: string;
  label?: string | null;
}

export interface TreeResponse {
  tree_id: string;
  topic: string;
  madhhab: MadhhabType;
  disclaimer: string;
  root_node_id: string;
  nodes: KnowledgeNodeData[];
  edges: KnowledgeEdgeData[];
  created_at?: string;
}

export interface UserProfile {
  id: string;
  email: string;
  display_name: string;
  avatar_url?: string | null;
  preferred_madhhab: MadhhabType;
  is_admin: boolean;
}

export interface StudentProgress {
  trees_generated_count: number;
  quizzes_taken_count: number;
  correct_answers_count: number;
  total_answers_count: number;
  accuracy_percentage: number;
  streak_days: number;
  last_active_at: string;
}

export interface StudentMistake {
  id: string;
  tree_id: string;
  topic: string;
  madhhab: string;
  target_node_id: string;
  user_answer: string;
  correct_answer: string;
  explanation: string;
  book_name?: string | null;
  page_number?: number | null;
  is_resolved: boolean;
  created_at: string;
}

export interface VisualQuizStartResponse {
  quiz_session_id: string;
  tree_id: string;
  total_questions: number;
  masked_nodes: { node_id: string; masked_node_id: string }[];
  nodes: KnowledgeNodeData[];
  edges: KnowledgeEdgeData[];
}

export interface SourceAttribution {
  book_name?: string | null;
  volume?: number | null;
  page_number?: number | null;
  evidence_text?: string | null;
}

export interface VerifyAnswerResponse {
  is_correct: boolean;
  submitted_answer: string;
  correct_answer: string;
  explanation: string;
  source_attribution?: SourceAttribution | null;
  source_verified?: boolean;
  mistake_logged: boolean;
  session_completed: boolean;
  current_score: number;
  total_questions: number;
  match_method?: 'NORMALIZED' | 'SEMANTIC';
}

export interface MiniQuizOption {
  option_id: string;
  text: string;
}

export interface MiniQuizQuestion {
  question_id: string;
  question_text: string;
  options: MiniQuizOption[];
}

export interface MiniQuizResponse {
  quiz_session_id: string;
  tree_id: string;
  questions: MiniQuizQuestion[];
  content_status?: 'DEMO_DATA' | 'VERIFIED_CORPUS';
}

export interface QuestionResult {
  question_id: string;
  is_correct: boolean;
  selected_option_id: string;
  correct_option_id: string;
  explanation: string;
  explanation_source?: 'STATIC' | 'AI';
  reference?: SourceAttribution | null;
  source_verified?: boolean;
}

export interface SubmitMiniQuizResponse {
  score: number;
  total: number;
  percentage: number;
  results: QuestionResult[];
}
