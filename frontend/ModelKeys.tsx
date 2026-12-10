import { useEffect, useState, type FormEvent } from 'react';
import { KeyRound, Check, Trash2 } from 'lucide-react';
import { api } from './api';
import { useAuth } from './auth-context';

type KeyStatus = { providers: { provider: string; configured: boolean }[]; policy: string };
export default function ModelKeys() {
  const auth = useAuth();
  const [status, setStatus] = useState<KeyStatus | null>(null);
  const [provider, setProvider] = useState('groq');
  const [key, setKey] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  useEffect(() => { let active = true; void api<KeyStatus>('/model-keys').then(s => { if (active) setStatus(s); }).catch(e => { if (active) setError(e.message); }); return () => { active = false; }; }, []);
  async function change(remove = false) {
    setBusy(true); setError(''); setNotice('');
    try {
      setStatus(await api<KeyStatus>('/model-keys/' + provider, { method: remove ? 'DELETE' : 'PUT', ...(remove ? {} : { body: JSON.stringify({ key }) }) }));
      setKey(''); setNotice(remove ? 'Key removed from your account.' : 'Key saved privately. Select this provider in Configuration before starting an investigation.');
      window.dispatchEvent(new Event('omnis-capabilities'));
      window.dispatchEvent(new Event('omnis-model-keys'));
    } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  function submit(e: FormEvent) { e.preventDefault(); void change(); }
  return <section className="panel config-card"><div className="panel-heading"><h2><KeyRound size={18} />My AI keys</h2><span className="badge">Private to your account</span></div><div className="report"><p>Connect your own Gemini, Groq or OpenRouter key. Your investigations use only your keys. Provider charges and quotas belong to your provider account.</p><div className="key-status-list">{status?.providers.map(p => <span className="badge" key={p.provider}>{p.provider} · {p.configured ? 'Saved' : 'Not added'}</span>)}</div><form className="profile-form" onSubmit={submit}><label>AI provider<select value={provider} disabled={busy || auth.user.is_demo} onChange={e => { setProvider(e.target.value); setKey(''); setNotice(''); }}><option value="groq">Groq</option><option value="gemini">Gemini</option><option value="openrouter">OpenRouter</option></select></label><label>Your API key<input type="password" autoComplete="off" spellCheck={false} required minLength={10} maxLength={1000} value={key} disabled={busy || auth.user.is_demo} onChange={e => setKey(e.target.value)} placeholder="Paste your provider key" /></label><button className="button primary" disabled={busy || auth.user.is_demo}><Check size={16} />{busy ? 'Saving…' : 'Save key'}</button><button className="button ghost" type="button" disabled={busy || auth.user.is_demo || !status?.providers.find(p => p.provider === provider)?.configured} onClick={() => void change(true)}><Trash2 size={16} />Remove saved key</button></form><p className="subtle">Keys are encrypted on the backend and never shown again. Saving does not make a paid provider call. Removing a key stops future requests; a request already sent may finish.</p>{auth.user.is_demo && <p>Sign in to add your keys.</p>}{notice && <p role="status" className="success-message">{notice}</p>}{error && <p role="alert" className="form-error">{error}</p>}</div></section>;
}
