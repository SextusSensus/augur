export function spatialApiConfig() {
  const url = process.env.SPATIAL_API_URL?.replace(/\/$/, '');
  const key = process.env.SPATIAL_API_KEY;
  if (!url || !key) throw new Error('Spatial API is not configured for this environment.');
  return { url, key };
}

export function jsonError(message: string, status = 502) {
  return Response.json({ detail: message }, { status });
}
