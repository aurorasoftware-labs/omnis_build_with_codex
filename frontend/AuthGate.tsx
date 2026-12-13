import { useEffect, useLayoutEffect, useState, type FormEvent, type ReactNode } from 'react';
import { Hexagon, ShieldCheck, LockKeyhole, Search, LoaderCircle } from 'lucide-react';
import { api, ApiError, clearApiCache } from './api';
import { AuthContext, type User } from './auth-context';
import { ThemeToggle } from './Theme';
import DemoTurnstile from './DemoTurnstile';

type DemoStatus = { demo_limit_reached?: boolean; demo_reset_url?: string | null };
const DEMO_PROVIDERS = { groq: 'Groq', openrouter: 'OpenRouter', cloudflare: 'Cloudflare', gemini: 'Gemini' };
type DemoProvider = keyof typeof DEMO_PROVIDERS;

function resetLink(status: DemoStatus) {
  const url = status.demo_reset_url || '';
  return /^https:\/\/wa\.me\/[1-9][0-9]{7,14}\?text=[^#]+$/.test(url) ? url : '';
}

export default function AuthGate({ children }: { children: ReactNode }) {
  const [initializing, setInitializing] = useState(true);
  const [startupError, setStartupError] = useState(false);
  const [mode, setMode] = useState('');
  const [demoEnabled, setDemoEnabled] = useState(false);
  const [liveDemoEnabled, setLiveDemoEnabled] = useState(false);
  const [demoProviders, setDemoProviders] = useState<DemoProvider[]>([]);
  const [limitReached, setLimitReached] = useState(false);
  const [demoResetLink, setDemoResetLink] = useState('');
  const [turnstileSiteKey, setTurnstileSiteKey] = useState('');
  const [turnstileToken, setTurnstileToken] = useState('');
  const [turnstileAttempt, setTurnstileAttempt] = useState(0);
  const [user, setUser] = useState<User | null>(null);
  const [register, setRegister] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [organization, setOrganization] = useState('');
  const [role, setRole] = useState('');
  const [accountCreated, setAccountCreated] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const request = new AbortController();
    const { signal } = request;
    void (async () => {
      try {
        const config = await api<DemoStatus & {
          mode: string; demo_enabled: boolean; demo_live_models?: boolean;
          demo_live_fallback_order?: DemoProvider[];
          demo_turnstile_site_key?: string | null;
        }>('/auth/config', { signal });
        if (signal.aborted) return;
        setMode(config.mode); setDemoEnabled(config.demo_enabled); setLiveDemoEnabled(Boolean(config.demo_live_models));
        setLimitReached(Boolean(config.demo_limit_reached)); setDemoResetLink(resetLink(config));
        setDemoProviders(config.demo_live_fallback_order ?? []);
        setTurnstileSiteKey(config.demo_turnstile_site_key ?? '');
        if (config.mode === 'firebase') await (await import('./firebaseClient')).ready();
        if (signal.aborted) return;
        try {
          const me = await api<User>('/auth/me', { signal });
          if (!signal.aborted) setUser(me);
        } catch { /* Sign-in screen is expected when the session cannot be restored. */ }
      } catch {
        if (!signal.aborted) setStartupError(true);
      } finally {
        if (!signal.aborted) setInitializing(false);
      }
    })();
    return () => request.abort();
  }, []);
  useLayoutEffect(() => {
    if (!initializing) document.getElementById('omnis-startup')?.setAttribute('hidden', '');
  }, [initializing]);
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError('');
    try {
      if (mode === 'firebase') {
        const firebase = await import('./firebaseClient');
        if (register && !accountCreated) { await firebase.register(email, password, name.trim()); setAccountCreated(true); }
        else await firebase.login(email, password);
        if (register) await api('/profile', { method: 'PUT', body: JSON.stringify({ full_name: name, organization_name: organization, role }) });
        setUser(await api<User>('/auth/me'));
      } else {
        const signedIn = await api<User>(register && !accountCreated ? '/auth/register' : '/auth/login', { method: 'POST', body: JSON.stringify({ email, password, display_name: name || 'OMNIS developer' }) });
        if (register) { setAccountCreated(true); await api('/profile', { method: 'PUT', body: JSON.stringify({ full_name: name, organization_name: organization, role }) }); }
        setUser(signedIn);
      }
      await api('/auth/logout-demo', { method: 'POST' });
      setPassword('');
    }
    catch (err) { setError((accountCreated ? 'Your account exists. Retry to finish your profile. ' : '') + (err as Error).message); } finally { setBusy(false); }
  }
  async function logout() {
    await api('/auth/logout', { method: 'POST' });
    if (mode === 'firebase') await (await import('./firebaseClient')).logout();
    clearApiCache(); setUser(null);
  }
  async function enterDemo(live = false) {
    if (live && turnstileSiteKey && !turnstileToken) return;
    setBusy(true); setError('');
    try {
      if (mode === 'firebase') await (await import('./firebaseClient')).logout();
      clearApiCache();
      const body = live && turnstileSiteKey ? JSON.stringify({ turnstile_token: turnstileToken }) : undefined;
      setUser(await api<User>(live ? '/auth/demo?live=true' : '/auth/demo', { method: 'POST', body }));
      setPassword('');
    } catch (err) {
      const status = err instanceof ApiError ? err.payload as DemoStatus | null | undefined : null;
      if (live && status?.demo_limit_reached) {
        setLimitReached(true); setDemoResetLink(resetLink(status)); setLiveDemoEnabled(false);
      } else setError((err as Error).message);
    } finally {
      if (live && turnstileSiteKey) {
        setTurnstileToken('');
        setTurnstileAttempt(attempt => attempt + 1);
      }
      setBusy(false);
    }
  }
  async function google() { setBusy(true); setError(''); try { await (await import('./firebaseClient')).google(); await api('/auth/logout-demo', { method: 'POST' }); setUser(await api<User>('/auth/me')); } catch (err) { setError((err as Error).message); } finally { setBusy(false); } }
  async function reset() { if (!email) { setError('Enter your email first.'); return; } try { await (await import('./firebaseClient')).reset(email); setError('If this address can receive a reset email, Firebase will send one.'); } catch { setError('Unable to request a password reset. Check Firebase configuration.'); } }
  if (initializing) return null;
  if (startupError) return <div className="auth-loading">
    <span role="alert">Could not connect to OMNIS.</span>
    <button type="button" className="button primary" onClick={() => window.location.reload()}>Try again</button>
    <a href="/recorded-demo.html">View completed repair</a>
  </div>;
  if (user) return <AuthContext.Provider value={{ user, mode: user.is_demo ? 'demo' : mode, logout }}>{children}</AuthContext.Provider>;
  return <div className="auth-page"><div className="auth-theme"><ThemeToggle /></div><section className="auth-story"><div className="auth-brand"><Hexagon size={34} /><strong>OMNIS</strong><span>AURORA SOFTWARE LABS</span></div><span className="eyebrow">AUTONOMOUS ENGINEERING / ACCOUNTABLE BY DESIGN</span><h1>Software repairs.<br /><em>Backed by evidence.</em></h1><p>Bring a repository and a reproducible issue. OMNIS investigates, plans, repairs in isolation, and records what the evidence actually establishes.</p><div className="auth-principles"><div><Search /><strong>Source-backed diagnosis</strong><p>Inspect the code references behind each hypothesis.</p></div><div><LockKeyhole /><strong>Controlled execution</strong><p>Approve a specific plan before isolated changes begin.</p></div><div><ShieldCheck /><strong>Inspectable Repair Proof</strong><p>See actual test results, review findings, and remaining risks.</p></div></div><small>Configured services and execution evidence determine what is available.</small></section><section className="auth-form-wrap"><form className="auth-form panel" onSubmit={submit}><span className="eyebrow">YOUR ENGINEERING WORKSPACE</span><h2>{register ? 'Create your account' : 'Welcome to OMNIS'}</h2><p>{mode === 'password' ? 'Sign in to your private local workspace.' : mode === 'firebase' ? 'Sign in with Firebase to access your private engineering workspace.' : 'The local service is not available. Check the startup instructions.'}</p><div className="demo-entry public-demo-entry">
      <h3>Try OMNIS without an account</h3>
      <a className="button primary" href="/recorded-demo.html"><ShieldCheck size={17} />View completed repair</a>
      {demoEnabled && <button className="button ghost" type="button" disabled={busy} onClick={() => void enterDemo()}><Search size={17} />Explore demo workspace</button>}
      {demoEnabled && liveDemoEnabled && <>
        {demoProviders.length > 0 && <p>Automatic provider order · {demoProviders.map(provider => DEMO_PROVIDERS[provider]).join(' → ')}</p>}
        {turnstileSiteKey && <DemoTurnstile key={turnstileAttempt} siteKey={turnstileSiteKey} onToken={setTurnstileToken} />}
        <button className="button ghost" type="button" disabled={busy || Boolean(turnstileSiteKey && !turnstileToken)} onClick={() => void enterDemo(true)}><LockKeyhole size={17} />Run live demo</button>
      </>}
      {limitReached && <div role="status">
        <p>The live demo has used all its available runs.</p>
        {demoResetLink && <a className="button ghost" href={demoResetLink} target="_blank" rel="noopener noreferrer">Request more runs on WhatsApp</a>}
      </div>}
      <p>{liveDemoEnabled ? 'Investigate six linked invoice defects. Live runs share a run limit and pause for plan approval.' : 'The completed repair shows evidence from a recorded Python run.'}</p>
    </div>{['password', 'firebase'].includes(mode) && <>{register && <><label>Full name<input required minLength={2} maxLength={80} autoComplete="name" value={name} onChange={e => setName(e.target.value)} /></label><label>Organisation name<input required minLength={2} maxLength={120} autoComplete="organization" value={organization} onChange={e => setOrganization(e.target.value)} /></label><label>Role / title (optional)<input maxLength={80} autoComplete="organization-title" value={role} onChange={e => setRole(e.target.value)} /></label></>}<label>Email<input type="email" required autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} /></label><label>Password<input type="password" required minLength={register ? 12 : 1} maxLength={128} autoComplete={register ? 'new-password' : 'current-password'} value={password} onChange={e => setPassword(e.target.value)} /></label>{register && <small>Use at least 12 characters. Your profile is private to your account.</small>}<button className="button primary" disabled={busy}>{busy ? <LoaderCircle className="spin" size={16} /> : <LockKeyhole size={16} />}{register ? 'Create account' : 'Sign in'}</button><button className="auth-switch" type="button" onClick={() => { setRegister(!register); setError(''); }}>{register ? 'Already have an account? Sign in' : 'New here? Create an account'}</button>{mode === 'firebase' && <><button className="button ghost" type="button" disabled={busy} onClick={() => void google()}>Sign in with Google</button><button className="auth-switch" type="button" onClick={() => void reset()}>Reset password</button></>}</>}{error && <p className="form-error" role="alert">{error}</p>}<span className="auth-footnote">Credentials are handled by the configured authentication service.</span></form></section></div>;
}
