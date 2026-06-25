import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'

import App from './App.vue'
import router from './router'
import { useAuthStore } from '@/stores/auth'
import './styles/global.css'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.use(router)
app.use(ElementPlus, { locale: zhCn })

// 页面刷新时从 localStorage 恢复用户信息
const authStore = useAuthStore()
if (authStore.accessToken) {
  authStore.fetchUser()
} else {
  authStore.initialized = true
}

app.mount('#app')
