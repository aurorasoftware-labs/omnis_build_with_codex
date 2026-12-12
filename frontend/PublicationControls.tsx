import { useEffect, useState } from 'react';
import { Check, Download, GitMerge, GitPullRequest, LockKeyhole } from 'lucide-react';
import { api, downloadEvidence, type Capabilities, type Run } from './api';
import { useAuth } from './auth-context';

export function PlanApproval({ run, caps, busy, action }: { run: Run; caps: Capabilities | null; busy: boolean; action: (name: string, payload?: unknown) => Promise<void> }) {
  const guest = useAuth().user.is_demo;
  const [mode, setMode] = useState('manual');
  const [consent, setConsent] = useState(false);
  useEffect(() => { setMode('manual'); setConsent(false); }, [run.id, run.artifacts.plan?.sha256]);
  const automaticAvailable = !guest && run.source === 'github' && caps?.github_release_enabled && caps?.github_connected;
  return <div className="approval-box publication-choice"><span className="eyebrow">YOUR APPROVAL</span><h4>Approve the repair plan</h4>
    <p>{guest ? 'Approval starts an isolated repair of the captured snapshot. The demo repository stays unchanged.' : 'The repair uses this exact source snapshot and plan. Only a verified outcome can be published.'}</p>
    {!guest && <label>After verification<select value={mode} onChange={e => { setMode(e.target.value); setConsent(false); }}>
      <option value="manual">Pause for my release approval</option><option value="draft_pr" disabled={!automaticAvailable}>Create a draft pull request automatically</option><option value="merge" disabled={!automaticAvailable}>Publish and merge the verified repair automatically</option>
    </select></label>}
    {!guest && !automaticAvailable && run.source === 'github' && <p className="subtle">Automatic publication needs an enabled GitHub release service and your connected GitHub account. Connect it in Configuration.</p>}
    {mode !== 'manual' && <label className="consent-check"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} />I authorise {mode === 'merge' ? 'a pull request and fast-forward update of' : 'a draft pull request into'} {run.repository} / {run.branch} after verification. {mode === 'merge' && 'Protected branches, changed source and unsuccessful GitHub checks block merging.'}</label>}
    <button className="button primary" disabled={busy || (mode !== 'manual' && !consent)} onClick={() => void action('approve', { plan_hash: run.artifacts.plan!.sha256, publication_mode: mode })}><Check size={16} />{busy ? 'Approving…' : 'Approve plan & start repair'}</button>
  </div>;
}

export function PublicationPanel({ run, caps, busy, action }: { run: Run; caps: Capabilities | null; busy: boolean; action: (name: string, payload?: unknown) => Promise<void> }) {
  const guest = useAuth().user.is_demo;
  const [mode, setMode] = useState('github_pr');
  const [consent, setConsent] = useState(false);
  const [preview, setPreview] = useState<{ pull_request_title: string; pull_request_body: string | null } | null>(null);
  const [error, setError] = useState('');
  useEffect(() => { setConsent(false); setPreview(null); setError(''); if (!guest && run.artifacts.proof) void api<typeof preview>(`/runs/${run.id}/release-preview`).then(setPreview).catch(e => setError(e.message)); }, [guest, run.id, run.artifacts.proof?.sha256]);
  const proof = run.artifacts.proof;
  const verified = Boolean(proof && ['VERIFIED', 'VERIFIED_WITH_WARNINGS'].includes(proof.data.verification_status));
  const release = run.artifacts.release?.data;
  const created = release || run.artifacts.release_pr?.data;
  const available = Boolean(caps?.github_release_enabled && caps?.github_connected);
  const policy = run.artifacts.publication_policy;
  const modeLabel = policy && run.approval?.publication_policy_hash === policy.sha256
    ? policy.data.mode === 'merge' ? 'Automatic publish and merge' : 'Automatic draft pull request'
    : 'Manual approval';
  return <div className="report publication-panel"><span className="eyebrow">{guest ? 'DEMO RELEASE' : 'GITHUB PUBLICATION'}</span><h3>{guest ? 'Download the repair evidence' : release?.merged ? 'Repair published and merged' : created?.pull_request_url ? 'Your pull request' : 'From verified repair to your repository'}</h3>
    <p><strong>{run.repository}</strong> / {run.branch}</p>
    {guest && <p>The demo patch and proof are available as a download. Each new guest investigation starts from the original demo source.</p>}
    <div className="publication-summary"><span>Verification <strong>{proof?.data.verification_status || 'NOT_VERIFIED'}</strong></span><span>Publication policy <strong>{modeLabel}</strong></span></div>
    {created?.pull_request_url && <a className="button primary" href={created.pull_request_url} target="_blank" rel="noreferrer"><GitPullRequest size={16} />Open {created.draft ? 'draft pull request' : 'pull request'}</a>}
    {release?.merged && <p className="success-message" role="status">The verified commit was fast-forwarded to {run.branch}. Any repository workflows configured for that branch may now run.</p>}
    {release?.merge_blocked && <div className="notice-inline" role="status">{release.merge_blocked}</div>}
    {run.state === 'RELEASE_PREPARATION' && <p role="status">Publication is running. GitHub checks can take a few minutes.</p>}
    {preview?.pull_request_body && <details><summary>Review the proposed pull request</summary><h4>{preview.pull_request_title}</h4><pre>{preview.pull_request_body}</pre></details>}
    {!verified && <div className="notice-inline"><LockKeyhole size={16} />Publication stays locked until the repair has a verified proof.</div>}
    {verified && run.state === 'AWAITING_RELEASE_APPROVAL' && <>
      <button className="button ghost" disabled={busy} onClick={() => void action('release', { proof_hash: proof!.sha256, action: 'download' })}><Download size={16} />Finish with a downloadable repair</button>
      {!guest && run.source === 'github' && <div className="approval-box"><label>Publish this repair<select value={mode} onChange={e => { setMode(e.target.value); setConsent(false); }}><option value="github_pr">Create a draft pull request</option><option value="github_merge" disabled={proof?.data.verification_status !== 'VERIFIED'}>Create a pull request and merge the verified commit</option></select></label>
        <label className="consent-check"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} />I approve this exact proof and patch for {run.repository} / {run.branch}{mode === 'github_merge' ? ', including updating that base branch when checks allow it.' : '.'}</label>
        <button className="button primary" disabled={busy || !consent || !available} onClick={() => void action('release', { proof_hash: proof!.sha256, action: mode })}>{mode === 'github_merge' ? <GitMerge size={16} /> : <GitPullRequest size={16} />}{busy ? 'Publishing…' : mode === 'github_merge' ? 'Publish & merge' : 'Create draft pull request'}</button>
        {!available && <p className="subtle">Connect GitHub in Configuration with repository Contents and Pull requests write access. Automatic merging also reads Checks and Commit statuses. The operator must enable GitHub publication.</p>}
      </div>}
    </>}
    <button className="button ghost" disabled={!run.artifacts.patch} onClick={() => { setError(''); void downloadEvidence(`/runs/${run.id}/bundle.zip`, `omnis-${run.id}.zip`).catch(e => setError(e.message)); }}><Download size={16} />Download source, patch & proof</button>
    {error && <p className="form-error" role="alert">{error}</p>}
  </div>;
}
