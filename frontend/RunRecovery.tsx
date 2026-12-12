import { AlertCircle, Copy, Settings2 } from 'lucide-react';
import { friendly, type Capabilities, type Run } from './api';

export default function RunRecovery({ run, caps, guest, busy, connected, configure, resume, duplicate, open }: {
  run: Run; caps: Capabilities | null; guest: boolean; busy: boolean; connected: boolean;
  configure: () => void; resume: () => void; duplicate: () => void; open: (tab: 'evidence' | 'release') => void;
}) {
  if (run.state === 'AWAITING_CONFIGURATION' || run.state === 'AWAITING_SANDBOX') {
    const model = run.state === 'AWAITING_CONFIGURATION';
    const ready = model ? caps?.model_configured && !guest : caps?.runner.available;
    const reason = model
      ? guest ? 'Guest sessions can explore source and export evidence. Sign in to configure a model.' : 'Save a provider key in My AI keys and select that provider in Configuration.'
      : caps?.runner.reason || 'The approved plan can resume when the isolated runner is available.';
    return <section className="attention-banner run-recovery" aria-label="Investigation recovery">
      <Settings2 size={19} /><div><strong>{model ? 'Waiting for model configuration' : 'Waiting for the isolated runner'}</strong><p>{reason}</p></div>
      <button className="button compact ghost" onClick={configure}>Configuration</button>
      <button className="button compact primary" disabled={busy || !ready} onClick={resume}>Resume investigation</button>
    </section>;
  }
  const failed = run.state === 'FAILED';
  const cancelled = run.state === 'CANCELLED';
  const rejected = run.state === 'COMPLETED' && run.artifacts.proof?.data.verification_status === 'REJECTED';
  if (!failed && !cancelled && !rejected) return null;
  const previousStage = [...run.events].reverse().find(event => !['FAILED', 'CANCELLED'].includes(event.state));
  const publication = previousStage?.state === 'RELEASE_PREPARATION';
  const failedEvent = [...run.events].reverse().find(event => event.state === run.state);
  const reason = run.error || (rejected ? run.artifacts.proof?.data.concerns[0] : failedEvent?.message);
  return <section className="attention-banner run-recovery" aria-label="Investigation recovery">
    <AlertCircle size={19} /><div>
      <strong>{failed ? 'Investigation failed' : cancelled ? 'Investigation cancelled' : 'Repair rejected by verification'}</strong>
      {previousStage && !rejected && <p>Last workflow stage · {friendly(previousStage.state)}</p>}
      {reason && <p>{reason}</p>}
      <p>{publication ? 'Review the recorded branch or pull request before starting another investigation.' : 'A new investigation starts with the same issue details and requires fresh approval.'}</p>
    </div>
    <button className="button compact ghost" onClick={() => open(publication ? 'release' : 'evidence')}>{publication ? 'View release activity' : 'View recorded proof'}</button>
    <button className="button compact primary" disabled={!connected} onClick={duplicate}><Copy size={15} />Duplicate investigation</button>
  </section>;
}
