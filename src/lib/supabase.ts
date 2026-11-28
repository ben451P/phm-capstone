import { createClient } from '@supabase/supabase-js'
const url = import.meta.env.SUPABASE_ENDPOINT
const key = import.meta.env.SUPABASE_PUBLIC_KEY
export const supabase = url && key ? createClient(url, key, {
  auth: { flowType: 'pkce', detectSessionInUrl: true, persistSession: true, autoRefreshToken: true },
}) : null
export async function rpc<T>(name: string, args = {}): Promise<T> {
  if (!supabase) throw new Error('Configure Supabase to use live data.')
  const { data, error } = await supabase.rpc(name, args)
  if (error) throw new Error(error.message)
  return data as T
}
