import { useEffect, useState, type FormEvent } from 'react';
import { Check, Settings2 } from 'lucide-react';
import { api } from './api';
import { useAuth } from './auth-context';

type Choice = { provider: string; model: string; reviewer_provider: string; reviewer_model: string };
type Catalog = { default_provider: string; reviewer_provider: string; options: { provider: string; models: string[]; key_configured: boolean }[]; notice: string };
const EMPTY: Choice = { provider: '', model: '', reviewer_provider: '', reviewer_model: '' };

export default function ModelRouting() {
  const auth = useAuth();
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [choice, setChoice] = useState<Choice>(EMPTY);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    function reload() { void Promise.all([api<Catalog>('/model-options'), api<{ model_routing?: Choice }>('/preferences')])
      .then(([options, preferences]) => { if (active) { setCatalog(options); setChoice(preferences.model_routing || EMPTY); } })
      .catch(err => { if (active) setError((err as Error).message); }); }
    reload(); window.addEventListener('omnis-model-keys', reload);
    return () => { active = false; window.removeEventListener('omnis-model-keys', reload); };
  }, []);
  function update(field: keyof Choice, value: string) {
    setSaved(false);
    setChoice(previous => ({ ...previous, [field]: value, ...(field === 'provider' ? { model: '', reviewer_model: '' } : field === 'reviewer_provider' ? { reviewer_model: '' } : {}) }));
  }
  async function save(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('');
    try { await api('/preferences', { method: 'PUT', body: JSON.stringify({ model_routing: choice }) }); setSaved(true); window.dispatchEvent(new Event('omnis-capabilities')); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  const primary = choice.provider || catalog?.default_provider;
  const reviewer = choice.reviewer_provider || catalog?.reviewer_provider || primary;
  return <section className="panel config-card"><div className="panel-heading"><h2><Settings2 size={17} />Choose investigation models</h2></div><div className="report"><p>Select from the server's configured model catalog. API keys stay on the backend. A separate reviewer model is optional; every review receives a fresh context.</p><form className="routing-form" onSubmit={save}>
    <label>Investigation provider<select disabled={!catalog || auth.user.is_demo} value={choice.provider} onChange={e => update('provider', e.target.value)}><option value="">Server default ({catalog?.default_provider || 'loading'})</option>{catalog?.options.map(option => <option key={option.provider} value={option.provider}>{option.provider}{option.key_configured ? ' — key configured' : ' — key needed'}</option>)}</select></label>
    <label>Investigation model<select disabled={!catalog || auth.user.is_demo} value={choice.model} onChange={e => update('model', e.target.value)}><option value="">Provider default</option>{catalog?.options.find(option => option.provider === primary)?.models.map(model => <option key={model}>{model}</option>)}</select></label>
    <label>Independent reviewer provider<select disabled={!catalog || auth.user.is_demo} value={choice.reviewer_provider} onChange={e => update('reviewer_provider', e.target.value)}><option value="">Server review routing ({reviewer || 'loading'})</option>{catalog?.options.map(option => <option key={option.provider} value={option.provider}>{option.provider}{option.key_configured ? ' — key configured' : ' — key needed'}</option>)}</select></label>
    <label>Independent reviewer model<select disabled={!catalog || auth.user.is_demo} value={choice.reviewer_model} onChange={e => update('reviewer_model', e.target.value)}><option value="">Reviewer default</option>{catalog?.options.find(option => option.provider === reviewer)?.models.map(model => <option key={model}>{model}</option>)}</select></label>
    <button className="button ghost" disabled={busy || !catalog || auth.user.is_demo}><Check size={16} />{busy ? 'Saving…' : saved ? 'Selection saved' : 'Save model selection'}</button>
  </form>{auth.user.is_demo && <p>Sign in to save model choices for your investigations.</p>}<p className="subtle">{catalog?.notice}</p>{error && <p className="form-error" role="alert">{error}</p>}</div></section>;
}
