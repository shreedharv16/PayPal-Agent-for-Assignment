import { useCallback } from 'react';
import { useQuery } from '@tanstack/react-query';
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { getWorkflowGraph } from '../services/api';

const WorkflowPage = () => {
  const { data: graphData, isLoading } = useQuery({
    queryKey: ['workflow'],
    queryFn: getWorkflowGraph,
  });

  // Convert graph data to ReactFlow format with optimized layout
  const initialNodes = graphData?.nodes.map((node) => {
    const nodeTypeColors = {
      process: { bg: 'bg-blue-50', border: 'border-blue-500', text: 'text-blue-700' },
      router: { bg: 'bg-purple-50', border: 'border-purple-500', text: 'text-purple-700' },
      action: { bg: 'bg-green-50', border: 'border-green-500', text: 'text-green-700' },
      special: { bg: 'bg-yellow-50', border: 'border-yellow-500', text: 'text-yellow-700' },
      error: { bg: 'bg-red-50', border: 'border-red-500', text: 'text-red-700' },
    };

    // Custom positioning for better workflow visualization
    const positions = {
      prepare: { x: 400, y: 0 },
      
      // 4-way split after prepare
      memory: { x: 0, y: 180 },
      rag: { x: 250, y: 180 },
      system: { x: 500, y: 180 },
      route: { x: 750, y: 180 },
      
      // Action flow path
      plan: { x: 750, y: 360 },
      execute: { x: 750, y: 540 },
      
      // Error handler
      error_handler: { x: 950, y: 540 },
      
      // Final synthesis
      synthesize: { x: 400, y: 720 },
    };

    const colors = nodeTypeColors[node.type] || nodeTypeColors.process;

    return {
      id: node.id,
      type: 'default',
      position: positions[node.id] || { x: 0, y: 0 },
      data: {
        label: (
          <div className="px-4 py-3">
            <div className="font-semibold text-sm mb-1">{node.label}</div>
            <div className="text-xs text-gray-600">{node.description}</div>
          </div>
        ),
      },
      style: {
        border: `2px solid`,
        borderRadius: '12px',
        padding: 0,
        minWidth: 200,
      },
      className: `${colors.bg} ${colors.border}`,
    };
  }) || [];

  const initialEdges = graphData?.edges.map((edge, idx) => ({
    id: `edge-${idx}`,
    source: edge.from,
    target: edge.to,
    label: edge.label,
    type: 'smoothstep',
    animated: edge.label === 'retry',
    style: {
      strokeWidth: 2,
      stroke: edge.label === 'error' ? '#ef4444' : 
             edge.label === 'memory' ? '#eab308' : 
             edge.label === 'rag' ? '#f97316' :
             edge.label === 'system' ? '#8b5cf6' :
             '#0ea5e9',
    },
  })) || [];

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-datazoic-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Loading workflow...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-6">
        <h1 className="text-2xl font-bold text-gray-900">Workflow Visualization</h1>
        <p className="text-sm text-gray-500 mt-1">
          {graphData?.description || "Interactive LangGraph workflow showing the agent's decision-making process"}
        </p>

        {/* Legend */}
        <div className="mt-4 flex flex-wrap gap-3">
          <div className="flex items-center gap-2 text-sm">
            <div className="w-3 h-3 rounded bg-blue-500"></div>
            <span className="text-gray-600">Process</span>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <div className="w-3 h-3 rounded bg-purple-500"></div>
            <span className="text-gray-600">Router</span>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <div className="w-3 h-3 rounded bg-green-500"></div>
            <span className="text-gray-600">Action</span>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <div className="w-3 h-3 rounded bg-yellow-500"></div>
            <span className="text-gray-600">Special</span>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <div className="w-3 h-3 rounded bg-red-500"></div>
            <span className="text-gray-600">Error</span>
          </div>
        </div>
      </div>

      {/* Flow Diagram */}
      <div className="flex-1 bg-gray-50">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          fitView
          attributionPosition="bottom-left"
        >
          <Background color="#e5e7eb" gap={16} />
          <Controls />
          <MiniMap
            nodeColor={(node) => {
              if (node.className.includes('blue')) return '#3b82f6';
              if (node.className.includes('purple')) return '#a855f7';
              if (node.className.includes('green')) return '#22c55e';
              if (node.className.includes('yellow')) return '#eab308';
              if (node.className.includes('red')) return '#ef4444';
              return '#6b7280';
            }}
          />
        </ReactFlow>
      </div>
    </div>
  );
};

export default WorkflowPage;

