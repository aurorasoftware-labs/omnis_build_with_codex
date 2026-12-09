import { lazy, Suspense, useEffect, useState } from 'react';
import { AlertCircle, Check, Download, FileCode2, GitPullRequest, LockKeyhole, ShieldCheck } from 'lucide-react';
import { api, downloadEvidence, type Capabilities, type Run, type TestReport } from './api';

const DiffViewer = lazy(() => import('./DiffViewer'));
type Mode = 'patch' | 'verification' | 'evidence' | 'release';

export default function RunResults({ run, mode, caps, busy, action }: { run: Run; mode: Mode; caps: Capabilities | null; busy: boolean; action: (name: string, payload?: unknown) => Promise<void> }) {
  const [path, setPath] = useState('');
  const [consent, setConsent] = useState(false);
  const [exportError, setExportError] = useState('');
  useEffect(() => { setConsent(false); }, [run.id, run.artifacts.proof?.sha256]);
  async function download(extension: string) {
    setExportError('');
    try { await downloadEvidence(`/runs/${run.id}/${extension}`, `omnis-${run.id}.${extension === 'evidence' ? 'json' : extension === 'proof.html' ? 'html' : extension === 'bundle.zip' ? 'zip' : 'diff'}`); }
    catch (err) { setExportError((err as Error).message); }
  }
  const patch = run.artifacts.patch?.data;
  const proof = run.artifacts.proof?.data;
  const status = proof?.verification_status || 'NOT_VERIFIED';
  const verified = ['VERIFIED', 'VERIFIED_WITH_WARNINGS'].includes(status);
  if (mode === 'patch') {
    if (!patch) return <Pending title="No patch generated" text="A repair is generated only after source-bound approval and baseline execution in the isolated runner." />;
    const file = patch.changes.find(c => c.path === path) || patch.changes[0];
    return <><div className="report"><div className="report-label">ACTUAL GENERATED PATCH · SHARED BRANCH UNCHANGED</div><p>{patch.summary}</p><div className="diff-files">{patch.changes.map(c => <button key={c.path} className={`button compact ${c.path === file.path ? 'primary' : 'ghost'}`} onClick={() => setPath(c.path)}><FileCode2 size={14} />{c.path}</button>)}</div></div><Suspense fallback={<Pending title="Opening diff" text="Loading the locally bundled editor." />}><DiffViewer before={file.before} after={file.after} path={file.path} /></Suspense><div className="report"><p className="subtle">Patch SHA-256: <code>{patch.patch_sha256}</code></p><button className="button ghost" onClick={() => void download('patch.diff')}><Download size={15} />Download unified diff</button>{exportError && <p className="form-error" role="alert">{exportError}</p>}</div></>;
  }
  if (mode === 'verification') return <div className="report"><div className="report-label">EXECUTION EVIDENCE · {status.replaceAll('_', ' ')}</div><h3>Baseline and post-change tests</h3><div className="test-comparison"><Tests title="Before repair" report={run.artifacts.baseline_tests?.data} /><Tests title="After repair" report={run.artifacts.tests?.data} /></div><h3>Scoped security analysis</h3>{run.artifacts.security ? <><p>{run.artifacts.security.data.scope}</p>{run.artifacts.security.data.findings.length ? run.artifacts.security.data.findings.map((f, i) => <div className={`finding ${f.severity}`} key={i}><strong>{f.severity.toUpperCase()} · {f.rule}</strong><code>{f.path}:{f.line}</code><p>{f.message}</p></div>) : <div className="notice-inline"><ShieldCheck size={16} />No findings from the performed checks. This is not a comprehensive security audit.</div>}<p>Dependency advisory scan: {run.artifacts.security.data.dependency_scan}</p><ul>{run.artifacts.security.data.limitations.map(x => <li key={x}>{x}</li>)}</ul></> : <p>Security checks have not run.</p>}<h3>Independent review</h3>{run.artifacts.review ? <><span className={`status-tag ${run.artifacts.review.data.decision !== 'approve' ? 'failed' : ''}`}>{run.artifacts.review.data.decision.toUpperCase()}</span><p>{run.artifacts.review.data.summary}</p><p>{run.artifacts.review.data.context_independence}</p><p>Test evidence judged adequate: {run.artifacts.review.data.tests_adequate ? 'Yes' : 'No'}</p><ul>{[...run.artifacts.review.data.concerns, ...run.artifacts.review.data.required_corrections].map((x, i) => <li key={i}>{x}</li>)}</ul></> : <p>Independent review has not run. The repair agent cannot approve its own work.</p>}</div>;
  if (mode === 'release') return <div className="report"><div className="report-label">HUMAN RELEASE CHECKPOINT</div><h3>Release preparation</h3><p>Proposed branch: <code>codex/omnis-{run.id.slice(0, 12)}</code><br />Repository: {run.repository}<br />Base branch: {run.branch}<br />Commit message: fix: {run.title}</p><ReleaseDescription runId={run.id} proofHash={run.artifacts.proof?.sha256} /><p>Current verification: <strong>{status}</strong>. A verified proof and an exact-hash owner approval are required before release preparation.</p>{run.artifacts.release && <div className="notice-inline"><Check size={16} /><span>Release preparation recorded. {run.artifacts.release.data.pull_request_url && <a href={run.artifacts.release.data.pull_request_url} target="_blank" rel="noreferrer">Open draft pull request</a>}</span></div>}{run.state === 'AWAITING_RELEASE_APPROVAL' && verified && <><div className="approval-box"><p>Prepare the downloadable patch and release record. This action does not push a branch, create a PR, merge, or deploy.</p><button className="button primary" disabled={busy} onClick={() => void action('release', { proof_hash: run.artifacts.proof!.sha256, action: 'download' })}><Download size={16} />Approve download preparation</button></div>{run.source === 'github' && <div className="approval-box external"><p>Create a new branch in {run.repository} and a <strong>draft pull request</strong> against {run.branch}. These are externally visible changes. No merge or deployment is performed.</p><label className="consent-check"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} />I approve this exact patch and proof for the proposed branch and draft PR.</label><button className="button ghost" disabled={busy || !consent || !caps?.github_release_enabled} onClick={() => void action('release', { proof_hash: run.artifacts.proof!.sha256, action: 'github_pr' })}><GitPullRequest size={16} />Create approved draft PR</button>{!caps?.github_release_enabled && <p className="subtle">External release is disabled in backend configuration.</p>}</div>}</>}{!verified && <div className="notice-inline"><LockKeyhole size={16} />Release is blocked until required verification establishes an eligible outcome.</div>}</div>;
  return <div className="report"><div className="report-label">REPAIR PROOF <span className={`status-tag ${['REJECTED', 'FAILED'].includes(status) ? 'failed' : ''}`}>{status}</span></div><h3>{proof ? 'Evidence-backed outcome' : 'Investigation evidence so far'}</h3><p>{proof?.scope || 'The workflow is incomplete. Exports include the evidence recorded so far and identify missing verification.'}</p>{proof && <><p>Proof ID: <code>{proof.proof_id}</code></p><ul>{proof.concerns.map((x, i) => <li key={i}>{x}</li>)}</ul></>}<div className="evidence-checks">{[['Patch', Boolean(patch)], ['Baseline tests', Boolean(run.artifacts.baseline_tests)], ['Post-change tests', Boolean(run.artifacts.tests)], ['Security analysis', Boolean(run.artifacts.security)], ['Independent review', Boolean(run.artifacts.review)], ['Final proof', Boolean(proof)]].map(([name, done]) => <div key={String(name)}>{done ? <Check size={15} /> : <AlertCircle size={15} />}{name}: {done ? 'recorded' : 'not recorded'}</div>)}</div>{Object.entries(run.artifacts).map(([kind, artifact]) => <div className="hash-row" key={kind}><span>{kind}</span><code>{artifact.sha256}</code></div>)}<div className="export-actions"><button className="button primary" onClick={() => void download('evidence')}><Download size={16} />Export JSON</button><button className="button ghost" onClick={() => void download('proof.html')}><Download size={16} />Export HTML report</button><button className="button ghost" onClick={() => void download('bundle.zip')}><Download size={16} />Download proof bundle</button></div><p className="subtle">The bundle contains the captured source, reports, patch when available, and an offline Python verifier. Treat private repository exports as private.</p><IntegrityCheck key={run.id + run.updated_at} runId={run.id} version={run.updated_at} />{exportError && <p className="form-error" role="alert">{exportError}</p>}<p className="subtle">{proof?.integrity_note || 'Hashes support integrity checks; they are not signatures or proof of correctness.'}</p></div>;
}

