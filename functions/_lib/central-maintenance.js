// Shared Aurora maintenance gate. Only the public, read-only Supabase key is used here.
const SITE = {"id":"auroraomnis","name":"Aurora Omnis"};
const DATABASE = "https://waujbdlhjmsxlckqlktn.supabase.co";
const PUBLIC_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6IndhdWpiZGxoam1zeGxja3Fsa3RuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODkxMTYzMDEsImV4cCI6MjEwNDY5MjMwMX0.3SnUwn-6apNMiRZlMws4_VXGw3Ay6ZN2n1b23z3QAt4";
const STATUS_PATH = '/__asl/maintenance';
const CLIENT_PATH = '/__asl/maintenance-client.js';
const CACHE_MS = 10000;
let cached = null;
let fetchedAt = 0;
let pending;

export function isExempt(path) {
  if (SITE.id !== 'aurorasoftwarelabs') return false;
  return ['/admin', '/auth', '/_server'].some(p => path === p || path.startsWith(p + '/'));
}

export function activeWindow(row, now = Date.now()) {
  const start = Date.parse(row?.maintenance_start);
  const end = Date.parse(row?.maintenance_end);
  return row?.maintenance_enabled === true && Number.isFinite(start) && Number.isFinite(end)
    && end > start && now >= start && now < end;
}

async function readSchedule() {
  if (Date.now() - fetchedAt < CACHE_MS) return cached;
  if (!pending) {
    pending = (async () => {
      try {
        const url = `${DATABASE}/rest/v1/site_maintenance?site_id=eq.${encodeURIComponent(SITE.id)}&select=maintenance_enabled,maintenance_start,maintenance_end,maintenance_message`;
        const response = await fetch(url, { headers: { apikey: PUBLIC_KEY, Authorization: `Bearer ${PUBLIC_KEY}` }, signal: AbortSignal.timeout(2000), cache: 'no-store' });
        if (!response.ok) throw new Error(`Maintenance configuration: ${response.status}`);
        const rows = await response.json();
        if (!Array.isArray(rows) || rows.length !== 1) throw new Error('Maintenance configuration missing');
        cached = rows[0];
        fetchedAt = Date.now();
        return cached;
      } catch (error) {
        console.warn('Maintenance configuration unavailable', error instanceof Error ? error.message : 'unknown error');
        // A short outage keeps the last known window; with no state, normal service continues.
        return Date.now() - fetchedAt < 60000 ? cached : null;
      } finally { pending = undefined; }
    })();
  }
  return pending;
}

export function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
}

// Browser script is a literal so bundlers cannot introduce external helpers.
const CLIENT_SOURCE = "(function maintenanceClient() {\n  if (window.__aslMaintenanceLoaded) return;\n  window.__aslMaintenanceLoaded = true;\n  let row = null, offset = 0, panel = null, hidden = [], busy = false;\n  try { row = JSON.parse(document.documentElement.dataset.aslWindow || 'null'); if (row) offset = row.serverNow - Date.now(); } catch { /* Normal pages have no bootstrap state. */ }\n  const serverPage = document.documentElement.dataset.aslMaintenance === 'true';\n  function exempt() {\n    return document.documentElement.dataset.aslMaintenanceAdmin === 'true'\n      && ['/admin', '/auth', '/_server'].some(p => location.pathname === p || location.pathname.startsWith(p + '/'));\n  }\n  function clearPanel() {\n    if (!panel) return;\n    panel.remove(); panel = null;\n    hidden.forEach(([node, inert]) => { if (node.isConnected) node.inert = inert; }); hidden = [];\n  }\n  function tick() {\n    if (!row) return;\n    const now = Date.now() + offset;\n    const start = Date.parse(row.maintenance_start), end = Date.parse(row.maintenance_end);\n    const active = row.maintenance_enabled === true && end > start && now >= start && now < end;\n    if (!active || exempt()) {\n      clearPanel();\n      if (serverPage) location.reload();\n      return;\n    }\n    if (!panel) {\n      panel = document.createElement('div');\n      panel.style.cssText = 'position:fixed;inset:0;z-index:2147483647;background:#0b1220;color:#eef5ff;overflow:auto;';\n      const shadow = panel.attachShadow({ mode: 'open' });\n      shadow.innerHTML = '<style>:host{font:16px/1.6 system-ui,sans-serif}main{box-sizing:border-box;max-width:720px;margin:10vh auto;padding:36px}small{color:#7de2d1;text-transform:uppercase;letter-spacing:.12em}h1{font-size:clamp(32px,6vw,48px);line-height:1.2}p{white-space:pre-wrap;color:#cbd5e1}button{border:1px solid #7de2d1;color:#eef5ff;background:transparent;border-radius:24px;padding:12px 20px;cursor:pointer}button:focus-visible{outline:3px solid #7de2d1}</style><main role=\"dialog\" aria-modal=\"true\" aria-labelledby=\"title\"><small>Scheduled maintenance</small><h1 id=\"title\"></h1><p id=\"message\"></p><p id=\"end\"></p><p>The website will return automatically when maintenance ends.</p><button type=\"button\">Check again</button></main>';\n      shadow.querySelector('button').addEventListener('click', poll);\n      hidden = Array.from(document.body.children).filter(n => n instanceof HTMLElement).map(n => [n, n.inert]);\n      hidden.forEach(([node]) => { node.inert = true; });\n      document.body.appendChild(panel);\n      shadow.querySelector('button').focus();\n    }\n    panel.shadowRoot.getElementById('title').textContent = row.siteName + ' will be right back';\n    panel.shadowRoot.getElementById('message').textContent = row.maintenance_message || 'We are performing scheduled maintenance.';\n    panel.shadowRoot.getElementById('end').textContent = 'Expected back: ' + new Date(end).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }) + ' IST';\n  }\n  async function poll() {\n    if (busy) return;\n    busy = true;\n    try {\n      const response = await fetch('/__asl/maintenance', { cache: 'no-store' });\n      if (!response.ok) return;\n      const state = await response.json();\n      if (!state || typeof state.serverNow !== 'number') return;\n      row = state;\n      offset = state.serverNow - Date.now();\n      tick();\n    } catch { /* Keep the known window and end it locally if the network is unavailable. */ }\n    finally { busy = false; }\n  }\n  tick();\n  poll();\n  setInterval(poll, 10000);\n  setInterval(tick, 1000);\n  addEventListener('focus', poll);\n  document.addEventListener('visibilitychange', () => { if (!document.hidden) poll(); });\n})();";

