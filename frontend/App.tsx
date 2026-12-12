import { lazy, Suspense, useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { Activity, AlertCircle, ArrowUpRight, BookOpen, Boxes, Check, ChevronDown, ChevronRight, CircleHelp, Code2, Download,
  FileCode2, FileJson, FileText, FolderGit2, GitBranch, GitFork as Github, Hexagon, Layers3, LayoutDashboard, LoaderCircle,
  LockKeyhole, LogOut, Plus, RefreshCw, Search, Settings2, ShieldCheck, Terminal, UserRound, KeyRound, X } from 'lucide-react';
import { api, friendly, time, type Capabilities, type Run, type RunSummary } from './api';
import Workflow from './Workflow';
import AuthGate from './AuthGate';
import { useAuth } from './auth-context';
import RunResults from './RunResults';
import Configuration from './Configuration';
import RepositoryFields from './RepositoryFields';
import RepositoryMap from './RepositoryMap';
import { ThemeProvider, ThemeToggle, useTheme } from './Theme';
import { PlanApproval } from './PublicationControls';
import HelpPage from './HelpPage';
import ProfileEditor, { type Profile } from './ProfileEditor';
import ModelKeys from './ModelKeys';
import InspectionReport from './InspectionReport';
import SourceSearch from './SourceSearch';
import RunHistory, { emptyHistoryFilters } from './RunHistory';
import RunRecovery from './RunRecovery';
import { approvalTab, liveStageTab } from './demoFlow';

const SourceViewer = lazy(() => import('./SourceViewer'));
type View = 'workspace' | 'activity' | 'settings' | 'help' | 'profile' | 'keys';
type Tab = 'inspection' | 'repository' | 'map' | 'diagnosis' | 'plan' | 'patch' | 'verification' | 'evidence' | 'release';
const TAB_LABELS: Record<Tab, string> = { inspection: 'Automatic findings', repository: 'Source explorer', map: 'Architecture', diagnosis: 'Diagnosis', plan: 'Repair plan', patch: 'Code diff', verification: 'Verification', evidence: 'Repair Proof', release: 'Release' };
const ENDED = new Set(['COMPLETED', 'FAILED', 'CANCELLED']);
const SAMPLE = {
  source: 'fixture', repository: 'aurora-labs/checkout-fixture', branch: 'main',
  title: 'Percentage coupon applies the wrong discount',
  description: 'A basket containing items priced 120.00 and 80.00 totals 190.00 after a 10% coupon. The expected total is 180.00. An empty basket also becomes negative when a coupon is applied.',
  expected: 'Apply the discount as a percentage of the subtotal. A 200.00 basket with 10% off totals 180.00; an empty basket stays 0.00.',
};

function Logo({ small = false }: { small?: boolean }) {
  return <div className={`brand ${small ? 'small' : ''}`}><span className="brand-mark"><Hexagon size={29} strokeWidth={1.8} /><span /></span>{!small && <><strong>OMNIS</strong><span className="version">ALPHA</span></>}</div>;
}

export default function App() {
  return <ThemeProvider><AuthGate><Workbench /></AuthGate></ThemeProvider>;
}

function Workbench() {
  const auth = useAuth();
  const liveGuest = auth.user.is_demo && auth.user.uid.startsWith('demo-live-');
  const { setMode } = useTheme();
  const [profile, setProfile] = useState<Profile | null>(null);
  const refreshing = useRef(false);
  const capsUpdated = useRef(0);
  const [view, setView] = useState<View>('workspace');
  const [tab, setTab] = useState<Tab>('repository');
  const [followDemo, setFollowDemo] = useState(true);
  const approvalArea = useRef<HTMLDivElement>(null);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [run, setRun] = useState<Run | null>(null);
  const [caps, setCaps] = useState<Capabilities | null>(null);
  const [error, setError] = useState('');
  const [connectionError, setConnectionError] = useState('');
  const [detailError, setDetailError] = useState('');
  const [connected, setConnected] = useState(false);
  const [modal, setModal] = useState(false);
  const [busy, setBusy] = useState(false);
  const [filePath, setFilePath] = useState('');
  const [line, setLine] = useState<number | undefined>();
  const [historyFilters, setHistoryFilters] = useState(emptyHistoryFilters);
  const [duplicateFrom, setDuplicateFrom] = useState<Run>();
  const [diffFocus, setDiffFocus] = useState<{ path: string; sourceLine?: number }>();
  const [notice, setNotice] = useState('');
  const notifyRef = useRef(true);
  const stateRef = useRef(new Map<string, string>());
  const lastRefreshRef = useRef(0);
  const selectedRef = useRef(selectedId);
  const detailRequest = useRef<AbortController | null>(null);
  const openedDemoRun = useRef(false);

  const refreshDetail = useCallback(async (id: string) => {
    if (detailRequest.current || selectedRef.current !== id) return;
    const request = new AbortController();
    detailRequest.current = request;
    try {
      const detail = await api<Run>(`/runs/${id}`, { signal: request.signal });
      if (!request.signal.aborted && selectedRef.current === id) { setRun(detail); setDetailError(''); }
    } catch (err) {
      if (!request.signal.aborted && selectedRef.current === id) setDetailError((err as Error).message);
    } finally {
      if (detailRequest.current === request) detailRequest.current = null;
    }
  }, []);

  const refresh = useCallback(async () => {
    if (refreshing.current) return;
    refreshing.current = true;
    try {
      const list = await api<RunSummary[]>('/runs');
      setRuns(list); setConnected(true); setConnectionError('');
      if (Date.now() - capsUpdated.current > 30000) {
        capsUpdated.current = Date.now();
        void api<Capabilities>('/capabilities').then(setCaps).catch(err => setConnectionError(err.message));
      }
      for (const summary of list) {
        const previous = stateRef.current.get(summary.id);
        if (previous && previous !== summary.state && notifyRef.current && ['FAILED', 'COMPLETED', 'AWAITING_APPROVAL', 'AWAITING_RELEASE_APPROVAL'].includes(summary.state)) {
          setNotice(`${summary.title} · ${friendly(summary.state)}`);
          break;
        }
      }
      stateRef.current = new Map(list.map(summary => [summary.id, summary.state]));
      lastRefreshRef.current = Date.now();
      const id = selectedRef.current;
      if (id) void refreshDetail(id);
    } catch (err) { setConnected(false); setConnectionError((err as Error).message); } finally { refreshing.current = false; }
  }, [refreshDetail]);

  useEffect(() => { void refresh(); const id = window.setInterval(() => {
    const active = [...stateRef.current.values()].some(state => !['FAILED', 'COMPLETED', 'CANCELLED', 'AWAITING_CONFIGURATION', 'AWAITING_APPROVAL', 'AWAITING_SANDBOX', 'AWAITING_RELEASE_APPROVAL'].includes(state));
    if (!document.hidden && (active || Date.now() - lastRefreshRef.current >= 12000)) void refresh();
  }, 1800); return () => clearInterval(id); }, [refresh]);
  useEffect(() => {
    void api<{ notify_completed?: boolean; theme?: 'light' | 'dark' | 'system' }>('/preferences').then(p => { notifyRef.current = p.notify_completed ?? true; if (p.theme) setMode(p.theme); }).catch(() => {});
    void api<Profile>('/profile').then(setProfile).catch(() => {});
    const profileChanged = (event: Event) => setProfile((event as CustomEvent<Profile>).detail);
    const capabilitiesChanged = () => { capsUpdated.current = 0; void refresh(); };
    window.addEventListener('omnis-profile', profileChanged);
    window.addEventListener('omnis-capabilities', capabilitiesChanged);
    const update = (event: Event) => { notifyRef.current = Boolean((event as CustomEvent).detail.notify_completed); };
    window.addEventListener('omnis-preferences', update);
    return () => {
      window.removeEventListener('omnis-preferences', update);
      window.removeEventListener('omnis-profile', profileChanged);
      window.removeEventListener('omnis-capabilities', capabilitiesChanged);
    };
  }, [refresh, setMode]);
  useEffect(() => {
    if (selectedId) void refreshDetail(selectedId);
    return () => {
      detailRequest.current?.abort();
      detailRequest.current = null;
    };
  }, [selectedId, refreshDetail]);
  useEffect(() => {
    if (auth.user.is_demo && !openedDemoRun.current && !selectedRef.current && runs.length) {
      openedDemoRun.current = true;
      selectedRef.current = runs[0].id;
      setSelectedId(runs[0].id);
    }
  }, [auth.user.is_demo, runs]);

  async function signOut() { try { await auth.logout(); } catch (err) { setError((err as Error).message); } }
  function changeSelection(id: string | null) {
    if (id === selectedRef.current) return;
    selectedRef.current = id;
    setSelectedId(id);
    setRun(null);
    setDetailError('');
    setFilePath('');
    setLine(undefined);
    setDiffFocus(undefined);
  }
  function select(id: string) {
    if (id !== selectedRef.current) setTab('repository');
    changeSelection(id);
    setView(current => current === 'activity' ? 'activity' : 'workspace');
    setError('');
  }
  function inspect(path: string, line?: number) {
    setFilePath(path);
    setLine(line);
    browseTab('repository');
  }
  function openDiff(path: string, sourceLine?: number) {
    setDiffFocus({ path, sourceLine });
    browseTab('patch');
  }
  function browseTab(next: Tab) {
    if (liveGuest) setFollowDemo(false);
    setTab(next);
  }
  function openNew(source?: Run) {
    setDuplicateFrom(source);
    setModal(true);
  }
  async function action(name: string, payload?: unknown) {
    if (!run || busy) return;
    setBusy(true); setError('');
    try {
      const updated = await api<Run>(`/runs/${run.id}/${name}`, { method: 'POST', body: payload ? JSON.stringify(payload) : undefined });
      if (selectedRef.current === updated.id) {
        detailRequest.current?.abort();
        detailRequest.current = null;
        setRun(updated);
        setDetailError('');
      }
      await refresh();
    } catch (err) {
      if (selectedRef.current === run.id) setError((err as Error).message);
    } finally { setBusy(false); }
  }
  useEffect(() => { window.scrollTo(0, 0); }, [view]);
  useEffect(() => {
    if (liveGuest && followDemo && run?.state) setTab(liveStageTab(run.state));
  }, [liveGuest, followDemo, run?.id, run?.state]);
  useEffect(() => {
    const target = approvalTab(run?.state);
    if (target && view === 'workspace') setTab(target);
  }, [run?.id, run?.state, view]);
  useEffect(() => {
    if (view === 'workspace' && tab === approvalTab(run?.state)) {
      approvalArea.current?.scrollIntoView({ block: 'start' });
    }
  }, [tab, run?.id, run?.state, view]);
  const displayName = profile?.full_name || auth.user.display_name;
  const initials = displayName.split(/\s+/).filter(Boolean).slice(0, 2).map(part => part[0]).join('').toUpperCase();
  const index = run?.artifacts.repository?.data;
  const file = index?.files.find(f => f.path === filePath) || index?.files[0];
  const attention = runs.filter(r => ['AWAITING_CONFIGURATION', 'AWAITING_APPROVAL', 'AWAITING_SANDBOX', 'AWAITING_RELEASE_APPROVAL'].includes(r.state)).length;
  const workspaceName = profile?.organization_name || (auth.user.is_demo ? 'Guest workspace' : 'OMNIS workspace');
  const pageName = view === 'profile' ? 'My profile' : view === 'keys' ? 'My AI keys' : view === 'settings' ? 'Workspace settings' : view === 'activity' ? 'Activity log' : view === 'help' ? 'Help & guide' : selectedId ? run?.title || 'Investigation' : 'Overview';

  return <div className="app-shell">
    <aside className="sidebar">
      <Logo />
      <button className="workspace-picker" title="Edit your organisation profile" onClick={() => setView('profile')}><span className="workspace-avatar"><Github size={17} /></span><span>{profile?.organization_name || 'Your organisation'}<small>Edit organisation profile</small></span><Settings2 size={15} /></button>
      <span className="nav-label">WORKSPACE</span>
      <nav aria-label="Main navigation">
        <button className={view === 'workspace' ? 'nav-item active' : 'nav-item'} onClick={() => { changeSelection(null); setView('workspace'); setError(''); }}><LayoutDashboard size={17} />Workbench<span className="nav-count">{runs.length}</span></button>
        <button className={view === 'activity' ? 'nav-item active' : 'nav-item'} onClick={() => setView('activity')}><Activity size={17} />Activity log</button>
        <button className={view === 'settings' ? 'nav-item active' : 'nav-item'} onClick={() => setView('settings')}><Settings2 size={17} />Configuration</button>
        <button className={view === 'profile' ? 'nav-item active' : 'nav-item'} onClick={() => setView('profile')}><UserRound size={17} />My profile</button>
        <button className={view === 'keys' ? 'nav-item active' : 'nav-item'} onClick={() => setView('keys')}><KeyRound size={17} />My AI keys</button>
      </nav>
      <div className="recent-label"><span className="nav-label">RECENT INVESTIGATIONS</span><button className="icon-button" title="New investigation" disabled={liveGuest} onClick={() => openNew()}><Plus size={15} /></button></div>
      <div className="recent-runs">{runs.slice(0, 6).map(r => <button key={r.id} className={`recent-run ${selectedId === r.id ? 'selected' : ''}`} onClick={() => select(r.id)}><span className={`tiny-dot ${r.state === 'FAILED' ? 'red' : ENDED.has(r.state) ? 'gray' : 'amber'}`} /><span>{r.title}</span></button>)}
        {!runs.length && <p className="sidebar-empty">Your investigations will appear here.</p>}</div>
      <div className="sidebar-footer"><div className="sidebar-assurance"><ShieldCheck size={15} /><span>Source · Tests · Proof</span></div>
        <button className="nav-item help-link" onClick={() => setView('help')}><BookOpen size={17} />Help & guide</button>
        <div className="account"><button className="account-profile" title="Open your account profile" onClick={() => setView('profile')}><span className="account-avatar">{initials}</span><span className="account-copy"><strong>{displayName}</strong><small title={auth.user.email || 'Guest session'}>{auth.user.email || 'Private guest session'}</small></span></button>{auth.mode !== 'local' && <button className="icon-button sign-out" title="Sign out" onClick={() => void signOut()}><LogOut size={16} /></button>}</div>
      </div>
    </aside>

    <div className="main-shell">
      <header className="topbar"><div className="workspace-context" role="group" aria-label="Current workspace and page"><span className="workspace-context-icon" aria-hidden="true"><LayoutDashboard size={18} /></span><div><strong title={workspaceName}>{workspaceName}</strong><small title={pageName}>{pageName}</small></div></div>
        <div className="topbar-right"><span className={`connection ${connected ? 'online' : ''}`}><span className="tiny-dot" />{connected ? 'API connected' : 'Connecting to API'}</span><span className="top-divider" /><ThemeToggle persist={!auth.user.is_demo} /><span className="local-tag">{caps?.mode === 'firebase' ? 'CLOUD WORKSPACE' : 'LOCAL WORKSPACE'}</span><span className="mini-avatar">{initials}</span></div>
      </header>

      <main>
        {auth.user.is_demo && <div className="demo-banner" role="status"><div><span className="eyebrow">DEMO WORKSPACE</span><strong>Your own sample investigation</strong><p>Explore real source, architecture and exports. This guest session is isolated from account data and lasts up to two hours. {liveGuest ? 'This session repairs one pinned demo snapshot. Review and approve the plan when prompted.' : 'Explore up to three sample investigations. Use Run live demo on the landing page if live runs are available.'}</p></div><button className="button ghost" onClick={() => void signOut()}>Exit demo & sign in</button></div>}
        {notice && <div className="run-outcome-notice" role="status"><span>{notice}</span><button className="icon-button" aria-label="Dismiss notification" onClick={() => setNotice('')}><X size={15} /></button></div>}
        {(error || connectionError || (run && detailError)) && <div className="error-banner" role="alert"><AlertCircle size={17} /><span>{error || connectionError || detailError}</span><button className="icon-button" aria-label="Dismiss error" onClick={() => { setError(''); setConnectionError(''); if (run) setDetailError(''); }}><X size={16} /></button></div>}
        {view === 'profile' ? <><div className="page-heading"><div><span className="eyebrow">YOUR ACCOUNT</span><h1>My profile.</h1><p>Update your name, organisation and role.</p></div></div><div className="profile-page"><ProfileEditor /></div></> : view === 'keys' ? <><div className="page-heading"><div><span className="eyebrow">YOUR PROVIDERS</span><h1>My AI keys.</h1><p>Private credentials for your investigations.</p></div></div><div className="profile-page"><ModelKeys /></div></> : view === 'settings' ? <Configuration caps={caps} /> : view === 'help' ? <HelpPage /> : view === 'activity' ? <>
          <div className="page-heading"><div><span className="eyebrow">AUDIT TRAIL</span><h1>Activity log</h1><p>Recorded events from your selected investigation.</p></div></div>
          <div className="panel activity-panel">{run ? <EventLog run={run} /> : <Empty title="Select an investigation" text="Open a run from the sidebar to inspect its recorded event history." />}</div>
        </> : <>
          <div className="page-heading"><div><span className="eyebrow">AURORA SOFTWARE LABS / OMNIS</span><h1>Engineering workspace<span className="heading-dot">.</span></h1><p>Understand the issue. Inspect the evidence. Control the repair.</p></div><button className="button primary" disabled={!connected || liveGuest} onClick={() => openNew()}><Plus size={17} />New investigation</button></div>

          <div className="stats-grid">
            <Stat icon={<FolderGit2 size={19} />} label="Investigations" value={runs.length} detail={caps?.persistence || 'Your private workspace'} />
            <Stat icon={<Activity size={19} />} label="Needs attention" value={attention} detail="Setup or approval required" />
            <Stat icon={<ShieldCheck size={19} />} label="Verification" value={caps?.runner.available ? 'Runner available' : 'Setup needed'} detail={caps?.runner.available ? 'Execution evidence is reported per run' : caps?.runner.reason || 'Checking runner availability'} />
            <Stat icon={<GitBranch size={19} />} label="Execution mode" value={caps?.runner.available ? 'Isolated' : 'Read only'} detail={caps?.runner.available ? 'Docker · restricted network' : 'No repository code is executed'} />
          </div>

          {!selectedId ? <>
            <section className="welcome panel"><div className="welcome-copy"><span className="pill"><span className="tiny-dot green" /> EVIDENCE-DRIVEN ENGINEERING</span><h2>A clearer path<br />from issue to proof.</h2><p>Start with a repository and a reproducible problem. Follow the investigation, review its source references, and stay in control of every change.</p><div className="welcome-actions"><button className="button primary" disabled={!connected || liveGuest} onClick={() => openNew()}><Plus size={16} />Start an investigation</button><button className="button ghost" onClick={() => setView('settings')}><BookOpen size={16} />Review setup</button></div><span className="welcome-footnote"><LockKeyhole size={13} /> Your workspace · Approval before execution</span></div>
              <div className="welcome-diagram" aria-label="Repository, investigation, and evidence workflow"><div className="diagram-header"><span className="tiny-dot green" /> TRACEABLE BY DESIGN<span>OMNIS / 01</span></div><div className="diagram-orbit"><div className="orbit-ring" /><div className="orbit-ring inner" /><div className="diagram-center"><Logo small /></div><div className="orbit-label first"><FolderGit2 size={17} />Repository</div><div className="orbit-label second"><Search size={17} />Investigation</div><div className="orbit-label third"><FileJson size={17} />Evidence</div></div><div className="diagram-footer"><span>Source references</span><span>Recorded decisions</span><span>Honest outcomes</span></div></div>
            </section>
            <Workflow run={null} />
            <RunHistory runs={runs} filters={historyFilters} setFilters={setHistoryFilters} select={select} />
          </> : !run ? <div className="panel loading">{detailError ? <><span role="alert">{detailError}</span><button className="button ghost" onClick={() => void refreshDetail(selectedId)}><RefreshCw size={15} />Retry</button></> : <><LoaderCircle className="spin" />Loading investigation.</>}</div> : <>
            <section className="run-heading panel"><div className="run-icon"><Code2 size={21} /></div><div className="run-name"><div><span className="eyebrow">INVESTIGATION / {run.id.slice(0, 8)}</span><span className="badge">{run.source === 'fixture' ? 'BUNDLED FIXTURE' : 'GITHUB SOURCE'}</span></div><h2>{run.title}</h2><span className="inline subtle"><Github size={13} />{run.repository}<span>·</span><GitBranch size={13} />{run.branch}</span></div><div className="run-actions"><span className={`status-tag ${run.state === 'FAILED' ? 'failed' : ''}`}><span className="tiny-dot" />{friendly(run.state)}</span>{!ENDED.has(run.state) && run.state !== 'RELEASE_PREPARATION' && <button className="button compact ghost" disabled={busy} onClick={() => void action('cancel')}><X size={14} />Cancel</button>}</div></section>

            <RunRecovery run={run} caps={caps} guest={Boolean(auth.user.is_demo)} busy={busy} connected={connected && !liveGuest}
              configure={() => setView('settings')} resume={() => void action('resume')} duplicate={() => openNew(run)} open={browseTab} />
            <Workflow run={run} />

            <section className="investigation-grid"><div className="inspection panel">{liveGuest && <div className="source-metadata"><label><input type="checkbox" checked={followDemo} onChange={event => setFollowDemo(event.target.checked)} /> Follow live stages</label><span>{followDemo ? "Showing the current stage" : "Browsing manually"}</span></div>}<div className="tabs" role="tablist" aria-label="Investigation details">{(['repository', 'inspection', 'map', 'diagnosis', 'plan', 'patch', 'verification', 'evidence', 'release'] as Tab[]).map(t => <button role="tab" aria-selected={tab === t} className={tab === t ? 'tab active' : 'tab'} key={t} onClick={() => browseTab(t)}>{t === 'repository' ? <FolderGit2 size={15} /> : t === 'diagnosis' ? <Search size={15} /> : t === 'plan' ? <Layers3 size={15} /> : <FileJson size={15} />}{TAB_LABELS[t]}</button>)}</div>
              {tab === 'repository' && (index ? <><div className="source-metadata"><span>{index.files.length} files inspected{index.truncated ? ` / ${index.total_tree_files} tree files · partial index` : ''}</span><span>Captured source &middot; read only</span></div><SourceSearch key={run.id} files={index.files} inspect={inspect} /><div className="source-workspace"><div className="file-tree"><div className="file-tree-heading"><ChevronDown size={13} />SOURCE FILES</div>{index.files.map(f => <button key={f.path} className={f.path === file?.path ? 'file active' : 'file'} onClick={() => { setFilePath(f.path); setLine(undefined); }}><FileCode2 size={14} /><span>{f.path}</span>{f.is_test && <span className="test-dot" title="Test source (not executed)" />}</button>)}</div><div className="editor-wrap">{file && <><div className="editor-title"><FileCode2 size={14} /><span>{file.path}</span><span className="subtle">{file.lines} lines</span>{run.artifacts.patch?.data.changes.some(change => change.path === file.path) && <button className="button compact ghost" onClick={() => openDiff(file.path, line)}>View file changes</button>}</div><div className="editor"><Suspense fallback={<div className="editor-loading">Loading source viewer…</div>}><SourceViewer file={file} line={line} /></Suspense></div></>}</div></div><div className="source-footer"><span className="inline"><GitBranch size={12} />{index.revision_kind}</span><code title={index.revision}>{index.revision.length > 35 ? index.revision.slice(0, 35) + '…' : index.revision}</code></div></> : <Empty title="Source indexing pending" text="Source files will appear after the backend finishes reading the repository." />)}
              {tab === 'map' && (index ? <RepositoryMap index={index} inspect={inspect} /> : <Empty title="Indexing pending" text="The architecture map follows actual source inspection." />)}
              {tab === 'diagnosis' && (run.artifacts.diagnosis ? <div className="report"><div className="report-label">AI HYPOTHESIS <span className="badge">{run.artifacts.diagnosis.data.confidence} confidence · not test verified</span></div><h3>Likely root cause</h3><p>{run.artifacts.diagnosis.data.root_cause}</p><h3>Source references</h3>{run.artifacts.diagnosis.data.evidence.map((e, i) => <div className="citation" key={i}><button className="source-link" onClick={() => inspect(e.path, e.line)}><FileCode2 size={14} />{e.path}:{e.line}</button><p>{e.explanation}</p></div>)}<h3>Alternative explanations</h3>{run.artifacts.diagnosis.data.alternatives.length ? <ul>{run.artifacts.diagnosis.data.alternatives.map(a => <li key={a}>{a}</li>)}</ul> : <p>No alternatives were provided by the model.</p>}</div> : <Empty title="No diagnosis generated" text={caps?.model_configured ? 'A source-backed diagnosis will appear when its stage completes.' : 'Configure an AI model to investigate the indexed source. OMNIS does not substitute a scripted diagnosis.'} />)}
              {tab === 'inspection' && <InspectionReport report={run.artifacts.automatic_inspection?.data} inspect={inspect} />}
              {tab === 'plan' && (run.artifacts.plan ? <div className="report"><div className="report-label">PROPOSED CHANGES · NOT APPLIED</div><h3>Repair plan</h3><p>{run.artifacts.plan.data.summary}</p>{run.artifacts.plan.data.changes.map(c => <div className="citation" key={c.path}><code>{c.path}</code><p>{c.rationale}</p></div>)}<h3>Risks</h3><ul>{run.artifacts.plan.data.risks.map(r => <li key={r}>{r}</li>)}</ul><h3>{run.artifacts.tests ? 'Recorded check plan' : 'Proposed checks'}</h3><ul>{run.artifacts.plan.data.tests.map(t => <li key={t}>{t}</li>)}</ul>{run.state === 'AWAITING_APPROVAL' && <div ref={approvalArea}><PlanApproval run={run} caps={caps} busy={busy} action={action} /></div>}</div> : <Empty title="No repair plan yet" text="A plan follows a validated diagnosis. Approval is tied to the exact plan hash." />)}
              {(['patch', 'verification', 'evidence', 'release'] as Tab[]).includes(tab) && <div ref={tab === 'release' ? approvalArea : undefined}><RunResults run={run} mode={tab as 'patch' | 'verification' | 'evidence' | 'release'} caps={caps} busy={busy} action={action} diffFocus={diffFocus} openDiff={openDiff} openSource={inspect} openTab={browseTab} /></div>}
            </div>
            <aside className="run-sidebar"><div className="panel issue-card"><div className="panel-heading"><h2><FileText size={16} />Issue brief</h2></div><div className="issue-body"><span className="eyebrow">ACTUAL BEHAVIOR</span><p>{run.description}</p><span className="eyebrow">EXPECTED BEHAVIOR</span><p>{run.expected}</p><div className="issue-meta"><span>Created</span><span>{time(run.created_at)}</span><span>Inspected files</span><span>{index?.files.length ?? '—'}</span><span>Test files found</span><span>{index?.test_files.length ?? '—'}</span><span>Test execution</span><span>{run.artifacts.tests ? `Exit ${run.artifacts.tests.data.exit_code}` : run.artifacts.baseline_tests ? 'Baseline recorded' : 'Not run'}</span></div></div></div><div className="panel events-card"><div className="panel-heading"><h2><Terminal size={16} />Live activity</h2><span className="badge">{run.events.length}</span></div><EventLog run={run} compact /></div></aside></section>
          </>}
          <footer className="page-footer"><span><Hexagon size={13} />OMNIS by Aurora Software Labs</span><span>Understand · Investigate · Verify · Prove</span></footer>
        </>}
      </main>
    </div>
    {modal && <NewRun initial={duplicateFrom} connected={connected && Boolean(caps?.account_model_keys_required)} onClose={() => setModal(false)} onCreated={(created) => { setModal(false); select(created.id); setRun(created); void refresh(); }} />}
  </div>;
}

function Stat({ icon, label, value, detail }: { icon: React.ReactNode; label: string; value: number | string; detail: string }) {
  return <div className="stat panel"><div><span>{label}</span>{icon}</div><strong>{value}</strong><small>{detail}</small></div>;
}

function Empty({ title, text }: { title: string; text: string }) {
  return <div className="empty-state"><div className="empty-icon"><Boxes size={25} strokeWidth={1.4} /></div><h3>{title}</h3><p>{text}</p></div>;
}

function EventLog({ run, compact = false }: { run: Run; compact?: boolean }) {
  return <ol className={`event-log ${compact ? 'compact' : ''}`}>{[...run.events].reverse().map((e, i) => <li key={e.id}><div className={`event-dot ${i === 0 ? 'latest' : ''}`} /><div><div className="event-label"><strong>{friendly(e.state)}</strong><time dateTime={e.created_at}>{time(e.created_at)}</time></div><p>{e.message}</p></div></li>)}</ol>;
}

function NewRun({ onClose, onCreated, connected, initial }: { initial?: Run; onClose: () => void; onCreated: (r: Run) => void; connected: boolean }) {
  const auth = useAuth();
  const [form, setForm] = useState(() => initial ? {
    source: initial.source, repository: initial.repository, branch: initial.branch,
    title: initial.title, description: initial.description, expected: initial.expected,
  } : { ...SAMPLE });
  const [automatic, setAutomatic] = useState(!initial || initial.inspection_mode === 'automatic' || Boolean(initial.artifacts.inspection_request));
  const [reproduction, setReproduction] = useState(initial?.reproduction_steps || '');
  const [logs, setLogs] = useState(initial?.logs || '');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const dialogRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const dialog = dialogRef.current;
    dialog?.querySelector<HTMLElement>('button, input')?.focus();
    function key(e: KeyboardEvent) {
      if (e.key === 'Escape') { e.preventDefault(); closeRef.current(); }
      if (e.key === 'Tab' && dialog) {
        const nodes = [...dialog.querySelectorAll<HTMLElement>('button:not(:disabled), input, textarea, select')];
        if (e.shiftKey && document.activeElement === nodes[0]) { e.preventDefault(); nodes.at(-1)?.focus(); }
        else if (!e.shiftKey && document.activeElement === nodes.at(-1)) { e.preventDefault(); nodes[0]?.focus(); }
      }
    }
    document.addEventListener('keydown', key);
    const oldOverflow = document.body.style.overflow; document.body.style.overflow = 'hidden';
    return () => { document.removeEventListener('keydown', key); document.body.style.overflow = oldOverflow; previous?.focus(); };
  }, []);
  function update(name: string, value: string) { setForm(f => ({ ...f, [name]: value })); }
  async function submit(e: FormEvent) {
    e.preventDefault(); if (submitting) return;
    setSubmitting(true); setError('');
    try { onCreated(await api<Run>('/runs', { method: 'POST', body: JSON.stringify({ ...form, ...(form.source === 'github' && automatic ? { title: 'Automatic repository investigation', description: 'Inspect this repository recursively for source defects, broken local imports and file links across supported source languages. Investigate a supported finding with source evidence; report uncertainty and incomplete coverage.', expected: 'Identify a concrete reproducible defect and propose a minimal scoped repair. Do not invent defects or claim tests have run.' } : {}), inspection_mode: form.source === 'github' && automatic ? 'automatic' : 'issue', reproduction_steps: reproduction, logs }) })); }
    catch (err) { setError((err as Error).message); setSubmitting(false); }
  }
  return <div className="modal-backdrop"><div ref={dialogRef} className="modal" role="dialog" aria-modal="true" aria-labelledby="new-run-title"><div className="modal-header"><div><span className="eyebrow">START WITH THE PROBLEM</span><h2 id="new-run-title">{initial ? "Duplicate investigation" : "New investigation"}</h2></div><button className="icon-button" aria-label="Close dialog" onClick={onClose}><X size={20} /></button></div><form onSubmit={submit}><div className="form-body"><div className="source-options"><button type="button" className={form.source === 'fixture' ? 'source-option active' : 'source-option'} onClick={() => setForm({ ...SAMPLE })}><Boxes size={19} /><strong>Checkout fixture</strong><span>Bundled Python source · reproducible issue</span></button><button type="button" disabled={auth.user.is_demo} title={auth.user.is_demo ? 'Sign in to connect your repository' : undefined} className={form.source === 'github' ? 'source-option active' : 'source-option'} onClick={() => setForm({ source: 'github', repository: '', branch: 'main', title: '', description: '', expected: '' })}><Github size={19} /><strong>GitHub repository</strong><span>{auth.user.is_demo ? 'Sign in to connect your repository' : 'Nested source inspection · multiple languages'}</span></button></div>{form.source === 'github' && <RepositoryFields repository={form.repository} branch={form.branch} update={update} />}{form.source === 'github' && <label className="consent-check"><input type="checkbox" checked={automatic} onChange={e => setAutomatic(e.target.checked)} />Find issues automatically · no bug description needed</label>}{!(form.source === 'github' && automatic) && <><label>Issue title<input required minLength={5} maxLength={160} value={form.title} onChange={e => update('title', e.target.value)} placeholder="Describe the problem in one sentence" /></label><label>Actual behavior & reproduction<textarea required minLength={15} maxLength={6000} rows={4} value={form.description} onChange={e => update('description', e.target.value)} placeholder="What happens? Include reproducible inputs and output." /></label><label>Expected behavior<textarea required minLength={5} maxLength={2000} rows={3} value={form.expected} onChange={e => update('expected', e.target.value)} placeholder="What should happen instead?" /></label></>}<details className="extra-issue-fields" open={initial && (initial.reproduction_steps || initial.logs) ? true : undefined}><summary>Reproduction steps and logs (optional)</summary><label>Steps to reproduce<textarea rows={3} maxLength={4000} value={reproduction} onChange={e => setReproduction(e.target.value)} /></label><label>Relevant logs<textarea rows={4} maxLength={20000} value={logs} onChange={e => setLogs(e.target.value)} placeholder="Avoid including secrets in logs." /></label></details><div className="notice-inline"><LockKeyhole size={16} />Indexing reads source only. Repair execution requires your approval and an available isolated runner.</div>{error && <p className="form-error" role="alert">{error}</p>}</div><div className="modal-footer"><button className="button ghost" type="button" onClick={onClose}>Cancel</button><button className="button primary" disabled={submitting || !connected}>{submitting ? <LoaderCircle size={16} className="spin" /> : <Search size={16} />}{submitting ? 'Creating…' : 'Start investigation'}</button></div></form></div></div>;
}
