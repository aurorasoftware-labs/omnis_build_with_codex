import { useState } from 'react';
import { Background, Controls, ReactFlow, type Edge, type Node } from '@xyflow/react';
import { FileCode2 } from 'lucide-react';
import type { RepositoryIndex } from './api';

export default function RepositoryMap({ index, inspect }: { index: RepositoryIndex; inspect: (path: string, line: number) => void }) {
  const [selected, setSelected] = useState(index.files[0]?.path || '');
  const architecture = index.architecture;
  if (!architecture) return <div className="empty-state"><h3>No architecture map in this older snapshot</h3><p>Create a new investigation to capture the expanded repository index.</p></div>;
  const nodes: Node[] = architecture.modules.map((module, i) => ({ id: module.path, position: { x: (i % 4) * 230, y: Math.floor(i / 4) * 110 },
    data: { label: module.path }, style: { width: 200, background: module.is_test ? '#282519' : '#1d281b', color: '#cddbc2', border: '1px solid #536443', fontSize: 13, borderRadius: 6, padding: 14 } }));
  const edges: Edge[] = architecture.dependency_edges.map((edge, i) => ({ id: String(i), source: edge.from, target: edge.to, label: 'imports', style: { stroke: '#899d70' }, labelStyle: { fill: '#adbea0', fontSize: 11 } }));
  const file = index.files.find(f => f.path === selected) || index.files[0];
  return <><div className="report"><div className="report-label">STATIC REPOSITORY INTELLIGENCE</div><h3>{architecture.symbol_count} symbols · {architecture.modules.length} inspected files</h3><p>Frameworks: {architecture.frameworks.join(', ') || 'None detected in inspected source'}<br />Entry points: {architecture.entry_points.join(', ') || 'None confidently identified'}</p></div><div className="module-graph"><ReactFlow nodes={nodes} edges={edges} fitView minZoom={0.3} maxZoom={1.5} nodesDraggable={false} onNodeClick={(_, node) => setSelected(node.id)}><Background color="#344332" gap={18} /><Controls /></ReactFlow></div><div className="report"><h3>Symbols in {file.path}</h3><div className="symbol-list">{file.symbols.length ? file.symbols.map(s => <button className="source-link" key={`${s.name}:${s.line}`} onClick={() => inspect(file.path, s.line)}><FileCode2 size={14} />{s.name} · line {s.line}</button>) : <p>No Python function/class declarations found in this file.</p>}</div><h3>Dependencies and imports</h3><div className="dependency-tags">{architecture.dependencies.map(d => <code key={d}>{d}</code>)}</div><ul>{architecture.limitations.map(x => <li key={x}>{x}</li>)}</ul></div></>;
}