function Tests({ title, report }: { title: string; report?: TestReport }) {
  return <section className="test-card"><h4>{title}</h4>{report ? <><span className={`status-tag ${report.exit_code ? 'failed' : ''}`}>{report.exit_code ? 'FAILED' : report.counts.tests - report.counts.skipped > 0 ? 'PASSED' : 'NO EXECUTED TESTS'}</span><dl><dt>Tests</dt><dd>{report.counts.tests}</dd><dt>Failures / errors</dt><dd>{report.counts.failures} / {report.counts.errors}</dd><dt>Skipped</dt><dd>{report.counts.skipped}</dd><dt>Exit code</dt><dd>{report.exit_code}</dd><dt>Duration</dt><dd>{report.duration_seconds}s</dd><dt>Environment</dt><dd>{report.environment}</dd><dt>Syntax/build</dt><dd>{report.build.passed ? 'Passed' : 'Failed'}</dd></dl><details><summary>Command and captured output</summary><pre>{report.command?.join(' ')}{'\n\n'}{report.stdout}</pre></details><p className="subtle">Snapshot SHA-256: {report.snapshot_sha256}</p></> : <p>No execution recorded.</p>}</section>;
}

function Pending({ title, text }: { title: string; text: string }) {
  return <div className="empty-state"><div className="empty-icon"><LockKeyhole size={25} /></div><h3>{title}</h3><p>{text}</p></div>;
}

function ReleaseDescription({ runId, proofHash }: { runId: string; proofHash?: string }) {
  const [preview, setPreview] = useState<{ pull_request_title: string; pull_request_body: string | null } | null>(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    setPreview(null); setError('');
    if (proofHash) void api<{ pull_request_title: string; pull_request_body: string | null }>(`/runs/${runId}/release-preview`).then(value => { if (active) setPreview(value); }).catch(err => { if (active) setError((err as Error).message); });
    return () => { active = false; };
  }, [runId, proofHash]);
  return <>{preview?.pull_request_body && <details><summary>Review proposed draft PR title and description</summary><h4>{preview.pull_request_title}</h4><pre style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{preview.pull_request_body}</pre></details>}{error && <p className="form-error" role="alert">{error}</p>}</>;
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
