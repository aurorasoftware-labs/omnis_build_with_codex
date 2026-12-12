export type RunSummary = {
  id: string; title: string; source: 'fixture' | 'github'; repository: string;
  state: string; created_at: string; updated_at: string; error: string | null;
  proof_status?: string | null;
};
export type SourceFile = {
  path: string; content: string; sha256: string; lines: number; is_test: boolean;
  imports: string[]; symbols: { name: string; line: number; kind: string }[];
  syntax_error: { line: number; message: string } | null;
};
export type RepositoryIndex = {
  repository: string; source: string; revision: string; revision_kind: string;
  branch: string; files: SourceFile[]; total_tree_files: number; truncated: boolean;
  languages: string[]; test_files: string[]; execution: string;
  architecture?: { modules: { path: string; is_test: boolean; symbols: { name: string; line: number; kind: string }[] }[];
    dependency_edges: { from: string; to: string; kind: string }[]; dependencies: string[]; frameworks: string[]; entry_points: string[]; symbol_count: number; limitations: string[] };
};
export type Diagnosis = { root_cause: string; confidence: string; alternatives: string[];
  evidence: { path: string; line: number; explanation: string }[] };
export type Plan = { summary: string; changes: { path: string; rationale: string }[]; risks: string[]; tests: string[] };
export type Artifact<T> = { data: T; sha256: string; created_at: string };
export type Patch = { summary: string; diff: string; patch_sha256: string; changes: { path: string; before: string; after: string; before_sha256: string; after_sha256: string }[] };
export type TestReport = { exit_code: number; counts: { tests: number; failures: number; errors: number; skipped: number }; stdout: string; command: string[]; environment: string; duration_seconds: number; snapshot_sha256: string; timed_out: boolean; output_truncated: boolean; build: { passed: boolean; errors: { path: string; message: string }[] } };
export type SecurityReport = { scope: string; files_checked: string[]; checks: string[]; dependency_scan: string; limitations: string[]; findings: { path: string; line: number; severity: string; rule: string; message: string }[] };
export type ReviewReport = { decision: string; summary: string; concerns: string[]; required_corrections: string[]; tests_adequate: boolean; context_independence: string; reviewer_provider: string };
export type Proof = { proof_id: string; created_at: string; verification_status: string; concerns: string[]; scope: string; integrity_note: string; evidence_manifest: { kind: string; sha256: string; created_at: string }[] };
export type Run = RunSummary & {
  branch: string; description: string; expected: string;
  reproduction_steps: string; logs: string;
  inspection_mode?: 'automatic' | 'issue';
  events: { id: number; state: string; message: string; created_at: string }[];
  artifacts: {
    automatic_inspection?: Artifact<{ findings: { path: string; line: number; rule: string; message: string; confidence: string }[]; files_inspected: number; eligible_files: number; tree_files: number; partial: boolean; revision: string; limitations: string[]; repair_snapshot_files: string[] }>;  repository?: Artifact<RepositoryIndex>; diagnosis?: Artifact<Diagnosis>; plan?: Artifact<Plan>;
    issue?: Artifact<{ expected_behavior: string; actual_behavior: string; reproduction_steps: string[]; missing_information: string[]; relevant_paths: string[] }>;
    inspection_request?: Artifact<{ mode: 'automatic' }>;
    patch?: Artifact<Patch>; baseline_tests?: Artifact<TestReport>; tests?: Artifact<TestReport>; security?: Artifact<SecurityReport>;
    review?: Artifact<ReviewReport>; proof?: Artifact<Proof>;
    publication_policy?: Artifact<{ mode: string; repository: string; base_branch: string }>;
    release_pr?: Artifact<{ pull_request_url?: string; draft?: boolean }>;
    release?: Artifact<{ action: string; branch: string; pull_request_url?: string; draft?: boolean; merged?: boolean; merge_blocked?: string }> };
  approval: { plan_hash: string; repository_hash: string; created_at: string; publication_policy_hash?: string | null } | null;
  agents: { id: string; stage: string; status: string; started_at: string; finished_at: string | null }[];
  usage: { stage: string; model: string; input_tokens: number | null; output_tokens: number | null; created_at: string }[];
};
export type Capabilities = {
  account_model_keys_required?: boolean;
  execution_profiles?: string[];
  demo?: boolean; demo_live_models?: boolean;
  mode: string; persistence: string; model_configured: boolean; model_name: string | null;
  sandbox_execution: boolean; supabase_auth: boolean; notice: string;
  provider: string; runner: { available: boolean; reason?: string; image?: string; provider?: string; execution_verified?: boolean }; firebase_auth: boolean;
  independent_review: boolean; repair_pipeline: boolean; github_release_enabled: boolean; github_connected?: boolean;
};

