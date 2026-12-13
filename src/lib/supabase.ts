import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.PUBLIC_SUPABASE_URL?.trim() ?? '';
const anonKey = import.meta.env.PUBLIC_SUPABASE_ANON_KEY?.trim() ?? '';

export const hasSupabaseConfig = Boolean(url && anonKey);
export const supabase = hasSupabaseConfig ? createClient(url, anonKey) : null;
