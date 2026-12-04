import { useMemo, useState } from 'react';
import dagre from '@dagrejs/dagre';
import {
  Background,
  Controls,
  Handle,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { X } from 'lucide-react';
import type { GraphNodeKind, RepoGraph, RepoGraphNode } from '@/api';
import { Badge } from '@/components/ui/badge';

type CustomNodeData = {
  graphNode: RepoGraphNode;
  selected: boolean;
  width: number;
  height: number;
};

const KIND_STYLES: Record<
  GraphNodeKind,
  { border: string; bg: string; dot: string; label: string }
> = {
  module: {
    border: 'rgb(var(--info))',
    bg: 'rgb(var(--info-tint))',
    dot: 'rgb(var(--info-2))',
    label: 'module',
  },
  class: {
    border: 'rgb(var(--ember))',
    bg: 'rgb(var(--ember-tint))',
    dot: 'rgb(var(--ember))',
    label: 'class',
  },
  function: {
    border: 'rgb(var(--pass))',
    bg: 'rgb(var(--pass-tint))',
    dot: 'rgb(var(--pass-2))',
    label: 'function',
  },
};

function DependencyNode({ data }: NodeProps<Node<CustomNodeData>>) {
  const { graphNode, selected, width, height } = data;
  const style = KIND_STYLES[graphNode.kind];

  return (
    <div
      style={{
        width,
        height,
        borderColor: selected ? 'rgb(var(--ember))' : style.border,
        backgroundColor: style.bg,
      }}
      className="flex flex-col justify-center rounded-md border px-3 py-2 shadow-md transition-shadow"
    >
      <Handle type="target" position={Position.Left} className="!h-2 !w-2 !bg-[rgb(var(--dim))] !border-0" />
      <div className="flex items-center gap-1.5">
        <span
          className="h-2 w-2 shrink-0 rounded-full"
          style={{ backgroundColor: style.dot }}
        />
        <span className="truncate font-mono text-xs font-semibold text-[rgb(var(--text))]">
          {graphNode.label}
        </span>
      </div>
      <div className="mt-0.5 flex items-center justify-between text-[10px] text-[rgb(var(--muted))]">
        <span>{graphNode.kind}</span>
        <span className="font-mono">c={graphNode.centrality.toFixed(2)}</span>
      </div>
      <Handle type="source" position={Position.Right} className="!h-2 !w-2 !bg-[rgb(var(--dim))] !border-0" />
    </div>
  );
}

const nodeTypes = {
  dependency: DependencyNode,
};

function getNodeDimensions(centrality: number): { width: number; height: number } {
  const clamped = Math.max(0, Math.min(1, centrality));
  const width = Math.round(150 + clamped * 110);
  const height = Math.round(52 + clamped * 22);
  return { width, height };
}

export function RepoDependencyGraph({ graph }: { graph: RepoGraph }) {
  const [selectedNode, setSelectedNode] = useState<RepoGraphNode | null>(null);

  const { nodes, edges } = useMemo(() => {
    const g = new dagre.graphlib.Graph();
    g.setGraph({ rankdir: 'LR', nodesep: 36, ranksep: 72, marginx: 24, marginy: 24 });
    g.setDefaultEdgeLabel(() => ({}));

    const sizeMap = new Map<string, { width: number; height: number }>();
    for (const n of graph.nodes) {
      const dims = getNodeDimensions(n.centrality);
      sizeMap.set(n.id, dims);
      g.setNode(n.id, dims);
    }

    for (const e of graph.edges) {
      g.setEdge(e.source, e.target);
    }

    dagre.layout(g);

    const rfNodes: Node<CustomNodeData>[] = graph.nodes.map((n) => {
      const pos = g.node(n.id);
      const dims = sizeMap.get(n.id) ?? { width: 170, height: 56 };
      return {
        id: n.id,
        type: 'dependency',
        position: {
          x: pos.x - dims.width / 2,
          y: pos.y - dims.height / 2,
        },
        data: {
          graphNode: n,
          selected: selectedNode?.id === n.id,
          width: dims.width,
          height: dims.height,
        },
      };
    });

    const rfEdges: Edge[] = graph.edges.map((e, idx) => ({
      id: `${e.source}-${e.target}-${e.kind}-${idx}`,
      source: e.source,
      target: e.target,
      label: e.kind,
      type: 'smoothstep',
      animated: e.kind === 'calls',
      style: {
        stroke:
          e.kind === 'calls' ? 'rgb(var(--ember))' : e.kind === 'imports' ? 'rgb(var(--info))' : 'rgb(var(--g-500))',
        strokeWidth: 1.5,
      },
      labelStyle: { fill: 'rgb(var(--muted))', fontSize: 10, fontFamily: 'JetBrains Mono, monospace' },
      labelBgStyle: { fill: 'rgb(var(--bg))', fillOpacity: 0.85 },
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: e.kind === 'calls' ? 'rgb(var(--ember))' : e.kind === 'imports' ? 'rgb(var(--info))' : 'rgb(var(--g-500))',
      },
    }));

    return { nodes: rfNodes, edges: rfEdges };
  }, [graph, selectedNode]);

  const relatedEdges = useMemo(() => {
    if (!selectedNode) return { incoming: [], outgoing: [] };
    return {
      incoming: graph.edges.filter((e) => e.target === selectedNode.id),
      outgoing: graph.edges.filter((e) => e.source === selectedNode.id),
    };
  }, [graph.edges, selectedNode]);

  if (graph.nodes.length === 0) {
    return (
      <div className="flex h-[440px] items-center justify-center rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))] text-sm text-[rgb(var(--muted))]">
        No dependency graph nodes extracted for this repository.
      </div>
    );
  }

  return (
    <div className="relative flex h-[480px] overflow-hidden rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--bg))]">
      <div className="relative flex-1">
        {/* Legend */}
        <div className="pointer-events-none absolute left-3 top-3 z-10 flex items-center gap-3 rounded-md border border-[rgb(var(--border))] bg-[rgb(var(--surface))]/90 px-3 py-1.5 text-[11px] text-[rgb(var(--muted))]">
          {(['module', 'class', 'function'] as GraphNodeKind[]).map((kind) => (
            <span key={kind} className="flex items-center gap-1.5">
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: KIND_STYLES[kind].dot }}
              />
              {kind}
            </span>
          ))}
          <span className="border-l border-[rgb(var(--border))] pl-2.5 text-[rgb(var(--dim))]">
            size ∝ centrality
          </span>
        </div>

        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          onNodeClick={(_, node) => setSelectedNode(node.data.graphNode)}
          onPaneClick={() => setSelectedNode(null)}
        >
          <Background color="rgb(var(--elevated))" gap={20} />
          <Controls />
        </ReactFlow>
      </div>

      {selectedNode && (
        <aside
          aria-label="Selected symbol details"
          className="w-72 shrink-0 overflow-y-auto border-l border-[rgb(var(--border))] bg-[rgb(var(--surface))] p-4"
        >
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="font-mono text-xs font-semibold text-[rgb(var(--text))]">
                {selectedNode.label}
              </div>
              <div className="mt-0.5 font-mono text-[11px] text-[rgb(var(--dim))] break-all">
                {selectedNode.id}
              </div>
            </div>
            <button
              type="button"
              onClick={() => setSelectedNode(null)}
              aria-label="Close node inspector"
              className="rounded p-1 text-[rgb(var(--muted))] hover:bg-[rgb(var(--elevated))] hover:text-[rgb(var(--text))]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <dl className="mt-4 space-y-2.5 text-xs">
            <div className="flex items-center justify-between">
              <dt className="text-[rgb(var(--muted))]">Kind</dt>
              <dd>
                <Badge variant="default" className="font-mono">
                  {selectedNode.kind}
                </Badge>
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[rgb(var(--muted))]">File</dt>
              <dd className="font-mono text-[rgb(var(--text))] text-right break-all">{selectedNode.file}</dd>
            </div>
            <div className="flex items-center justify-between">
              <dt className="text-[rgb(var(--muted))]">Centrality</dt>
              <dd className="font-mono text-[rgb(var(--text))]">{selectedNode.centrality.toFixed(3)}</dd>
            </div>
          </dl>

          <div className="mt-5 space-y-3 border-t border-[rgb(var(--border))] pt-3">
            <div>
              <h4 className="text-[11px] font-semibold uppercase tracking-wider text-[rgb(var(--muted))]">
                Outgoing ({relatedEdges.outgoing.length})
              </h4>
              {relatedEdges.outgoing.length === 0 ? (
                <p className="mt-1 text-xs text-[rgb(var(--dim))]">None</p>
              ) : (
                <ul className="mt-1.5 space-y-1">
                  {relatedEdges.outgoing.map((e, idx) => (
                    <li
                      key={`${e.target}-${idx}`}
                      className="flex items-center justify-between gap-2 rounded bg-[rgb(var(--bg))] px-2 py-1 font-mono text-[11px]"
                    >
                      <span className="truncate text-[rgb(var(--text))]">{e.target}</span>
                      <span className="shrink-0 text-[rgb(var(--dim))]">{e.kind}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div>
              <h4 className="text-[11px] font-semibold uppercase tracking-wider text-[rgb(var(--muted))]">
                Incoming ({relatedEdges.incoming.length})
              </h4>
              {relatedEdges.incoming.length === 0 ? (
                <p className="mt-1 text-xs text-[rgb(var(--dim))]">None</p>
              ) : (
                <ul className="mt-1.5 space-y-1">
                  {relatedEdges.incoming.map((e, idx) => (
                    <li
                      key={`${e.source}-${idx}`}
                      className="flex items-center justify-between gap-2 rounded bg-[rgb(var(--bg))] px-2 py-1 font-mono text-[11px]"
                    >
                      <span className="truncate text-[rgb(var(--text))]">{e.source}</span>
                      <span className="shrink-0 text-[rgb(var(--dim))]">{e.kind}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </aside>
      )}
    </div>
  );
}
