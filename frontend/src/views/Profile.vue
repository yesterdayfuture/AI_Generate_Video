<template>
  <Layout>
    <div class="profile-page">
      <section class="profile-hero">
        <div class="hero-copy">
          <div class="eyebrow">Account / Profile Center</div>
          <h2 class="page-title">个人中心</h2>
          <p class="page-desc">管理您的账户信息、个人资料与会话状态。</p>
        </div>
        <div class="hero-avatar">
          <div class="avatar-ring">
            <span class="avatar-text">{{ (authStore.user?.nickname || authStore.user?.username || 'U').slice(0, 1).toUpperCase() }}</span>
          </div>
          <div class="avatar-meta">
            <strong>{{ authStore.user?.nickname || authStore.user?.username || '未登录' }}</strong>
            <span>{{ authStore.isAdmin ? 'Administrator' : 'Creator' }}</span>
          </div>
        </div>
      </section>

      <div class="profile-grid" v-if="authStore.user">
        <el-card class="profile-card info-card" shadow="never">
          <div class="card-head">
            <span class="card-dot"></span>
            <h3>账户信息</h3>
          </div>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="用户名">{{ authStore.user.username }}</el-descriptions-item>
            <el-descriptions-item label="邮箱">{{ authStore.user.email }}</el-descriptions-item>
            <el-descriptions-item label="昵称">{{ authStore.user.nickname || '-' }}</el-descriptions-item>
            <el-descriptions-item label="角色">
              <el-tag :type="authStore.isAdmin ? 'warning' : ''" effect="dark" round>
                {{ authStore.user.role === 'admin' ? '管理员' : '普通用户' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="注册时间">{{ formatDate(authStore.user.created_at) }}</el-descriptions-item>
          </el-descriptions>
          <div class="profile-actions">
            <el-button type="primary" @click="openEdit">编辑资料</el-button>
            <el-button type="danger" plain @click="handleLogout">退出登录</el-button>
          </div>
        </el-card>

        <el-card class="profile-card stats-card" shadow="never">
          <div class="card-head">
            <span class="card-dot accent"></span>
            <h3>账户概览</h3>
          </div>
          <div class="stats-list">
            <div class="stat-row">
              <span class="stat-key">用户ID</span>
              <strong class="stat-val">{{ authStore.user.id }}</strong>
            </div>
            <div class="stat-row">
              <span class="stat-key">账户状态</span>
              <strong class="stat-val online">
                <span class="live-dot"></span> Active
              </strong>
            </div>
            <div class="stat-row">
              <span class="stat-key">访问权限</span>
              <strong class="stat-val">{{ authStore.isAdmin ? '全平台管理' : '个人创作' }}</strong>
            </div>
            <div class="stat-row">
              <span class="stat-key">会话令牌</span>
              <strong class="stat-val mono">JWT · 已签发</strong>
            </div>
          </div>
        </el-card>
      </div>

      <el-dialog v-model="showEdit" title="编辑个人资料" width="450px">
        <el-form :model="editForm" label-position="top">
          <el-form-item label="昵称">
            <el-input v-model="editForm.nickname" placeholder="请输入新昵称" />
          </el-form-item>
          <el-form-item label="头像URL">
            <el-input v-model="editForm.avatar_url" placeholder="请输入头像图片链接（可选）" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showEdit = false">取消</el-button>
          <el-button type="primary" @click="updateProfile" :loading="saving">保存</el-button>
        </template>
      </el-dialog>
    </div>
  </Layout>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'
import Layout from './Layout.vue'

const authStore = useAuthStore()
const showEdit = ref(false)
const saving = ref(false)
const editForm = reactive({ nickname: '', avatar_url: '' })

function formatDate(d) { return new Date(d).toLocaleString('zh-CN') }

function openEdit() {
  editForm.nickname = authStore.user?.nickname || ''
  editForm.avatar_url = authStore.user?.avatar_url || ''
  showEdit.value = true
}

async function updateProfile() {
  saving.value = true
  try {
    await api.patch('/users/me', {
      nickname: editForm.nickname,
      avatar_url: editForm.avatar_url,
    })
    await authStore.fetchUser()
    showEdit.value = false
  } catch { /* handled */ }
  finally { saving.value = false }
}

function handleLogout() {
  authStore.logout()
}
</script>

<style scoped>
.profile-page { max-width: 1100px; }

.profile-hero {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 24px;
  padding: 28px 32px;
  border-radius: 24px;
  margin-bottom: 24px;
  background:
    radial-gradient(circle at 0% 0%, rgba(124, 92, 255, 0.22), transparent 55%),
    radial-gradient(circle at 100% 100%, rgba(32, 227, 255, 0.18), transparent 55%),
    rgba(16, 23, 49, 0.6);
  border: 1px solid var(--border-color);
  backdrop-filter: blur(14px);
}
.eyebrow {
  font-size: 12px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--cyan-color);
  margin-bottom: 8px;
}
.page-title {
  font-size: 30px;
  font-weight: 700;
  margin: 0 0 6px 0;
  background: linear-gradient(135deg, #ffffff 0%, #aeb9d6 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.page-desc { color: var(--text-secondary); margin: 0; font-size: 14px; }

.hero-avatar {
  display: flex;
  align-items: center;
  gap: 16px;
}
.avatar-ring {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, var(--primary-color), var(--cyan-color));
  padding: 2px;
}
.avatar-text {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 24px;
  font-weight: 700;
  color: #fff;
  background: rgba(7, 12, 28, 0.85);
}
.avatar-meta { display: flex; flex-direction: column; gap: 2px; }
.avatar-meta strong { font-size: 16px; color: var(--text-primary); }
.avatar-meta span {
  font-size: 12px;
  letter-spacing: 0.08em;
  color: var(--cyan-color);
  text-transform: uppercase;
}

.profile-grid {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 20px;
}
.profile-card {
  position: relative;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 18px;
  overflow: hidden;
}
.profile-card::before {
  content: '';
  position: absolute;
  right: -60px;
  top: -60px;
  width: 180px;
  height: 180px;
  background: radial-gradient(circle, rgba(32, 227, 255, 0.12), transparent 70%);
  pointer-events: none;
}
.card-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 18px;
}
.card-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--primary-color);
  box-shadow: 0 0 12px var(--primary-color);
}
.card-dot.accent {
  background: var(--cyan-color);
  box-shadow: 0 0 12px var(--cyan-color);
}
.card-head h3 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: var(--text-primary);
}
.profile-actions {
  margin-top: 22px;
  display: flex;
  gap: 12px;
}

.stats-list { display: flex; flex-direction: column; gap: 14px; }
.stat-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  border-radius: 12px;
  background: rgba(7, 12, 28, 0.5);
  border: 1px solid var(--border-color);
}
.stat-key {
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-muted);
}
.stat-val { font-size: 14px; color: var(--text-primary); }
.stat-val.mono { font-family: 'SF Mono', ui-monospace, monospace; font-size: 12px; }
.stat-val.online {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--success-color);
}
.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--success-color);
  box-shadow: 0 0 10px var(--success-color);
  animation: pulse 1.4s infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

@media (max-width: 900px) {
  .profile-grid { grid-template-columns: 1fr; }
  .profile-hero { flex-direction: column; align-items: flex-start; }
}
</style>