export async function maintenanceResponse(request) {
  const path = new URL(request.url).pathname;
  const headers = { 'Cache-Control': 'no-store, max-age=0', 'X-Content-Type-Options': 'nosniff' };
  if (path === CLIENT_PATH) return new Response(CLIENT_SOURCE, { headers: { ...headers, 'Content-Type': 'application/javascript; charset=utf-8' } });
  if (isExempt(path)) return null;
  // Assets remain available to the admin and to existing open pages. API calls are gated.
  if (path !== STATUS_PATH && !path.startsWith('/api/') && /\.(?:js|css|map|png|jpe?g|gif|svg|ico|webp|woff2?|ttf|webmanifest|pdf|apk|mp3|mp4)$/i.test(path)) return null;
  const row = await readSchedule();
  if (path === STATUS_PATH) {
    return Response.json(row ? { ...row, siteName: SITE.name, serverNow: Date.now() } : { unavailable: true }, { status: row ? 200 : 503, headers });
  }
  if (!activeWindow(row)) {
    // Old bookmarks should not render obsolete hard-coded downtime pages.
    if (['rentlogpro', 'cropguard'].includes(SITE.id) && /^\/maintenance(?:\.html)?\/?$/.test(path)) {
      return new Response(null, { status: 302, headers: { ...headers, Location: '/' } });
    }
    return null;
  }
  const retryAfter = Math.max(1, Math.ceil((Date.parse(row.maintenance_end) - Date.now()) / 1000));
  const common = { ...headers, 'Retry-After': String(retryAfter), 'X-ASL-Maintenance': 'true', 'X-Robots-Tag': 'noindex' };
  if (path.startsWith('/api/') || !['GET', 'HEAD'].includes(request.method) || (request.headers.get('Accept') || '').includes('application/json')) {
    return new Response(request.method === 'HEAD' ? null : JSON.stringify({ maintenance: true, message: row.maintenance_message, endsAt: row.maintenance_end }), { status: 503, headers: { ...common, 'Content-Type': 'application/json' } });
  }
  const html = `<!doctype html><html lang="en" data-asl-maintenance="true" data-asl-window="${escapeHtml(JSON.stringify({ ...row, siteName: SITE.name, serverNow: Date.now() }))}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Maintenance — ${escapeHtml(SITE.name)}</title><meta name="robots" content="noindex"><script defer src="${CLIENT_PATH}"></script><style>body{margin:0;background:#0b1220;color:#eef5ff;font:18px/1.7 system-ui}main{max-width:680px;margin:12vh auto;padding:32px}p{white-space:pre-wrap}a{color:#7de2d1}</style></head><body><main><p>Scheduled maintenance</p><h1>${escapeHtml(SITE.name)} will be right back</h1><p>${escapeHtml(row.maintenance_message)}</p><p>Expected back: ${escapeHtml(new Date(row.maintenance_end).toLocaleString('en-IN', {timeZone:'Asia/Kolkata'}))} IST</p><p>This page returns automatically when maintenance ends.</p><a href="">Check again</a></main></body></html>`;
  return new Response(request.method === 'HEAD' ? null : html, { status: 503, headers: { ...common, 'Content-Type': 'text/html; charset=utf-8', 'Content-Security-Policy': "default-src 'none'; script-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'" } });
}

export function decorateMaintenanceHtml(response) {
  if (!response.headers.get('Content-Type')?.includes('text/html')) return response;
  // Inject on every HTML page, including static deep links; SPA navigation keeps the same poller.
  const rewritten = new HTMLRewriter().on('head', { element(element) {
    element.append(`<script defer src="${CLIENT_PATH}"></script>`, { html: true });
  }}).on('html', { element(element) {
    if (SITE.id === 'aurorasoftwarelabs') element.setAttribute('data-asl-maintenance-admin', 'true');
  }}).transform(response);
  const result = new Response(rewritten.body, rewritten);
  result.headers.set('Cache-Control', 'no-store');
  result.headers.delete('Content-Length');
  result.headers.delete('ETag');
  return result;
}
