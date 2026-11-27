import { KnowledgeNodeData, KnowledgeEdgeData } from './tree';

export type QuizType = 'VISUAL_TREE' | 'MINI_MCQ';

export interface VisualQuizStartResponse {
  quiz_session_id: string;
  tree_id: string;
  total_questions: number;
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
