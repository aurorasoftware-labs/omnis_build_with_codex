import { Background, ReactFlow, Handle, Position, type NodeProps, type Node, type Edge } from '@xyflow/react';
import { Check, Circle, LockKeyhole, LoaderCircle, Pause } from 'lucide-react';
import '@xyflow/react/dist/style.css';
import type { Run } from './api';

type StageData = { label: string; detail: string; status: 'done' | 'active' | 'waiting' | 'blocked' };
type StageNode = Node<StageData>;

function Stage({ data }: NodeProps<StageNode>) {
  const Icon = data.status === 'done' ? Check : data.status === 'active' ? LoaderCircle : data.status === 'blocked' ? Pause : Circle;
  return <div className={`stage-node ${data.status}`}>
    <Handle type="target" position={Position.Left} />
    <div className="stage-label"><Icon size={15} className={data.status === 'active' ? 'spin' : ''} /><strong>{data.label}</strong></div>
    <span title={data.detail}>{data.detail}</span><Handle type="source" position={Position.Right} />
  </div>;
}
const nodeTypes = { stage: Stage };

export default function Workflow({ run }: { run: Run | null }) {
  const state = run?.state;
  const indexed = Boolean(run?.artifacts.repository);
  const diagnosed = Boolean(run?.artifacts.diagnosis);
  const planned = Boolean(run?.artifacts.plan);
  const items: StageData[] = [
    { label: 'Repository', detail: indexed ? 'Source indexed' : 'Read & understand', status: indexed ? 'done' : state === 'REPOSITORY_ANALYSIS' ? 'active' : 'waiting' },
    { label: 'Issue', detail: run?.artifacts.issue ? 'Structured issue recorded' : 'Expected vs actual', status: run?.artifacts.issue ? 'done' : state === 'ISSUE_ANALYSIS' ? 'active' : 'waiting' },
    { label: 'Diagnosis', detail: diagnosed ? 'Hypothesis recorded' : state === 'AWAITING_CONFIGURATION' ? 'Model setup needed' : 'Investigate the cause', status: diagnosed ? 'done' : state === 'AWAITING_CONFIGURATION' ? 'blocked' : ['DIAGNOSIS', 'ISSUE_ANALYSIS'].includes(state || '') ? 'active' : 'waiting' },
    { label: 'Repair plan', detail: planned ? 'Plan recorded' : 'Propose changes', status: planned ? 'done' : state === 'REPAIR_PLANNING' ? 'active' : 'waiting' },
    { label: 'Approval', detail: run?.approval ? 'Owner approved' : 'Human checkpoint', status: run?.approval ? 'done' : state === 'AWAITING_APPROVAL' ? 'blocked' : 'waiting' },
    { label: 'Repair', detail: run?.artifacts.patch ? 'Validated patch recorded' : state === 'AWAITING_SANDBOX' ? 'Runner setup needed' : 'Isolated source changes', status: run?.artifacts.patch ? 'done' : state === 'AWAITING_SANDBOX' ? 'blocked' : ['SANDBOX_INITIALIZATION', 'BASELINE_TEST_EXECUTION', 'REPAIR_EXECUTION'].includes(state || '') ? 'active' : 'waiting' },
    { label: 'Tests', detail: run?.artifacts.tests ? `Exit ${run.artifacts.tests.data.exit_code} · ${run.artifacts.tests.data.counts.tests} tests` : 'Before & after execution', status: run?.artifacts.tests ? 'done' : state === 'TEST_EXECUTION' ? 'active' : 'waiting' },
    { label: 'Security', detail: run?.artifacts.security ? `${run.artifacts.security.data.findings.length} findings recorded` : 'Scoped source checks', status: run?.artifacts.security ? 'done' : state === 'SECURITY_ANALYSIS' ? 'active' : 'waiting' },
    { label: 'Review', detail: run?.artifacts.review ? run.artifacts.review.data.decision : 'Independent context', status: run?.artifacts.review ? 'done' : state === 'INDEPENDENT_REVIEW' ? 'active' : 'waiting' },
    { label: 'Repair Proof', detail: run?.artifacts.proof?.data.verification_status || 'Evidence-backed outcome', status: run?.artifacts.proof ? 'done' : state === 'REPAIR_PROOF_GENERATION' ? 'active' : 'waiting' },
    { label: 'Release', detail: run?.artifacts.release ? 'Preparation recorded' : 'Owner approval required', status: run?.artifacts.release ? 'done' : state === 'AWAITING_RELEASE_APPROVAL' ? 'blocked' : state === 'RELEASE_PREPARATION' ? 'active' : 'waiting' },
  ];
  const nodes: StageNode[] = items.map((data, i) => ({ id: String(i), type: 'stage', position: { x: i * 184, y: 25 }, data, draggable: false }));
  const edges: Edge[] = items.slice(1).map((_, i) => ({ id: `e${i}`, source: String(i), target: String(i + 1),
    style: { stroke: items[i].status === 'done' ? '#91bd61' : '#343940', strokeWidth: 1.3 } }));
  return <section className="workflow panel">
    <div className="panel-heading"><div><span className="eyebrow">CONTROLLED AUTONOMY</span><h2>Engineering pipeline</h2></div><span className="subtle inline"><LockKeyhole size={13} /> Approval before execution</span></div>
    <div className="flow-container" role="region" aria-label="Engineering stages, scroll horizontally to inspect all stages" tabIndex={0}><ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} fitView fitViewOptions={{ padding: 0.04 }}
      nodesConnectable={false} nodesDraggable={false} elementsSelectable={false} panOnDrag zoomOnScroll={false}
      zoomOnPinch={false} zoomOnDoubleClick={false} minZoom={0.45} maxZoom={1}>
      <Background color="#30343a" gap={18} size={1} />
    </ReactFlow></div>
    <div className="flow-caption"><span className="inline"><span className="tiny-dot green" /> Recorded stage</span><span className="inline"><span className="tiny-dot amber" /> Needs attention</span><span className="inline"><span className="tiny-dot gray" /> Not run</span><span className="flow-truth">States follow backend evidence</span></div>
  </section>;
}
