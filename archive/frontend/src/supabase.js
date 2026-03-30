import { createClient } from '@supabase/supabase-js'

// 从环境变量获取配置
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

// 创建 Supabase 客户端
export const supabase = createClient(supabaseUrl, supabaseAnonKey)

// 认证相关
export async function signUp(email, password) {
  const { data, error } = await supabase.auth.signUp({
    email,
    password
  })
  return { data, error }
}

export async function signIn(email, password) {
  const { data, error } = await supabase.auth.signInWithPassword({
    email,
    password
  })
  return { data, error }
}

export async function signOut() {
  const { error } = await supabase.auth.signOut()
  return { error }
}

export async function getCurrentUser() {
  const { data: { user } } = await supabase.auth.getUser()
  return user
}

// 文档相关
export async function fetchDocuments(limit = 20) {
  const { data, error } = await supabase
    .from('documents')
    .select('*')
    .order('fetched_at', { ascending: false })
    .limit(limit)

  return { data, error }
}

export async function fetchDocumentById(id) {
  const { data, error } = await supabase
    .from('documents')
    .select('*')
    .eq('id', id)
    .single()

  return { data, error }
}

// Realtime 订阅
export function subscribeToDocuments(callback) {
  const subscription = supabase
    .channel('documents')
    .on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'documents' },
      (payload) => callback('INSERT', payload.new)
    )
    .on('postgres_changes', { event: 'UPDATE', schema: 'public', table: 'documents' },
      (payload) => callback('UPDATE', payload.new)
    )
    .subscribe()

  return subscription
}

export function subscribeToJobs(callback) {
  const subscription = supabase
    .channel('fetch_jobs')
    .on('postgres_changes', { event: '*', schema: 'public', table: 'fetch_jobs' },
      (payload) => callback(payload.eventType, payload.new)
    )
    .subscribe()

  return subscription
}

// 获取 JWT token (用于 API 调用)
export async function getAccessToken() {
  const { data } = await supabase.auth.getSession()
  return data.session?.access_token
}