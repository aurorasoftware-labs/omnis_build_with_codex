import assert from 'node:assert/strict';
import test from 'node:test';
import { approvalTab, liveStageTab } from './demoFlow.ts';

test('live demo follows the server state through both approval checkpoints', () => {
  const states = ['REPOSITORY_ANALYSIS', 'DIAGNOSIS', 'AWAITING_APPROVAL', 'BASELINE_TEST_EXECUTION',
    'REPAIR_EXECUTION', 'INDEPENDENT_REVIEW', 'REPAIR_PROOF_GENERATION', 'AWAITING_RELEASE_APPROVAL', 'COMPLETED'];
  assert.deepEqual(states.map(liveStageTab), ['repository', 'diagnosis', 'plan', 'verification',
    'patch', 'verification', 'evidence', 'release', 'evidence']);
  assert.equal(liveStageTab('FAILED'), 'evidence');
});

test('human checkpoints select approval tabs independently of guest following', () => {
  assert.equal(approvalTab('AWAITING_APPROVAL'), 'plan');
  assert.equal(approvalTab('AWAITING_RELEASE_APPROVAL'), 'release');
  assert.equal(approvalTab('REPAIR_EXECUTION'), undefined);
  assert.equal(approvalTab(undefined), undefined);
});
