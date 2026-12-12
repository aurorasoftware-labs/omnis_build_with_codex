import assert from 'node:assert/strict';
import test from 'node:test';
import { searchSource } from './searchCapturedSource.ts';

test('search matches captured paths and literal text case-insensitively', () => {
  const files = [{ path: 'src/Discount.ts', content: 'const total = 0;\r\nreturn discount[0];' }];
  assert.deepEqual(searchSource(files, '  DISCOUNT  '), {
    matches: [{ path: files[0].path }, { path: files[0].path, line: 2, preview: 'return discount[0];' }],
    truncated: false,
  });
  assert.equal(searchSource(files, '[0]').matches[0].line, 2);
  assert.deepEqual(searchSource(files, '   ').matches, []);
  assert.deepEqual(searchSource(files, 'missing').matches, []);
});

test('search distinguishes exactly 50 matches from a truncated result', () => {
  const files = count => [{ path: 'source.txt', content: 'match\n'.repeat(count) }];
  assert.equal(searchSource(files(50), 'match').truncated, false);
  const result = searchSource(files(51), 'match');
  assert.equal(result.truncated, true);
  assert.equal(result.matches.length, 50);
  assert.equal(result.matches[49].line, 50);
});
