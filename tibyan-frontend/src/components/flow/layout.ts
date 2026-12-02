import dagre from '@dagrejs/dagre';
import { Edge, Node, Position } from '@xyflow/react';
import type { TreeLayoutDirection } from '../../types';

const NODE_WIDTH = 280;
const NODE_HEIGHT = 160;

export const getLayoutedElements = (
  nodes: Node[],
  edges: Edge[],
  direction: TreeLayoutDirection = 'TB'
) => {
  const dagreGraph = new dagre.graphlib.Graph();
  dagreGraph.setDefaultEdgeLabel(() => ({}));

  dagreGraph.setGraph({
    rankdir: direction,
    nodesep: direction === 'TB' ? 88 : 72,
    ranksep: direction === 'TB' ? 160 : 120,
    marginx: 40,
    marginy: 40,
  });

  nodes.forEach((node) => {
    dagreGraph.setNode(node.id, { width: NODE_WIDTH, height: NODE_HEIGHT });
  });

  edges.forEach((edge) => {
    dagreGraph.setEdge(edge.source, edge.target);
  });

  dagre.layout(dagreGraph);

  const layoutedNodes = nodes.map((node) => {
    const nodeWithPosition = dagreGraph.node(node.id);
    return {
      ...node,
      position: {
        x: nodeWithPosition.x - NODE_WIDTH / 2,
        y: nodeWithPosition.y - NODE_HEIGHT / 2,
      },
    };
  });

  return { nodes: layoutedNodes, edges };
};

export const getNodeHandlePositions = (direction: TreeLayoutDirection = 'TB') => ({
  target: direction === 'TB' ? Position.Top : Position.Right,
  source: direction === 'TB' ? Position.Bottom : Position.Left,
});
