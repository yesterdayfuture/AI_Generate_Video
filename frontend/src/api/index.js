import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Token 刷新并发控制
let isRefreshing = false
let pendingRequests = []

// 请求拦截器：自动附加 JWT
api.interceptors.request.use(
  (config) => {
    const authStore = useAuthStore()
    if (authStore.accessToken) {
      config.headers.Authorization = `Bearer ${authStore.accessToken}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

// 响应拦截器：统一错误处理 & Token 刷新（防止并发刷新）
api.interceptors.response.use(
  (response) => response.data,
  async (error) => {
    const authStore = useAuthStore()
    const originalRequest = error.config

    if (error.response?.status === 401 && !originalRequest._retry && authStore.refreshToken) {
      // 如果正在刷新，排队等待
      if (isRefreshing) {
        return new Promise((resolve) => {
          pendingRequests.push((newToken) => {
            originalRequest.headers.Authorization = `Bearer ${newToken}`
            resolve(api.request(originalRequest))
          })
        })
      }

      originalRequest._retry = true
      isRefreshing = true

      try {
        const data = await axios.post('/api/v1/auth/refresh', {
          refresh_token: authStore.refreshToken,
        })
        authStore.setTokens(data.access_token, data.refresh_token)

        // 重放排队请求
        const token = data.access_token
        pendingRequests.forEach((cb) => cb(token))
        pendingRequests = []

        // 重试原请求
        originalRequest.headers.Authorization = `Bearer ${token}`
        return api.request(originalRequest)
      } catch {
        pendingRequests = []
        authStore.logout()
        window.location.href = '/login'
        return Promise.reject(error)
      } finally {
        isRefreshing = false
      }
    }

    const msg = error.response?.data?.detail || '请求失败'
    ElMessage.error(msg)
    return Promise.reject(error)
  },
)

export default api
