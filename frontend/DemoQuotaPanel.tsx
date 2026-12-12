import { useEffect, useState } from 'react';
import { api } from './api';

type Quota = { used: number; limit: number };

export default function DemoQuotaPanel() {
  const [quota, setQuota] = useState<Quota>();
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    const request = new AbortController();
    void api<Quota>('/demo/quota', { signal: request.signal }).then(setQuota).catch(err => {
      if (!request.signal.aborted) setError(err.message);
    });
    return () => request.abort();
  }, []);

  async function refresh() {
    setBusy(true); setConfirm(false); setError(''); setNotice('');
    try { setQuota(await api<Quota>('/demo/quota')); }
    catch (err) { setError((err as Error).message); }
    finally { setBusy(false); }
  }

  async function reset() {
    if (!quota || !confirm) return;
    setBusy(true); setConfirm(false); setError(''); setNotice('');
    try {
      const current = await api<Quota>('/demo/quota/reset', {
        method: 'POST',
        body: JSON.stringify({ expected_used: quota.used }),
      });
      setQuota(current);
      setNotice('Public demo quota reset.');
    } catch (err) { setError((err as Error).message); }
    finally { setBusy(false); }
  }

  return <section className="panel config-card profile-card">
    <div className="panel-heading"><h2>Public demo quota</h2></div>
    <div className="report profile-form">
      {quota && <p>{Math.max(0, quota.limit - quota.used)} of {quota.limit} runs available.</p>}
      <button type="button" className="button ghost" disabled={busy} onClick={() => void refresh()}>Refresh count</button>
      {confirm ? <>
        <p>Restore the full shared run limit. Existing investigations and evidence will remain available.</p>
        <button type="button" className="button primary" disabled={busy} onClick={() => void reset()}>Confirm reset</button>
        <button type="button" className="button ghost" onClick={() => setConfirm(false)}>Cancel</button>
      </> : <button type="button" className="button primary" disabled={busy || !quota?.used} onClick={() => setConfirm(true)}>Reset demo limit</button>}
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert" className="form-error">{error}</p>}
    </div>
  </section>;
}
