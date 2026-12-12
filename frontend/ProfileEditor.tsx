import { useEffect, useState, type FormEvent } from 'react';
import { Building2, Check, UserRound } from 'lucide-react';
import { api } from './api';
import { useAuth } from './auth-context';
import DemoQuotaPanel from './DemoQuotaPanel';

export type Profile = { full_name: string; organization_name: string; role: string; email: string; can_manage_demo_quota?: boolean };
export default function ProfileEditor() {
  const auth = useAuth();
  const [profile, setProfile] = useState<Profile>({ full_name: auth.user.display_name, organization_name: '', role: '', email: auth.user.email || '' });
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => { let active = true; void api<Profile>('/profile').then(p => { if (active) setProfile(p); }).catch(e => { if (active) setError(e.message); }); return () => { active = false; }; }, []);
  function update(key: 'full_name' | 'organization_name' | 'role', value: string) { setSaved(false); setProfile(p => ({ ...p, [key]: value })); }
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError(''); setSaved(false);
    try { const result = await api<Profile>('/profile', { method: 'PUT', body: JSON.stringify(profile) }); setProfile(result); setSaved(true); window.dispatchEvent(new CustomEvent('omnis-profile', { detail: result })); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  return <><section className="panel config-card profile-card"><div className="panel-heading"><h2><UserRound size={18} />Your profile</h2><span className="badge">Private</span></div><form className="report profile-form" onSubmit={submit}>
    <p>Your name and organisation belong to your account. They are stored privately in the configured database.</p>
    <label>Full name<input required minLength={2} maxLength={80} autoComplete="name" value={profile.full_name} onChange={e => update('full_name', e.target.value)} disabled={auth.user.is_demo} /></label>
    <label><Building2 size={14} />Organisation name<input required minLength={2} maxLength={120} autoComplete="organization" value={profile.organization_name} onChange={e => update('organization_name', e.target.value)} disabled={auth.user.is_demo} /></label>
    <label>Role / title <span className="subtle">optional</span><input maxLength={80} autoComplete="organization-title" value={profile.role} onChange={e => update('role', e.target.value)} disabled={auth.user.is_demo} /></label>
    <label>Email<input type="email" readOnly value={profile.email} aria-label="Account email" /></label>
    {!auth.user.is_demo && <details><summary>Account identifier</summary><code>{auth.user.uid}</code></details>}
    <button className="button primary" disabled={busy || auth.user.is_demo}><Check size={16} />{busy ? 'Saving…' : saved ? 'Profile saved' : 'Save profile'}</button>
    {saved && <p role="status" className="success-message">Your profile has been saved.</p>}{auth.user.is_demo && <p>Sign in to save an organisation profile.</p>}{error && <p className="form-error" role="alert">{error}</p>}
  </form></section>{profile.can_manage_demo_quota && <DemoQuotaPanel />}</>;
}
