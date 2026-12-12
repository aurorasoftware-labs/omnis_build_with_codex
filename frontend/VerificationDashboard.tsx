import { Download, FileCode2, FileJson, ShieldCheck } from 'lucide-react';
import type { Run, TestReport } from './api';

function executionLabel(report: TestReport) {
  if (report.timed_out) return 'TIMED OUT';
  if (!report.build.passed || report.exit_code || report.counts.failures || report.counts.errors) return 'FAILED';
  return report.counts.tests > report.counts.skipped ? 'PASSED' : 'NO EXECUTED TESTS';
}

function Tests({ title, report }: { title: string; report?: TestReport }) {
  if (!report) return <section className="test-card"><h4>{title}</h4><p>No execution recorded.</p></section>;
  const label = executionLabel(report);
  return <section className="test-card"><h4>{title}</h4>
    <span className={`status-tag ${label === 'FAILED' || label === 'TIMED OUT' ? 'failed' : ''}`}>{label}</span>
    <dl>
      <dt>Tests</dt><dd>{report.counts.tests}</dd>
      <dt>Failures / errors</dt><dd>{report.counts.failures} / {report.counts.errors}</dd>
      <dt>Skipped</dt><dd>{report.counts.skipped}</dd>
      <dt>Exit code</dt><dd>{report.exit_code}</dd>
      <dt>Duration</dt><dd>{report.duration_seconds}s</dd>
      <dt>Environment</dt><dd>{report.environment}</dd>
      <dt>Syntax / build</dt><dd>{report.build.passed ? 'Passed' : 'Failed'}</dd>
    </dl>
    <details><summary>Command and captured output{report.output_truncated ? ' (truncated)' : ''}</summary>
      <pre>{report.command?.join(' ')}{'\n\n'}{report.stdout}</pre>
      {report.build.errors.map((error, i) => <p key={i}><code>{error.path}</code> {error.message}</p>)}
    </details>
    <p className="subtle">Snapshot SHA-256 <code>{report.snapshot_sha256}</code></p>
  </section>;
}

export default function VerificationDashboard({ run, openDiff, openProof, downloadBundle }: {
  run: Run; openDiff: (path: string) => void; openProof: () => void; downloadBundle: () => void;
}) {
  const { baseline_tests, tests, proof, patch, review, security } = run.artifacts;
  const status = proof?.data.verification_status || 'NOT_VERIFIED';
  const decision = review?.data.decision;
  return <div className="report verification-dashboard">
    <div className="verification-heading"><h3>Before and after repair</h3>
      <span className={`status-tag ${['FAILED', 'REJECTED'].includes(status) ? 'failed' : ''}`}>Proof · {status}</span>
    </div>
    <div className="test-comparison"><Tests title="Baseline" report={baseline_tests?.data} /><Tests title="After repair" report={tests?.data} /></div>
    <section className="verification-section">
      <h3>Changed files</h3>
      {patch?.data.changes.length ? <div className="diff-files">{patch.data.changes.map(change =>
        <button type="button" className="button compact ghost" key={change.path} onClick={() => openDiff(change.path)}><FileCode2 size={14} />{change.path}</button>,
      )}</div> : <p>No patch recorded.</p>}
    </section>
    <section className="verification-section">
      <h3>Independent review</h3>
      {review ? <>
        <span className={`status-tag ${decision === 'approve' ? '' : 'failed'}`}>{decision?.replaceAll('_', ' ').toUpperCase()}</span>
        <p>{review.data.summary}</p><p>{review.data.context_independence}</p>
        <p>Test evidence judged adequate · {review.data.tests_adequate ? 'Yes' : 'No'}</p>
        {[...review.data.concerns, ...review.data.required_corrections].length > 0 &&
          <ul>{[...review.data.concerns, ...review.data.required_corrections].map((item, i) => <li key={i}>{item}</li>)}</ul>}
      </> : <p>No independent review recorded.</p>}
    </section>
    <section className="verification-section">
      <h3>Scoped security analysis</h3>
      {security ? <>
        <p>{security.data.scope}</p>
        {security.data.findings.length ? security.data.findings.map((finding, i) => <div className={`finding ${finding.severity}`} key={i}>
          <strong>{finding.severity.toUpperCase()} · {finding.rule}</strong><code>{finding.path}:{finding.line}</code><p>{finding.message}</p>
        </div>) : <div className="notice-inline"><ShieldCheck size={16} />No findings from the performed checks.</div>}
        <p>Dependency advisory scan · {security.data.dependency_scan}</p>
        <ul>{security.data.limitations.map(item => <li key={item}>{item}</li>)}</ul>
      </> : <p>No security checks recorded.</p>}
    </section>
    <div className="export-actions">
      <button className="button ghost" onClick={openProof}><FileJson size={16} />Open Repair Proof</button>
      <button className="button ghost" onClick={downloadBundle}><Download size={16} />Download proof bundle</button>
    </div>
  </div>;
}
