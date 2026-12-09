// Cloudflare Pages same-origin API proxy. Backend credentials stay on the backend.
type Context = { request: Request; env: { OMNIS_API_ORIGIN?: string } };

export async function onRequest({ request, env }: Context): Promise<Response> {
  if (!env.OMNIS_API_ORIGIN) return Response.json({ detail: 'Backend origin is not configured.' }, { status: 503 });
  const origin = new URL(env.OMNIS_API_ORIGIN);
  if (origin.protocol !== 'https:' || origin.username || origin.password || origin.search || origin.hash) {
    return Response.json({ detail: 'Backend origin configuration is invalid.' }, { status: 503 });
  }
  const incoming = new URL(request.url);
  const target = new URL(incoming.pathname + incoming.search, origin.origin);
  const headers = new Headers(request.headers);
  headers.delete('host'); headers.delete('content-length');
  let body: ArrayBuffer | undefined;
  if (!['GET', 'HEAD'].includes(request.method)) {
    if (Number(request.headers.get('content-length') || 0) > 1_000_000) return new Response('Request too large', { status: 413 });
    body = await request.arrayBuffer();
    if (body.byteLength > 1_000_000) return new Response('Request too large', { status: 413 });
  }
  const response = await fetch(target, { method: request.method, headers, body, redirect: 'manual' });
  const outgoing = new Response(response.body, response);
  outgoing.headers.set('Cache-Control', 'no-store');
  return outgoing;
}
