import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/api'
import router from '@/router'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const accessToken = ref(localStorage.getItem('accessToken') || '')
  const refreshToken = ref(localStorage.getItem('refreshToken') || '')
  const initialized = ref(false)  // 标记是否已完成初始化

  const isLoggedIn = computed(() => !!accessToken.value)
  const isAdmin = computed(() => user.value?.role === 'admin')

  function setTokens(access, refresh) {
    accessToken.value = access
    refreshToken.value = refresh
    localStorage.setItem('accessToken', access)
    localStorage.setItem('refreshToken', refresh)
  }

  function clearTokens() {
    accessToken.value = ''
    refreshToken.value = ''
    localStorage.removeItem('accessToken')
    localStorage.removeItem('refreshToken')
  }

  async function login(usernameOrEmail, password) {
    const data = await api.post('/auth/login', { username_or_email: usernameOrEmail, password })
    setTokens(data.access_token, data.refresh_token)
    await fetchUser()
    return data
  }

  async function register(username, email, password, nickname) {
    const data = await api.post('/auth/register', { username, email, password, nickname })
    setTokens(data.access_token, data.refresh_token)
    await fetchUser()
    return data
  }

  async function fetchUser() {
    try {
      user.value = await api.get('/users/me')
    } catch {
      clearTokens()
    } finally {
      initialized.value = true
    }
  }

  function logout() {
    clearTokens()
    user.value = null
    router.push('/login')
  }

  return {
    user, accessToken, refreshToken, initialized,
    isLoggedIn, isAdmin,
    login, register, fetchUser, logout, setTokens, clearTokens,
  }
})
