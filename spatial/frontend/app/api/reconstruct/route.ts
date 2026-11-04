import { jsonError, spatialApiConfig } from '@/lib/spatial-api';

export async function POST(request: Request) {
  try {
    const form = await request.formData();
    const { url, key } = spatialApiConfig();
    const response = await fetch(`${url}/v1/reconstructions/upload`, { method: 'POST', headers: { 'X-Spatial-Key': key }, body: form });
    return new Response(await response.text(), { status: response.status, headers: { 'content-type': 'application/json' } });
  } catch (reason) {
    return jsonError(reason instanceof Error ? reason.message : 'Could not reach the spatial service.');
  }
}
