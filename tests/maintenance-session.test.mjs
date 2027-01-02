import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
const source = await fs.readFile(new URL('../functions/_lib/central-maintenance.js', import.meta.url), 'utf8');
let serial=0;
const load = () => import('data:text/javascript;base64,'+Buffer.from(source+'\n// session test '+serial++).toString('base64'));
const row = () => ({ maintenance_enabled:true,maintenance_start:new Date(Date.now()-60000).toISOString(),maintenance_end:null,maintenance_message:'Maintenance',maintenance_session:'session-one' });

test('open-ended windows gate navigation and APIs with a finite Retry-After', async () => {
  const original=global.fetch;
  global.fetch=async (url)=>Response.json(String(url).includes('maintenance_updates')?[]:[row()]);
  try {
    const gate=await load();
    assert.equal(gate.activeWindow(row()),true);
    assert.equal(gate.activeWindow({...row(),maintenance_start:'invalid'}),false);
    for(const path of ['/deep/route','/api/update']) {
      const response=await gate.maintenanceResponse(new Request('https://site.test'+path));
      assert.equal(response.status,503); assert.equal(response.headers.get('Retry-After'),'60');
    }
    const html=await (await gate.maintenanceResponse(new Request('https://site.test/'))).text();
    assert.match(html,/Until further notice/); assert.match(html,/wa.me\/919892758104\?text=/); assert.match(html,/whatsapp.com\/channel\/0029VbCfCra0LKZL0QHD1I2D/);
  } finally {global.fetch=original;}
});
test('feed is scoped by site and session, escaped in HTML and absent after cached expiry', async () => {
  const original=global.fetch, realNow=Date.now;
  const now=realNow(), config={...row(),maintenance_end:new Date(now+2000).toISOString()}; let requested='';
  global.fetch=async(url)=>{if(String(url).includes('maintenance_updates')) {requested=String(url);return Response.json([{id:'one',message:'<img src=x onerror=alert(1)>',created_at:new Date(now).toISOString()}]);} return Response.json([config]);};
  try {
    const gate=await load();
    const html=await (await gate.maintenanceResponse(new Request('https://site.test/'))).text();
    assert.match(requested,/session_id=eq.session-one/); assert.match(requested,/site_id=eq.auroraomnis/);
    assert.match(html,/&lt;img src=x onerror=alert\(1\)&gt;/); assert.ok(!html.includes('<img src=x'));
    Date.now=()=>now+3000;
    const status=await (await gate.maintenanceResponse(new Request('https://site.test/__asl/maintenance'))).json();
    assert.deepEqual(status.updates,[]);
  } finally {global.fetch=original;Date.now=realNow;}
});
test('feed failure preserves maintenance enforcement and reports unavailable', async()=>{
  const original=global.fetch;
  global.fetch=async url=>String(url).includes('maintenance_updates')?new Response('Unavailable',{status:503}):Response.json([row()]);
  try {const gate=await load();const response=await gate.maintenanceResponse(new Request('https://site.test/')); assert.equal(response.status,503); assert.match(await response.text(),/temporarily unavailable/);}finally{global.fetch=original;}
});
