export interface UserProfile {
  id: string;
  email: string;
  display_name: string;
  avatar_url?: string | null;
  preferred_madhhab: 'hanbali' | 'shafii' | 'hanafi' | 'maliki';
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
