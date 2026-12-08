export function validate(env) {
  for (const name of ['NEXT_PUBLIC_API_BASE_URL','NEXT_PUBLIC_SUPABASE_URL']) {
    const url = new URL(env[name]);
    if (url.username || url.password || url.search || url.hash || !(url.protocol === 'https:' || (name === 'NEXT_PUBLIC_API_BASE_URL' && url.protocol === 'http:' && ['localhost','127.0.0.1'].includes(url.hostname)))) throw Error('Invalid public URL');
    if (name === 'NEXT_PUBLIC_API_BASE_URL' && !url.pathname.replace(/\/$/,'').endsWith('/api/v1')) throw Error('Invalid API base path');
  }
  const key = env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || '';
  if (key.startsWith('sb_publishable_') && key.length > 15) return;
  // Legacy anonymous JWT only; reject service-role and secret keys.
  const parts = key.split('.');
  if (parts.length !== 3 || JSON.parse(Buffer.from(parts[1],'base64url').toString()).role !== 'anon') throw Error('Public key required');
}
try { validate(process.env); } catch { console.error('Invalid public deployment settings'); process.exitCode=1; }
