import { jsonError, spatialApiConfig } from '@/lib/spatial-api';

export async function POST(request: Request, context: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await context.params;
    const payload = await request.text();
    const { url, key } = spatialApiConfig();
    const response = await fetch(`${url}/v1/reconstructions/${encodeURIComponent(id)}/cinematics`, {
      method: 'POST',
      headers: { 'X-Spatial-Key': key, 'content-type': 'application/json' },
      body: payload,
    });
    return new Response(await response.text(), { status: response.status, headers: { 'content-type': 'application/json' } });
  } catch (reason) {
    return jsonError(reason instanceof Error ? reason.message : 'Could not start the directed cinematic.');
  }
}
