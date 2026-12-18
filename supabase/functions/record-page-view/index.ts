import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const allowedPages = new Set(['/', '/credits/', '/dice/', '/community/', '/en/', '/tr/']);
const allowedOrigins = new Set([
  'https://serhatbirben-oss.github.io',
  'http://localhost:4321',
]);

function corsHeaders(origin: string | null) {
  const allowed = origin && (allowedOrigins.has(origin) || origin.endsWith('.e2b.app'));
  return {
    'Access-Control-Allow-Origin': allowed ? origin : 'https://serhatbirben-oss.github.io',
    'Access-Control-Allow-Headers': 'apikey, content-type',
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Vary': 'Origin',
  };
}

function json(body: Record<string, unknown>, status: number, origin: string | null) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...corsHeaders(origin), 'Content-Type': 'application/json' },
  });
}

Deno.serve(async (request) => {
  const origin = request.headers.get('origin');
  if (request.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders(origin) });
  }
  if (request.method !== 'POST') return json({ error: 'Method not allowed' }, 405, origin);

  const validOrigin = origin && (allowedOrigins.has(origin) || origin.endsWith('.e2b.app'));
  if (!validOrigin) return json({ error: 'Origin not allowed' }, 403, origin);

  const anonKey = Deno.env.get('SUPABASE_ANON_KEY');
  const apiKey = request.headers.get('apikey');
  if (!anonKey || apiKey !== anonKey) return json({ error: 'Unauthorized' }, 401, origin);

  let payload: { path?: unknown; language?: unknown };
  try {
    payload = await request.json();
  } catch {
    return json({ error: 'Invalid JSON' }, 400, origin);
  }

  const path = typeof payload.path === 'string' ? payload.path : '';
  const language = typeof payload.language === 'string' ? payload.language : '';
  if (!allowedPages.has(path) || !['tr', 'en'].includes(language)) {
    return json({ error: 'Unsupported page or language' }, 400, origin);
  }

  const supabaseUrl = Deno.env.get('SUPABASE_URL');
  const serviceRoleKey = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');
  if (!supabaseUrl || !serviceRoleKey) return json({ error: 'Server is not configured' }, 503, origin);

  const supabase = createClient(supabaseUrl, serviceRoleKey, {
    auth: { autoRefreshToken: false, persistSession: false },
  });
  const { error } = await supabase.rpc('record_site_visit', {
    p_page_path: path,
    p_site_language: language,
  });

  if (error) {
    console.error('Could not record aggregate page view:', error.message);
    return json({ error: 'Could not record visit' }, 500, origin);
  }
  return json({ recorded: true }, 202, origin);
});