let tokenProvider: (() => Promise<string | null>) | null = null;
export class ApiError extends Error {
  readonly payload: unknown;
  constructor(message: string, payload: unknown) {
    super(message);
    this.payload = payload;
  }
}
let cacheGeneration = 0;
const runCache = new Map<string, { etag: string; data: unknown }>();
export function clearApiCache() { cacheGeneration++; runCache.clear(); }
export function setTokenProvider(provider: (() => Promise<string | null>) | null) {
  tokenProvider = provider;
  clearApiCache();
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const generation = cacheGeneration;
  const token = tokenProvider ? await tokenProvider() : null;
  const cacheable = (!init?.method || init.method === 'GET') && /^\/runs\/[a-f0-9-]+$/.test(path);
  const cached = cacheable && generation === cacheGeneration ? runCache.get(path) : undefined;
  const response = await fetch(`/api${path}`, {
    credentials: 'same-origin', ...init, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(cached ? { 'If-None-Match': cached.etag } : {}), ...init?.headers },
  });
  if (response.status === 304 && cached) return cached.data as T;
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    let payload: unknown;
    try {
      const body = await response.json();
      payload = body;
      message = typeof body.detail === 'string' ? body.detail : 'Check the form fields and try again.';
    } catch { /* A disconnected proxy may return a non-JSON response. */ }
    throw new ApiError(message, payload);
  }
  const data = await response.json();
  const etag = response.headers.get('etag');
  if (etag && cacheable && generation === cacheGeneration && !init?.signal?.aborted) {
    runCache.set(path, { etag, data });
    if (runCache.size > 20) runCache.delete(runCache.keys().next().value!);
  }
  return data;
}

export async function downloadEvidence(path: string, filename: string): Promise<void> {
  const token = tokenProvider ? await tokenProvider() : null;
  const response = await fetch(`/api${path}`, { credentials: 'same-origin', headers: token ? { Authorization: `Bearer ${token}` } : {} });
  if (!response.ok) throw new Error(`Export failed (${response.status}). Sign in and try again.`);
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a'); link.href = url; link.download = filename;
  document.body.append(link); link.click(); link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function friendly(state: string): string {
  return ({ CREATED: 'Queued', REPOSITORY_ANALYSIS: 'Indexing source', AWAITING_CONFIGURATION: 'Model setup needed',
    ISSUE_ANALYSIS: 'Analyzing issue', DIAGNOSIS: 'Investigating', REPAIR_PLANNING: 'Planning repair',
    AWAITING_APPROVAL: 'Awaiting approval', AWAITING_SANDBOX: 'Runner unavailable',
    SANDBOX_INITIALIZATION: 'Preparing sandbox', BASELINE_TEST_EXECUTION: 'Running baseline', REPAIR_EXECUTION: 'Generating patch',
    TEST_EXECUTION: 'Running tests', SECURITY_ANALYSIS: 'Checking security', INDEPENDENT_REVIEW: 'Independent review',
    REPAIR_PROOF_GENERATION: 'Generating proof', AWAITING_RELEASE_APPROVAL: 'Release approval needed', RELEASE_PREPARATION: 'Preparing release',
    CANCELLED: 'Cancelled', FAILED: 'Failed', COMPLETED: 'Completed' } as Record<string, string>)[state] || state;
}

export function time(value: string): string {
  return new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}
