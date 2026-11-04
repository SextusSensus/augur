import { jsonError, spatialApiConfig } from '@/lib/spatial-api';

export async function GET(_request: Request, context: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await context.params;
    const { url, key } = spatialApiConfig();
    const response = await fetch(`${url}/v1/reconstructions/${encodeURIComponent(id)}/artifacts/scene.ply`, { headers: { 'X-Spatial-Key': key }, cache: 'no-store' });
    return new Response(response.body, { status: response.status, headers: { 'content-type': response.headers.get('content-type') || 'application/octet-stream' } });
  } catch (reason) {
    return jsonError(reason instanceof Error ? reason.message : 'Could not reach the spatial service.');
  }
}
