import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
const source = await fs.readFile(new URL('../functions/_lib/central-maintenance.js', import.meta.url), 'utf8');
let serial = 0;
const load = () => import('data:text/javascript;base64,' + Buffer.from(source + `\n// test ${serial++}`).toString('base64'));
const row = (overrides = {}) => ({ maintenance_enabled: true, maintenance_start: new Date(Date.now()-60000).toISOString(), maintenance_end: new Date(Date.now()+60000).toISOString(), maintenance_message: 'Updating <script>alert(1)</script> & services', ...overrides });
test('schedule boundaries, disabled and invalid windows', async () => {
  const { activeWindow } = await load();
  const config = row({ maintenance_start:'2030-01-01T00:00:00Z', maintenance_end:'2030-01-01T01:00:00Z' });
  const start = Date.parse(config.maintenance_start), end = Date.parse(config.maintenance_end);
  assert.equal(activeWindow(config,start-1),false); assert.equal(activeWindow(config,start),true);
  assert.equal(activeWindow(config,end-1),true); assert.equal(activeWindow(config,end),false);
  assert.equal(activeWindow({...config,maintenance_enabled:false},start),false);
  assert.equal(activeWindow({...config,maintenance_end:'invalid'},start),false);
  assert.equal(activeWindow({...config,maintenance_end:config.maintenance_start},start),false);
});
test('direct deep links and APIs get uncached 503 with safe visitor message; assets and admin recovery work', async () => {
  const original = global.fetch;
  let calls=0, requested='';
  global.fetch = async url => { calls++; requested=String(url); return Response.json([row()]); };
  try {
    const gate=await load();
    const response=await gate.maintenanceResponse(new Request('https://test.pages.dev/deep/route?x=1'));
    assert.equal(response.status,503); assert.equal(response.headers.get('Cache-Control'),'no-store, max-age=0');
    assert.ok(Number(response.headers.get('Retry-After'))>0);
    const html=await response.text();
    assert.ok(html.includes('&lt;script&gt;alert(1)&lt;/script&gt;')); assert.ok(!html.includes('<script>alert(1)</script>'));
    assert.ok(html.includes('data-asl-window='));
    assert.equal((await gate.maintenanceResponse(new Request('https://test.pages.dev/deep', {method:'HEAD'}))).body,null);
    const api=await gate.maintenanceResponse(new Request('https://test.pages.dev/api/update',{method:'POST',body:'value'}));
    assert.equal(api.status,503); assert.equal((await api.json()).maintenance,true);
    assert.equal(await gate.maintenanceResponse(new Request('https://test.pages.dev/assets/app.js')),null);
    const status=await gate.maintenanceResponse(new Request('https://test.pages.dev/__asl/maintenance'));
    assert.equal(status.status,200); const body=await status.json(); assert.equal(typeof body.serverNow,'number');
    assert.ok(requested.includes('site_id=eq.auroraomnis')); assert.equal(calls,1);
    assert.equal(gate.isExempt('/administrator'),false);
    assert.equal(gate.isExempt('/admin'),false);
    const script=await gate.maintenanceResponse(new Request('https://test.pages.dev/__asl/maintenance-client.js'));
    assert.equal(script.status,200); assert.ok((await script.text()).includes('setInterval(poll, 10000)'));
  } finally {global.fetch=original;}
});
test('disabled and expired schedules serve normally; configuration outage fails open and status reports failure', async () => {
  const original = global.fetch;
  try {
    for (const config of [row({maintenance_enabled:false}),row({maintenance_end:new Date(Date.now()-1).toISOString()})]) {
      global.fetch=async()=>Response.json([config]); const gate=await load();
      assert.equal(await gate.maintenanceResponse(new Request('https://test.pages.dev/nested')),null);
    }
    global.fetch=async()=>new Response('unavailable',{status:503});const gate=await load();
    assert.equal(await gate.maintenanceResponse(new Request('https://test.pages.dev/nested')),null);
    assert.equal((await gate.maintenanceResponse(new Request('https://test.pages.dev/__asl/maintenance'))).status,503);
  } finally {global.fetch=original;}
});
