import { useEffect, useState, type FormEvent } from 'react';
import { AlertCircle, BookOpen, Check, GitFork, KeyRound, LockKeyhole, Settings2, ShieldCheck, Unplug } from 'lucide-react';
import { api, type Capabilities } from './api';
import { useAuth } from './auth-context';
import ModelRouting from './ModelRouting';

type Connection = { connected: boolean; account_login: string | null };
type Usage = { stage: string; model: string; provider: string | null; input_tokens: number | null; output_tokens: number | null; cost_usd: number | null; created_at: string };

export default function Configuration({ caps }: { caps: Capabilities | null }) {
  const auth = useAuth();
  const [connection, setConnection] = useState<Connection>({ connected: false, account_login: null });
  const [token, setToken] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [usage, setUsage] = useState<Usage[]>([]);
  const [notifications, setNotifications] = useState(true);
  const [saved, setSaved] = useState(false);
  useEffect(() => { void Promise.all([api<Connection>('/github/connection'), api<Usage[]>('/usage'), api<{ notify_completed?: boolean }>('/preferences')])
    .then(([c, u, p]) => { setConnection(c); setUsage(u); setNotifications(p.notify_completed ?? true); })
    .catch(err => setError(err.message)); }, []);
  async function connect(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError('');
    try { setConnection(await api('/github/connection', { method: 'POST', body: JSON.stringify({ token }) })); setToken(''); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  async function disconnect() {
    try { setConnection(await api('/github/connection', { method: 'DELETE' })); } catch (err) { setError((err as Error).message); }
  }
  async function save() {
    try { await api('/preferences', { method: 'PUT', body: JSON.stringify({ theme: 'dark', notify_completed: notifications }) }); setSaved(true); window.dispatchEvent(new CustomEvent('omnis-preferences', { detail: { notify_completed: notifications } })); }
    catch (err) { setError((err as Error).message); }
  }
  return <><div className="page-heading"><div><span className="eyebrow">WORKSPACE SETUP</span><h1>Configuration<span className="heading-dot">.</span></h1><p>Provider settings, repository access, capabilities and recorded usage.</p></div></div>{error && <div className="error-banner" role="alert"><AlertCircle size={16} />{error}</div>}<div className="configuration-grid"><ModelRouting />
    <section className="panel config-card"><div className="panel-heading"><h2><Settings2 size={17} />Model routing</h2><span className={`badge ${caps?.model_configured ? 'success' : ''}`}>{caps?.model_configured ? 'Key configured' : 'Setup needed'}</span></div><div className="report"><p>Gemini, Groq and OpenRouter have backend adapters. Every model output is validated. The reviewer uses a fresh context; you can configure a separate reviewer provider or model.</p><span className="eyebrow">LOCAL .ENV · NEVER PASTE KEYS INTO CHAT</span><pre className="config-code">{'OMNIS_PROVIDER=gemini\nOMNIS_GEMINI_API_KEY=\nOMNIS_GROQ_API_KEY=\nOMNIS_OPENROUTER_API_KEY=\nOMNIS_REVIEWER_PROVIDER=groq'}</pre><p>Selected provider: <strong>{caps?.provider || 'Not connected'}</strong><br />Model: {caps?.model_name || 'Not configured'}</p><p>Only use keys and quota approved for this project. OpenRouter routing is restricted to explicit free models. Provider credits and quotas remain controlled by your account.</p><p>Restart after editing .env. Waiting investigations can then be resumed. No simulated model responses are used in the application.</p></div></section>
    <section className="panel config-card"><div className="panel-heading"><h2><GitFork size={17} />GitHub connection</h2><span className="badge">{connection.connected ? connection.account_login : 'Not connected'}</span></div><div className="report"><p>Public source ingestion works without a connection. Connect an account to browse its accessible repositories and branches. Credentials are encrypted in owner-scoped backend storage and never returned by the API.</p>{auth.user.is_demo ? <div className="notice-inline"><LockKeyhole size={16} />Sign in with an account to connect GitHub. Guest demos never store repository credentials.</div> : connection.connected ? <button className="button ghost" onClick={() => void disconnect()}><Unplug size={16} />Disconnect GitHub</button> : <form className="integration-form" onSubmit={connect}><label>GitHub access token<input type="password" required minLength={10} maxLength={1000} value={token} autoComplete="off" onChange={e => setToken(e.target.value)} placeholder="Paste locally into this field" /></label><p className="subtle">Use a token scoped to the repositories you intend to inspect. Creating a draft PR additionally needs appropriate repository write permissions.</p><button className="button primary" disabled={busy}><KeyRound size={16} />{busy ? 'Connecting…' : 'Connect account'}</button></form>}<p>External branch/PR creation always requires the exact Repair Proof and a separate owner approval. Merging and deployment are never automatic.</p></div></section>
    <section className="panel config-card"><div className="panel-heading"><h2><ShieldCheck size={17} />Implementation & readiness</h2></div><div className="capability-list"><Capability title="Source indexing" detail="Bounded ingestion, source hashes, AST symbols and test inventory" ready={Boolean(caps)} /><Capability title="Issue, diagnosis and plan" detail={caps?.model_configured ? 'Provider configured; per-run evidence establishes execution' : 'Implemented; waiting for an available model key'} ready={Boolean(caps?.model_configured)} /><Capability title="Sandboxed repair & tests" detail={caps?.runner.available ? `Ready: ${caps.runner.image}` : caps?.runner.reason || 'Docker readiness has not been checked'} ready={Boolean(caps?.runner.available)} /><Capability title="Security, review and Repair Proof" detail="Implemented stages; missing or failed evidence prevents full verification" ready={Boolean(caps?.repair_pipeline)} /><Capability title="Authentication" detail={caps?.mode === 'firebase' ? 'Firebase ID tokens are verified by the backend' : caps?.mode === 'password' ? 'Local password accounts, private sessions and owner-scoped runs' : 'Single-operator local development token'} ready={Boolean(caps)} /></div></section>
    <section className="panel config-card"><div className="panel-heading"><h2><BookOpen size={17} />Runner setup</h2></div><div className="report"><p>Docker must be installed with a running engine. Build only the trusted runner image; repository code is never used as an image build context.</p><pre className="config-code">{'docker build -t omnis-runner:py313-v1 runner\n# Then set in .env:\nOMNIS_RUNNER_ENABLED=true'}</pre><p>The runner uses a read-only snapshot, no network, a non-root user, memory/CPU/PID limits and enforced timeouts. There is no host execution fallback.</p><p>Start both development services:</p><pre className="config-code">{'.venv\\Scripts\\python.exe scripts\\dev.py'}</pre></div></section>
    <section className="panel config-card"><div className="panel-heading"><h2><Settings2 size={17} />Preferences</h2></div><div className="report"><label className="consent-check"><input type="checkbox" checked={notifications} onChange={e => { setNotifications(e.target.checked); setSaved(false); }} />Show in-app notifications when run outcomes change.</label><button className="button ghost" onClick={() => void save()}><Check size={16} />{saved ? 'Saved' : 'Save preferences'}</button><p className="subtle">Preferences are saved to your account. No email or push messages are sent.</p></div></section>
    <section className="panel config-card"><div className="panel-heading"><h2><KeyRound size={17} />Recorded model usage</h2></div><div className="report">{usage.length ? <><div className="usage-list">{usage.map((u, i) => <div key={i}><strong>{u.stage}</strong><span>{u.provider || 'Provider not recorded'} / {u.model}</span><span>Input {u.input_tokens ?? 'unknown'} · output {u.output_tokens ?? 'unknown'}</span><span>Cost: {u.cost_usd === null ? 'not reported by provider' : `$${u.cost_usd}`}</span></div>)}</div><p>Token counts are captured when supplied by the provider. Unknown monetary cost is not displayed as zero.</p></> : <p>No model usage has been recorded. Adding a key is not evidence that a model call succeeded.</p>}</div></section>
  </div></>;
}

function Capability({ title, detail, ready }: { title: string; detail: string; ready: boolean }) {
  return <div className="capability"><span className={`capability-icon ${ready ? 'ready' : ''}`}>{ready ? <Check size={15} /> : <LockKeyhole size={14} />}</span><div><strong>{title}</strong><p>{detail}</p></div></div>;
}
