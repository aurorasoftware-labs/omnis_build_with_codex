import assert from 'node:assert/strict';
import test from 'node:test';
import { api, clearApiCache } from './api.ts';

test('run detail cache reuses ETags and ignores responses from a cleared session', async t => {
  const path = '/runs/abc-123';
  let finish;
  const fetch = t.mock.method(globalThis, 'fetch', () => new Promise(resolve => { finish = resolve; }));
  const stale = api(path);
  clearApiCache();
  finish(Response.json({ title: 'Previous session' }, { headers: { etag: '"stale"' } }));
  await stale;

  const first = api(path);
  assert.equal(fetch.mock.calls[1].arguments[1].headers['If-None-Match'], undefined);
  finish(Response.json({ title: 'Current session' }, { headers: { etag: '"current"' } }));
  assert.deepEqual(await first, { title: 'Current session' });

  const cached = api(path);
  assert.equal(fetch.mock.calls[2].arguments[1].headers['If-None-Match'], '"current"');
  finish(new Response(null, { status: 304 }));
  assert.deepEqual(await cached, { title: 'Current session' });
});
