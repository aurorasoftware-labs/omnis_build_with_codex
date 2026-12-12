import { useState } from 'react';
import { Download } from 'lucide-react';
import { downloadEvidence } from './api';

export default function ProofSummaryExport({ runId }: { runId: string }) {
  const [source, setSource] = useState(false);
  const [logs, setLogs] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function download() {
    setError('');
    setBusy(true);
    const params = new URLSearchParams();
    if (source) params.set('include_source', 'true');
    if (logs) params.set('include_logs', 'true');
    try { await downloadEvidence(`/runs/${runId}/summary.html?${params}`, `omnis-${runId}-summary.html`); }
    catch (err) { setError((err as Error).message); }
    finally { setBusy(false); }
  }

  return <section className="proof-summary-export">
    <h3>Shareable proof summary</h3>
    <p>Download a compact HTML file with the repository, revision, test counts, review decision and evidence scope.</p>
    <label className="consent-check"><input type="checkbox" checked={source} onChange={e => setSource(e.target.checked)} /> Include captured source and patch</label>
    <label className="consent-check"><input type="checkbox" checked={logs} onChange={e => setLogs(e.target.checked)} /> Include issue and execution logs</label>
    {(source || logs) && <p className="subtle">Review included material before sharing private source or logs.</p>}
    <button type="button" className="button ghost" disabled={busy} onClick={() => void download()}><Download size={16} />{busy ? 'Preparing summary' : 'Download HTML summary'}</button>
    {error && <p className="form-error" role="alert">{error}</p>}
  </section>;
}
