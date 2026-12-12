import { useEffect, useState } from 'react';
import { ChevronRight, FileCode2, FolderGit2, Search } from 'lucide-react';
import { api, friendly, type RunSummary } from './api';

export type HistoryFilters = { query: string; repository: string; state: string; proof: string; from: string; through: string };
export const emptyHistoryFilters: HistoryFilters = { query: '', repository: '', state: '', proof: '', from: '', through: '' };

const approvalStates = ['AWAITING_APPROVAL', 'AWAITING_RELEASE_APPROVAL'];
const proofOptions = ['VERIFIED', 'VERIFIED_WITH_WARNINGS', 'REJECTED', 'NOT_VERIFIED', 'FAILED'];
const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' });

function localDay(date: Date) {
  return [date.getFullYear(), date.getMonth() + 1, date.getDate()].map((part, i) => String(part).padStart(i === 0 ? 4 : 2, '0')).join('-');
}

export default function RunHistory({ runs, filters, setFilters, select }: {
  runs: RunSummary[]; filters: HistoryFilters; setFilters: (filters: HistoryFilters) => void; select: (id: string) => void;
}) {
  const [proofData, setProofData] = useState<{ version: string; statuses: Map<string, string | null>; error?: string }>();
  const [retry, setRetry] = useState(0);
  const proofVersion = filters.proof && runs.length ? runs.map(r => `${r.id}:${r.state}`).join(',') : '';
  useEffect(() => {
    if (!proofVersion) return;
    const request = new AbortController();
    void api<RunSummary[]>('/runs?include_proof=true', { signal: request.signal }).then(list => {
      if (!request.signal.aborted) setProofData({ version: proofVersion, statuses: new Map(list.map(run => [run.id, run.proof_status ?? null])) });
    }).catch(err => {
      if (!request.signal.aborted) setProofData({ version: proofVersion, statuses: new Map(), error: err.message });
    });
    return () => request.abort();
  }, [proofVersion, retry]);

  const proofReady = proofData?.version === proofVersion && !proofData.error;
  const proofError = proofData?.version === proofVersion ? proofData.error : undefined;
  const activeFilters = Object.values(filters).some(Boolean);
  const invalidRange = Boolean(filters.from && filters.through && filters.from > filters.through);
  const repositories = [...new Set(runs.map(run => run.repository))].sort();
  const states = [...new Set([filters.state, ...runs.map(run => run.state)])].filter(state => state && state !== 'approval').sort();
  const query = filters.query.trim().toLowerCase();
  const filtered = runs.filter(run => {
    const day = localDay(new Date(run.created_at));
    const proof = proofReady ? proofData.statuses.get(run.id) : undefined;
    const matchesState = filters.state === 'approval' ? approvalStates.includes(run.state) : !filters.state || run.state === filters.state;
    const matchesProof = filters.proof === 'unrecorded' ? proof === null : !filters.proof || proof === filters.proof;
    return matchesState && matchesProof && (!filters.repository || run.repository === filters.repository) &&
      (!filters.from || day >= filters.from) && (!filters.through || day <= filters.through) &&
      `${run.title} ${run.repository}`.toLowerCase().includes(query);
  });
  function change(field: keyof HistoryFilters, value: string) { setFilters({ ...filters, [field]: value }); }

  return <section className="panel runs-panel">
    <div className="panel-heading">
      <div><h2>Recent investigations <span className="badge">{filtered.length} / {runs.length}</span></h2><p>Showing up to 100 recent runs.</p></div>
      <button className="button compact ghost" aria-pressed={filters.state === 'approval'} onClick={() => change('state', filters.state === 'approval' ? '' : 'approval')}>Awaiting my approval</button>
    </div>
    <div className="history-filters">
      <label>Search<span className="search-box"><Search size={15} aria-hidden="true" /><input aria-label="Search investigations" value={filters.query} onChange={e => change('query', e.target.value)} placeholder="Title or repository" /></span></label>
      <label>Repository<select value={filters.repository} onChange={e => change('repository', e.target.value)}><option value="">All repositories</option>{[...new Set([filters.repository, ...repositories])].filter(Boolean).map(repo => <option key={repo}>{repo}</option>)}</select></label>
      <label>Workflow state<select value={filters.state} onChange={e => change('state', e.target.value)}><option value="">All states</option><option value="approval">Awaiting my approval</option>{states.map(state => <option key={state} value={state}>{friendly(state)}</option>)}</select></label>
      <label>Proof status<select value={filters.proof} onChange={e => change('proof', e.target.value)}><option value="">All proof statuses</option><option value="unrecorded">No proof recorded</option>{proofOptions.map(status => <option key={status} value={status}>{status.replaceAll('_', ' ')}</option>)}</select></label>
      <label>Created from<input type="date" value={filters.from} onChange={e => change('from', e.target.value)} /></label>
      <label>Created through<input type="date" value={filters.through} onChange={e => change('through', e.target.value)} /></label>
      {activeFilters && <button className="button compact ghost" onClick={() => setFilters(emptyHistoryFilters)}>Clear filters</button>}
    </div>
    {invalidRange ? <div className="table-empty" role="alert">Choose an end date on or after the start date.</div>
      : filters.proof && runs.length > 0 && !proofReady ? <div className="table-empty" role={proofError ? 'alert' : 'status'}>
        {proofError ? <>{proofError}<button className="button compact ghost" onClick={() => { setProofData(undefined); setRetry(n => n + 1); }}>Retry</button></> : 'Loading recorded proof statuses.'}
      </div>
      : !filtered.length ? <div className="table-empty"><FolderGit2 size={22} /><span>{activeFilters ? 'No investigations match these filters.' : 'No investigations yet.'}</span></div>
      : <div className="run-table">
        <div className="table-header"><span>INVESTIGATION</span><span>REPOSITORY</span><span>STATUS</span><span>CREATED</span></div>
        {filtered.map(run => <button className="table-row" key={run.id} onClick={() => select(run.id)}>
          <span><FileCode2 size={16} />{run.title}</span><span>{run.repository}</span>
          <span className="table-status">{friendly(run.state)}</span><span>{dateFormat.format(new Date(run.created_at))}<ChevronRight size={14} /></span>
        </button>)}
      </div>}
  </section>;
}
