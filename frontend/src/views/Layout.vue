<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">AI</div>
        <div>
          <div class="logo">AI Content Studio</div>
          <div class="brand-subtitle">Creative Intelligence Hub</div>
        </div>
      </div>
      <nav class="nav">
        <router-link to="/home" class="nav-item">
          <span class="nav-icon">🏠</span> 首页
        </router-link>
        <router-link to="/scripts" class="nav-item">
          <span class="nav-icon">📝</span> 脚本创作
        </router-link>
        <router-link to="/generation" class="nav-item">
          <span class="nav-icon">🎨</span> 内容生成
        </router-link>
        <router-link to="/tasks" class="nav-item">
          <span class="nav-icon">📋</span> 任务中心
        </router-link>
        <router-link to="/workflows" class="nav-item">
          <span class="nav-icon">🔀</span> 工作流
        </router-link>
        <router-link to="/workflow-runs" class="nav-item">
          <span class="nav-icon">📊</span> 执行结果
        </router-link>
        <router-link to="/prompts" class="nav-item">
          <span class="nav-icon">💬</span> 提示词管理
        </router-link>
        <router-link to="/models-info" class="nav-item">
          <span class="nav-icon">🧠</span> 大模型信息
        </router-link>
        <router-link v-if="authStore.isAdmin" to="/admin" class="nav-item">
          <span class="nav-icon">⚙️</span> 管理后台
        </router-link>
      </nav>
      <div class="sidebar-footer">
        <router-link to="/profile" class="user-info">
          <span class="avatar">{{ userInitial }}</span>
          <span>
            <strong>{{ authStore.user?.nickname || authStore.user?.username || '未登录' }}</strong>
            <small>{{ authStore.isAdmin ? 'Administrator' : 'Creator' }}</small>
          </span>
        </router-link>
        <button class="logout-btn" @click="authStore.logout()">退出</button>
      </div>
    </aside>
    <main class="main-content">
      <div class="topbar">
        <div>
          <span class="status-dot"></span>
          AI 创作工作台已就绪
        </div>
        <div class="topbar-meta">Neural Render Console</div>
      </div>
      <slot />
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useAuthStore } from '@/stores/auth'
const authStore = useAuthStore()
const userInitial = computed(() => (authStore.user?.nickname || authStore.user?.username || 'U').slice(0, 1).toUpperCase())
</script>

<style scoped>
.layout {
  display: flex;
  min-height: 100vh;
}
.sidebar {
  width: 272px;
  background:
    linear-gradient(180deg, rgba(13, 18, 40, 0.94), rgba(8, 12, 29, 0.74)),
    radial-gradient(circle at top, rgba(32, 227, 255, 0.16), transparent 42%);
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  position: fixed;
  top: 16px;
  left: 16px;
  bottom: 16px;
  z-index: 100;
  border-radius: 28px;
  box-shadow: var(--shadow-glow);
  overflow: hidden;
  backdrop-filter: blur(26px);
}
.sidebar::before {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(145deg, rgba(255, 255, 255, 0.08), transparent 34%, rgba(32, 227, 255, 0.06));
  pointer-events: none;
}
.brand {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 24px 20px 18px;
}
.brand-mark {
  width: 44px;
  height: 44px;
  display: grid;
  place-items: center;
  border-radius: 15px;
  background: linear-gradient(135deg, var(--primary-color), var(--cyan-color));
  color: #fff;
  font-weight: 900;
  box-shadow: 0 0 24px rgba(32, 227, 255, 0.36);
}
.logo {
  font-size: 17px;
  font-weight: 800;
  letter-spacing: 0.2px;
  background: linear-gradient(135deg, #fff, var(--cyan-color));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.brand-subtitle {
  color: var(--text-muted);
  font-size: 11px;
  margin-top: 2px;
  letter-spacing: 0.8px;
  text-transform: uppercase;
}
.nav {
  position: relative;
  flex: 1;
  padding: 8px 12px;
}
.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 13px 16px;
  border-radius: 16px;
  color: var(--text-secondary);
  text-decoration: none;
  margin-bottom: 6px;
  transition: all 0.22s ease;
  border: 1px solid transparent;
}
.nav-icon {
  width: 24px;
  text-align: center;
  filter: drop-shadow(0 0 8px rgba(32, 227, 255, 0.18));
}
.nav-item:hover,
.nav-item.router-link-active {
  background: linear-gradient(135deg, rgba(124, 92, 255, 0.2), rgba(32, 227, 255, 0.1));
  border-color: rgba(32, 227, 255, 0.24);
  color: var(--text-primary);
  transform: translateX(4px);
}
.nav-item.router-link-active::after {
  content: '';
  position: absolute;
  right: 12px;
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: var(--cyan-color);
  box-shadow: 0 0 16px var(--cyan-color);
}
.sidebar-footer {
  position: relative;
  padding: 16px;
  border-top: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  gap: 10px;
}
.user-info {
  min-width: 0;
  flex: 1;
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 13px;
}
.user-info strong,
.user-info small {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.user-info strong {
  color: var(--text-primary);
  font-size: 13px;
}
.user-info small {
  color: var(--text-muted);
  font-size: 11px;
  margin-top: 2px;
}
.avatar {
  flex: 0 0 auto;
  width: 34px;
  height: 34px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  background: rgba(32, 227, 255, 0.12);
  border: 1px solid rgba(32, 227, 255, 0.26);
  color: var(--cyan-color);
  font-weight: 800;
}
.logout-btn {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid var(--border-color);
  color: var(--text-secondary);
  padding: 8px 12px;
  border-radius: 12px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.2s;
}
.logout-btn:hover {
  background: rgba(255, 95, 122, 0.15);
  border-color: var(--danger-color);
  color: var(--danger-color);
}
.main-content {
  flex: 1;
  margin-left: 304px;
  padding: 28px 34px 40px;
  min-width: 0;
}
.topbar {
  min-height: 52px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 22px;
  padding: 0 18px;
  border: 1px solid var(--border-color);
  border-radius: 18px;
  color: var(--text-secondary);
  background: rgba(11, 16, 36, 0.52);
  backdrop-filter: blur(18px);
}
.status-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 999px;
  margin-right: 8px;
  background: var(--success-color);
  box-shadow: 0 0 18px var(--success-color);
}
.topbar-meta {
  color: var(--text-muted);
  font-size: 12px;
  letter-spacing: 1px;
  text-transform: uppercase;
}
@media (max-width: 900px) {
  .sidebar {
    width: 220px;
    left: 10px;
    top: 10px;
    bottom: 10px;
  }
  .main-content {
    margin-left: 240px;
    padding: 20px;
  }
}
</style>
