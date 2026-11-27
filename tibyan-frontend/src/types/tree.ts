export type MadhhabType = 'hanbali' | 'shafii' | 'hanafi' | 'maliki';
export type SourceStatusType = 'VERIFIED_CORPUS' | 'DEMO_DATA' | 'SOURCE_UNAVAILABLE';
export type NodeType = 'topic_root' | 'condition' | 'pillar' | 'ruling' | 'prohibition' | 'exception' | 'masked_quiz_node';

export interface NodePosition {
  x: number;
  y: number;
}

export interface KnowledgeNodeData {
  id: string;
  type: NodeType;
  label: string;
  category: string;
  source_status: SourceStatusType;
  evidence?: string | null;
  book_name?: string | null;
  volume?: number | null;
  page_number?: number | null;
  position?: NodePosition;
  is_masked?: boolean;
  masked_node_id?: string;
  prompt_question?: string;
  onSelectNode?: (node: KnowledgeNodeData) => void;
  onVerifyAnswer?: (maskedNodeId: string, answer: string) => Promise<boolean>;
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
