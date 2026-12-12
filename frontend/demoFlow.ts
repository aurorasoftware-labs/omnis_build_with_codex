export const DEMO_STAGE_TABS = {
  CREATED: 'repository',
  REPOSITORY_ANALYSIS: 'repository',
  AWAITING_CONFIGURATION: 'repository',
  ISSUE_ANALYSIS: 'diagnosis',
  DIAGNOSIS: 'diagnosis',
  REPAIR_PLANNING: 'plan',
  AWAITING_APPROVAL: 'plan',
  AWAITING_SANDBOX: 'plan',
  SANDBOX_INITIALIZATION: 'verification',
  BASELINE_TEST_EXECUTION: 'verification',
  REPAIR_EXECUTION: 'patch',
  TEST_EXECUTION: 'verification',
  SECURITY_ANALYSIS: 'verification',
  INDEPENDENT_REVIEW: 'verification',
  REPAIR_PROOF_GENERATION: 'evidence',
  AWAITING_RELEASE_APPROVAL: 'release',
  RELEASE_PREPARATION: 'release',
  COMPLETED: 'evidence',
  FAILED: 'evidence',
  CANCELLED: 'evidence',
} as const;

export function liveStageTab(state: string) {
  return DEMO_STAGE_TABS[state as keyof typeof DEMO_STAGE_TABS] ?? 'repository';
}

export function approvalTab(state: string | undefined) {
  if (state === 'AWAITING_APPROVAL') return 'plan';
  if (state === 'AWAITING_RELEASE_APPROVAL') return 'release';
}
