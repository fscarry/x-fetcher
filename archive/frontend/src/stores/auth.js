import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import { supabase, signIn, signUp, signOut, getCurrentUser, getAccessToken } from '../supabase'

export const useAuthStore = defineStore('auth', () => {
  // State
  const user = ref(null)
  const loading = ref(false)
  const error = ref(null)

  // Getters
  const isLoggedIn = computed(() => !!user.value)
  const accessToken = computed(() => getAccessToken())

  // Actions
  async function initAuth() {
    const currentUser = await getCurrentUser()
    user.value = currentUser

    // 监听认证状态变化
    supabase.auth.onAuthStateChange((event, session) => {
      user.value = session?.user || null
    })
  }

  async function login(email, password) {
    loading.value = true
    error.value = null

    const { data, error: authError } = await signIn(email, password)

    if (authError) {
      error.value = authError.message
    } else {
      user.value = data.user
    }

    loading.value = false
    return { success: !authError }
  }

  async function register(email, password) {
    loading.value = true
    error.value = null

    const { data, error: authError } = await signUp(email, password)

    if (authError) {
      error.value = authError.message
    } else {
      user.value = data.user
    }

    loading.value = false
    return { success: !authError }
  }

  async function logout() {
    await signOut()
    user.value = null
  }

  return {
    user,
    loading,
    error,
    isLoggedIn,
    accessToken,
    initAuth,
    login,
    register,
    logout
  }
})