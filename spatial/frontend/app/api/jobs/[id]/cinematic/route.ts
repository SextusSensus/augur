import { jsonError, spatialApiConfig } from '@/lib/spatial-api';

export async function GET(_request: Request, context: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await context.params;
    const { url, key } = spatialApiConfig();
    const range = _request.headers.get('range');
    const response = await fetch(`${url}/v1/reconstructions/${encodeURIComponent(id)}/artifacts/cinematic.mp4`, { headers: { 'X-Spatial-Key': key, ...(range ? { range } : {}) }, cache: 'no-store' });
    const headers = new Headers();
    for (const name of ['content-type', 'content-length', 'content-range', 'accept-ranges']) { const value = response.headers.get(name); if (value) headers.set(name, value); }
    headers.set('content-disposition', `inline; filename="${id}-cinematic.mp4"`);
    return new Response(response.body, { status: response.status, headers });
  } catch (reason) {
    return jsonError(reason instanceof Error ? reason.message : 'Could not load the cinematic render.');
  }
}
