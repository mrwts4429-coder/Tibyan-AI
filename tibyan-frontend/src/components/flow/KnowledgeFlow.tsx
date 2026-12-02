import React, { useMemo, useCallback, useEffect, useLayoutEffect, useRef } from 'react';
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

import { useAppStore } from '../../store/useAppStore';
import type { KnowledgeNodeData, TreeLayoutDirection } from '../../types';

interface KnowledgeFlowProps {
  layoutDirection: TreeLayoutDirection;
}

export const KnowledgeFlow: React.FC<KnowledgeFlowProps> = ({ layoutDirection }) => {
  const { currentTree, selectedNode, isDrawerOpen, openDrawer, closeDrawer } = useAppStore();
  const { isQuizMode, quizMaskedNodes, quizNodeResults, verifyNodeAnswer } = useAppStore();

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
  const fitViewRef = useRef<(() => void) | null>(null);

  const handleSelectNode = useCallback((nodeData: KnowledgeNodeData) => {
    if (isQuizMode && nodeData.isMasked && !nodeData.quizResult) return;
    openDrawer(nodeData);
  }, [isQuizMode, openDrawer]);

  const handleVerifyAnswer = useCallback(async (nodeId: string, answer: string) => {
    return verifyNodeAnswer(nodeId, answer);
  }, [verifyNodeAnswer]);

  useLayoutEffect(() => {
    if (!currentTree) return;

    const initialNodes: Node[] = currentTree.nodes.map((n) => ({
      id: n.id,
      type: isQuizMode && quizMaskedNodes[n.id] ? 'masked_quiz_node' : n.type || 'ruling',
      data: {
        ...n,
        layoutDirection,
        isMasked: isQuizMode && Boolean(quizMaskedNodes[n.id]),
        masked_node_id: isQuizMode ? quizMaskedNodes[n.id] : undefined,
        quizResult: isQuizMode ? quizNodeResults[n.id] || null : null,
        prompt_question: isQuizMode && quizMaskedNodes[n.id]
          ? `ما هو هذا الـ (${n.category || 'عنصر'}) في هذه المسألة وفق المذهب؟`
          : n.prompt_question,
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
      style: { stroke: '#D4AF63', strokeWidth: 2 },
      animated: true,
      labelStyle: { fill: '#0F203A', fontSize: 12, fontWeight: 600 },
      labelBgStyle: { fill: '#FFFFFF', fillOpacity: 0.96 },
      labelBgPadding: [6, 3],
      labelBgBorderRadius: 4,
    }));

    const { nodes: layoutedNodes, edges: layoutedEdges } = getLayoutedElements(
      initialNodes,
      initialEdges,
      layoutDirection
    );

    setNodes(layoutedNodes);
    setEdges(layoutedEdges);
  }, [
    currentTree,
    handleSelectNode,
    handleVerifyAnswer,
    isQuizMode,
    layoutDirection,
    quizMaskedNodes,
    quizNodeResults,
    setNodes,
    setEdges,
  ]);

  useEffect(() => {
    const frame = requestAnimationFrame(() => fitViewRef.current?.());
    return () => cancelAnimationFrame(frame);
  }, [currentTree, layoutDirection]);

  return (
    <div className="relative w-full h-[calc(100vh-220px)] min-h-[520px] bg-[#F3F0E7] rounded-2xl border border-tibyan-navyBorder overflow-hidden shadow-lg shadow-tibyan-navy/5">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes}
        onInit={(instance) => {
          fitViewRef.current = () => {
            void instance.fitView({ padding: 0.18, duration: 250 });
          };
        }}
        fitView
        fitViewOptions={{ padding: 0.18 }}
        className="bg-[#FAF8F3]"
      >
        <Background color="#D8D1C4" gap={24} size={1.5} />
        <Controls className="!bg-white !border-tibyan-navyBorder !text-tibyan-navy shadow-lg" />
        <MiniMap
          nodeColor={(n) => {
            if (n.type === 'pillar') return '#117A54';
            if (n.type === 'condition') return '#7FAE9B';
            if (n.type === 'prohibition') return '#B54745';
            if (n.type === 'exception') return '#D4AF63';
            return '#0F203A';
          }}
          className="!bg-white/95 !border-tibyan-navyBorder"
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
