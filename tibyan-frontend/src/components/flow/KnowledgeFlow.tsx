import React, { useMemo, useCallback, useEffect } from 'react';
import {
  ReactFlow,
  Controls,
  Background,
  MiniMap,
  useNodesState,
  useEdgesState,
  Node,
  Edge
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import { TopicRootNode } from './nodes/TopicRootNode';
import { ConditionNode } from './nodes/ConditionNode';
import { PillarNode } from './nodes/PillarNode';
import { RulingNode } from './nodes/RulingNode';
import { ProhibitionNode } from './nodes/ProhibitionNode';
import { ExceptionNode } from './nodes/ExceptionNode';
import { MaskedQuizNode } from './nodes/MaskedQuizNode';
import { SourceDrawer } from './SourceDrawer';
import { getLayoutedElements } from './layout';

import { useTreeStore } from '../../store/useTreeStore';
import { useQuizStore } from '../../store/useQuizStore';
import { KnowledgeNodeData } from '../../types/tree';

export const KnowledgeFlow: React.FC = () => {
  const { currentTree, selectedNode, isDrawerOpen, openDrawer, closeDrawer } = useTreeStore();
  const { isQuizMode, verifyNodeAnswer } = useQuizStore();

  const nodeTypes = useMemo(() => ({
    topic_root: TopicRootNode,
    condition: ConditionNode,
    pillar: PillarNode,
    ruling: RulingNode,
    prohibition: ProhibitionNode,
    exception: ExceptionNode,
    masked_quiz_node: MaskedQuizNode,
  }), []);

  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);

  const handleSelectNode = useCallback((nodeData: KnowledgeNodeData) => {
    openDrawer(nodeData);
  }, [openDrawer]);

  const handleVerifyAnswer = useCallback(async (maskedNodeId: string, answer: string) => {
    const res = await verifyNodeAnswer(maskedNodeId, answer);
    return res ? res.is_correct : false;
  }, [verifyNodeAnswer]);

  useEffect(() => {
    if (!currentTree) return;

    const initialNodes: Node[] = currentTree.nodes.map((n) => ({
      id: n.id,
      type: n.type || 'ruling',
      data: {
        ...n,
        onSelectNode: handleSelectNode,
        onVerifyAnswer: handleVerifyAnswer,
      },
      position: n.position || { x: 0, y: 0 },
    }));

    const initialEdges: Edge[] = currentTree.edges.map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.label || undefined,
      style: { stroke: '#D4AF37', strokeWidth: 2 },
      animated: true,
    }));

    // Calculate layout using @dagrejs/dagre in Right-to-Left mode (RL)
    const { nodes: layoutedNodes, edges: layoutedEdges } = getLayoutedElements(
      initialNodes,
      initialEdges,
      'RL'
    );

    setNodes(layoutedNodes);
    setEdges(layoutedEdges);
  }, [currentTree, handleSelectNode, handleVerifyAnswer, setNodes, setEdges]);

  return (
    <div className="relative w-full h-[650px] bg-tibyan-dark/95 rounded-2xl border border-tibyan-navyBorder overflow-hidden shadow-2xl">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes}
        fitView
        className="bg-dot-white/[0.05]"
      >
        <Background color="#1E3156" gap={24} size={1.5} />
        <Controls className="!bg-tibyan-navyCard !border-tibyan-navyBorder !text-white fill-white shadow-xl" />
        <MiniMap
          nodeColor={(n) => {
            if (n.type === 'pillar') return '#10B981';      // أركان: أخضر
            if (n.type === 'condition') return '#38BDF8';   // شروط: أزرق
            if (n.type === 'prohibition') return '#EF4444'; // موانع: أحمر
            if (n.type === 'exception') return '#F59E0B';   // استثناءات: أصفر/كهرماني
            return '#D4AF37';
          }}
          className="!bg-tibyan-navyCard/90 !border-tibyan-navyBorder rounded-lg"
        />
      </ReactFlow>

      {/* Slide-out Source & Evidence Drawer */}
      <SourceDrawer
        node={selectedNode}
        isOpen={isDrawerOpen}
        onClose={closeDrawer}
      />
    </div>
  );
};
