import { lazy, Suspense, useEffect, useState } from 'react';
import { AlertCircle, Check, Download, FileCode2, LockKeyhole, ShieldCheck } from 'lucide-react';
import { PublicationPanel } from './PublicationControls';
import { api, downloadEvidence, type Capabilities, type Run } from './api';

import VerificationDashboard from './VerificationDashboard';
import ProofSummaryExport from './ProofSummaryExport';

const DiffViewer = lazy(() => import('./DiffViewer'));
type Mode = 'patch' | 'verification' | 'evidence' | 'release';

export default function RunResults({ run, mode, caps, busy, action, diffFocus, openDiff, openSource, openTab }: {
  run: Run; mode: Mode; caps: Capabilities | null; busy: boolean; action: (name: string, payload?: unknown) => Promise<void>;
  diffFocus?: { path: string; sourceLine?: number }; openDiff: (path: string) => void;
  openSource: (path: string, line?: number) => void; openTab: (tab: 'verification' | 'evidence') => void;
}) {
  const [exportError, setExportError] = useState('');
  useEffect(() => setExportError(''), [mode, run.id]);
  async function download(extension: string) {
    setExportError('');
    try { await downloadEvidence(`/runs/${run.id}/${extension}`, `omnis-${run.id}.${extension === 'evidence' ? 'json' : extension === 'proof.html' ? 'html' : extension === 'bundle.zip' ? 'zip' : 'diff'}`); }
    catch (err) { setExportError((err as Error).message); }
  }
  const patch = run.artifacts.patch?.data;
  const proof = run.artifacts.proof?.data;
  const status = proof?.verification_status || 'NOT_VERIFIED';
  if (mode === 'patch') {
    if (!patch) return <Pending title="No patch generated" text="A repair is generated only after source-bound approval and baseline execution in the isolated runner." />;
    const file = patch.changes.find(c => c.path === diffFocus?.path) || patch.changes[0];
    return <><div className="report"><div className="report-label">ACTUAL GENERATED PATCH · SHARED BRANCH UNCHANGED</div><p>{patch.summary}</p><div className="diff-files">{patch.changes.map(c => <button key={c.path} className={`button compact ${c.path === file.path ? 'primary' : 'ghost'}`} onClick={() => openDiff(c.path)}><FileCode2 size={14} />{c.path}</button>)}</div></div><Suspense fallback={<Pending title="Opening diff" text="Loading the locally bundled editor." />}><DiffViewer key={file.path} before={file.before} after={file.after} path={file.path} sourceLine={diffFocus?.path === file.path ? diffFocus.sourceLine : undefined} openSource={openSource} /></Suspense><div className="report"><p className="subtle">Patch SHA-256: <code>{patch.patch_sha256}</code></p><button className="button ghost" onClick={() => void download('patch.diff')}><Download size={15} />Download unified diff</button><button className="button ghost" onClick={() => openTab('verification')}>View verification evidence</button>{exportError && <p className="form-error" role="alert">{exportError}</p>}</div></>;
  }
  if (mode === 'verification') return <>
    <VerificationDashboard run={run} openDiff={openDiff} openProof={() => openTab('evidence')}
      downloadBundle={() => void download('bundle.zip')} />
    {exportError && <p className="form-error" role="alert">{exportError}</p>}
  </>;
  if (mode === 'release') return <PublicationPanel run={run} caps={caps} busy={busy} action={action} />;
  return <div className="report"><div className="report-label">REPAIR PROOF <span className={`status-tag ${['REJECTED', 'FAILED'].includes(status) ? 'failed' : ''}`}>{status}</span></div><h3>{proof ? 'Evidence-backed outcome' : 'Investigation evidence so far'}</h3><p>{proof?.scope || 'The workflow is incomplete. Exports include the evidence recorded so far and identify missing verification.'}</p>{proof && <><p>Proof ID: <code>{proof.proof_id}</code></p><ul>{proof.concerns.map((x, i) => <li key={i}>{x}</li>)}</ul></>}<div className="evidence-checks">{[['Patch', Boolean(patch)], ['Baseline tests', Boolean(run.artifacts.baseline_tests)], ['Post-change tests', Boolean(run.artifacts.tests)], ['Security analysis', Boolean(run.artifacts.security)], ['Independent review', Boolean(run.artifacts.review)], ['Final proof', Boolean(proof)]].map(([name, done]) => <div key={String(name)}>{done ? <Check size={15} /> : <AlertCircle size={15} />}{name}: {done ? 'recorded' : 'not recorded'}</div>)}</div>{Object.entries(run.artifacts).map(([kind, artifact]) => <div className="hash-row" key={kind}><span>{kind}</span><code>{artifact.sha256}</code></div>)}<div className="export-actions"><button className="button primary" onClick={() => void download('evidence')}><Download size={16} />Export JSON</button><button className="button ghost" onClick={() => void download('proof.html')}><Download size={16} />Export HTML report</button><button className="button ghost" onClick={() => void download('bundle.zip')}><Download size={16} />Download proof bundle</button></div><ProofSummaryExport key={run.id} runId={run.id} /><p className="subtle">The bundle contains the captured source, reports, patch when available, and an offline Python verifier. Treat private repository exports as private.</p><IntegrityCheck key={run.id + run.updated_at} runId={run.id} version={run.updated_at} />{exportError && <p className="form-error" role="alert">{exportError}</p>}<p className="subtle">{proof?.integrity_note || 'Hashes support integrity checks; they are not signatures or proof of correctness.'}</p></div>;
}

function Pending({ title, text }: { title: string; text: string }) {
  return <div className="empty-state"><div className="empty-icon"><LockKeyhole size={25} /></div><h3>{title}</h3><p>{text}</p></div>;
}

type IntegrityReport = { integrity_valid: boolean; recorded_status?: string; recomputed_status: string; errors: string[]; policy_concerns?: string[]; scope?: string };
function IntegrityCheck({ runId, version }: { runId: string; version: string }) {
  const [report, setReport] = useState<IntegrityReport | null>(null);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => { setReport(null); setError(''); }, [runId, version]);
  async function check() {
    setChecking(true); setError('');
    try { setReport(await api<IntegrityReport>(`/runs/${runId}/integrity`)); }
    catch (err) { setError((err as Error).message); } finally { setChecking(false); }
  }
  return <><button className="button ghost" disabled={checking} onClick={() => void check()}><ShieldCheck size={16} />{checking ? 'Checking recorded evidence…' : 'Check evidence integrity'}</button>{report && <div className={`integrity-result ${report.integrity_valid ? '' : 'invalid'}`} role="status"><h4>{report.integrity_valid ? 'Recorded evidence is internally consistent' : 'Evidence consistency check failed'}</h4><p>Recomputed repair status: <strong>{report.recomputed_status}</strong></p>{report.errors.map((message, i) => <p key={i}>{message}</p>)}<p>{report.scope || 'No tests were rerun by this integrity check.'}</p></div>}{error && <p className="form-error" role="alert">{error}</p>}</>;
}
