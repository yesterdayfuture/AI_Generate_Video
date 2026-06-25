<template>
  <div class="login-container">
    <div class="ambient-orb orb-a"></div>
    <div class="ambient-orb orb-b"></div>
    <div class="ambient-orb orb-c"></div>

    <div class="login-card">
      <div class="brand-mark">
        <div class="brand-glyph">AI</div>
        <div class="brand-text">
          <strong>AI Content Studio</strong>
          <span>Creative Intelligence Hub</span>
        </div>
      </div>
      <h1 class="login-title">创建账户</h1>
      <p class="login-subtitle">开启 AI 内容创作之旅，加入沉浸式工作台</p>
      <el-form ref="formRef" :model="form" :rules="rules" @submit.prevent="handleRegister">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名" size="large" />
        </el-form-item>
        <el-form-item prop="email">
          <el-input v-model="form.email" placeholder="邮箱" size="large" />
        </el-form-item>
        <el-form-item prop="nickname">
          <el-input v-model="form.nickname" placeholder="昵称（可选）" size="large" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码（至少6位）" size="large" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" native-type="submit" :loading="loading" size="large" class="submit-btn">
            注 册
          </el-button>
        </el-form-item>
      </el-form>
      <div class="login-footer">
        <span>已有账户？</span>
        <router-link to="/login">立即登录</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()
const loading = ref(false)

const form = reactive({ username: '', email: '', password: '', nickname: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  email: [{ required: true, message: '请输入邮箱', trigger: 'blur' }, { type: 'email', message: '邮箱格式不正确' }],
  password: [{ required: true, min: 6, message: '密码至少6位', trigger: 'blur' }],
}

async function handleRegister() {
  loading.value = true
  try {
    await authStore.register(form.username, form.email, form.password, form.nickname)
    router.push('/home')
  } catch { /* error handled by interceptor */ }
  finally { loading.value = false }
}
</script>

<style scoped>
.login-container {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background:
    radial-gradient(circle at 14% 18%, rgba(124, 92, 255, 0.28), transparent 30%),
    radial-gradient(circle at 88% 8%, rgba(32, 227, 255, 0.22), transparent 28%),
    radial-gradient(circle at 74% 92%, rgba(255, 79, 216, 0.14), transparent 34%),
    linear-gradient(135deg, #070914 0%, #0b1024 48%, #090d1d 100%);
}

.ambient-orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.5;
  pointer-events: none;
}
.orb-a {
  width: 360px;
  height: 360px;
  background: radial-gradient(circle, rgba(124, 92, 255, 0.5), transparent 70%);
  top: -120px;
  left: -80px;
  animation: float 12s ease-in-out infinite;
}
.orb-b {
  width: 320px;
  height: 320px;
  background: radial-gradient(circle, rgba(32, 227, 255, 0.45), transparent 70%);
  bottom: -100px;
  right: -60px;
  animation: float 14s ease-in-out infinite reverse;
}
.orb-c {
  width: 240px;
  height: 240px;
  background: radial-gradient(circle, rgba(255, 79, 216, 0.3), transparent 70%);
  top: 40%;
  right: 30%;
  animation: float 16s ease-in-out infinite;
}
@keyframes float {
  0%, 100% { transform: translate(0, 0); }
  50% { transform: translate(40px, -30px); }
}

.login-card {
  position: relative;
  z-index: 1;
  background: rgba(16, 23, 49, 0.72);
  backdrop-filter: blur(24px);
  padding: 44px 40px 36px;
  border-radius: 24px;
  width: 440px;
  border: 1px solid var(--border-color);
  box-shadow: 0 30px 80px rgba(0, 0, 0, 0.5), 0 0 40px rgba(124, 92, 255, 0.12);
}

.brand-mark {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 28px;
}
.brand-glyph {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  font-size: 16px;
  font-weight: 800;
  letter-spacing: 0.05em;
  color: #fff;
  background: linear-gradient(135deg, var(--primary-color), var(--cyan-color));
  box-shadow: 0 0 24px rgba(124, 92, 255, 0.4);
}
.brand-text { display: flex; flex-direction: column; }
.brand-text strong { font-size: 15px; color: var(--text-primary); }
.brand-text span {
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--text-muted);
}

.login-title {
  font-size: 28px;
  font-weight: 700;
  margin: 0 0 8px 0;
  background: linear-gradient(135deg, #ffffff 0%, #aeb9d6 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.login-subtitle {
  color: var(--text-secondary);
  margin: 0 0 28px 0;
  font-size: 14px;
}
.submit-btn {
  width: 100%;
  letter-spacing: 0.2em;
}
.login-footer {
  text-align: center;
  color: var(--text-secondary);
  margin-top: 18px;
  font-size: 13px;
}
.login-footer a {
  color: var(--primary-strong);
  margin-left: 4px;
  text-decoration: none;
}
.login-footer a:hover { text-decoration: underline; }
</style>
