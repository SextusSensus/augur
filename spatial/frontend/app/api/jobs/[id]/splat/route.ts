import { jsonError, spatialApiConfig } from '@/lib/spatial-api';

export async function GET(request: Request, context: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await context.params;
    const { url, key } = spatialApiConfig();
    const nativePly = new URL(request.url).searchParams.get('format') === 'ply';
    const artifact = nativePly ? 'scene-splat.ply' : 'scene.splat';
    const response = await fetch(`${url}/v1/reconstructions/${encodeURIComponent(id)}/artifacts/${artifact}`, { headers: { 'X-Spatial-Key': key }, cache: 'no-store', redirect: 'manual' });
    const location = response.headers.get('location');
    if (location && response.status >= 300 && response.status < 400) {
      return new Response(null, { status: 307, headers: { location, 'cache-control': 'private, no-store' } });
    }
    const extension = nativePly ? 'ply' : 'splat';
    return new Response(response.body, { status: response.status, headers: { 'content-type': 'application/octet-stream', 'content-disposition': `inline; filename="${id}.${extension}"` } });
  } catch (reason) {
    return jsonError(reason instanceof Error ? reason.message : 'Could not load the splat.');
  }
}
