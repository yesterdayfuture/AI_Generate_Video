<template>
  <Layout>
    <div class="admin-page">
      <h2>管理后台</h2>
      <p class="page-desc">系统管理、模型管理、用户管理、监控</p>

      <el-tabs v-model="activeTab">
        <!-- 概览 -->
        <el-tab-pane label="系统概览" name="overview">
          <el-card class="stat-card" v-if="stats">
            <el-row :gutter="24">
              <el-col :span="8">
                <div class="stat-item">
                  <div class="stat-value">{{ stats.users }}</div>
                  <div class="stat-label">总用户数</div>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="stat-item">
                  <div class="stat-value">{{ stats.tasks?.total }}</div>
                  <div class="stat-label">总任务数</div>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="stat-item">
                  <div class="stat-value">{{ stats.tasks?.processing }}</div>
                  <div class="stat-label">处理中</div>
                </div>
              </el-col>
            </el-row>
            <el-divider />
            <el-row :gutter="24">
              <el-col :span="8">
                <div class="stat-item">
                  <div class="stat-value">{{ stats.system?.cpu_percent }}%</div>
                  <div class="stat-label">CPU</div>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="stat-item">
                  <div class="stat-value">{{ stats.system?.memory_percent }}%</div>
                  <div class="stat-label">内存</div>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="stat-item">
                  <div class="stat-value">{{ stats.system?.disk_percent }}%</div>
                  <div class="stat-label">磁盘</div>
                </div>
              </el-col>
            </el-row>
          </el-card>
        </el-tab-pane>

        <!-- ===== 大模型信息管理 ===== -->
        <el-tab-pane label="大模型管理" name="models">
          <el-button type="primary" @click="openModelDialog()" style="margin-bottom:16px">添加模型</el-button>
          <el-table :data="adminModels" style="width:100%" dark>
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="name" label="名称" />
            <el-table-column prop="display_name" label="显示名" />
            <el-table-column prop="model_type" label="类型">
              <template #default="{ row }">
                <el-tag size="small">{{ typeLabel(row.model_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="version" label="版本" />
            <el-table-column prop="endpoint" label="端点" width="250" show-overflow-tooltip />
            <el-table-column prop="is_active" label="状态" width="70">
              <template #default="{ row }">
                <el-switch :model-value="row.is_active" @change="toggleModelActive(row)" />
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150">
              <template #default="{ row }">
                <el-button size="small" @click="openModelDialog(row)">编辑</el-button>
                <el-popconfirm title="确定删除此模型？" @confirm="deleteModel(row.id)">
                  <template #reference>
                    <el-button size="small" type="danger" text>删除</el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>

          <!-- 模型新增/编辑对话框 -->
          <el-dialog v-model="showModelDialog" :title="editingModel ? '编辑模型' : '添加模型'" width="550px">
            <el-form :model="modelForm" label-position="top">
              <el-form-item label="内部名称" required>
                <el-input v-model="modelForm.name" placeholder="如 qwen2-7b" />
              </el-form-item>
              <el-form-item label="显示名称" required>
                <el-input v-model="modelForm.display_name" placeholder="如 Qwen2 7B" />
              </el-form-item>
              <el-form-item label="类型" required>
                <el-select v-model="modelForm.model_type" style="width:100%">
                  <el-option label="LLM (大语言模型)" value="llm" />
                  <el-option label="图片生成" value="image_gen" />
                  <el-option label="视频生成" value="video_gen" />
                </el-select>
              </el-form-item>
              <el-form-item label="版本">
                <el-input v-model="modelForm.version" placeholder="latest" />
              </el-form-item>
              <el-form-item label="API 端点" required>
                <el-input v-model="modelForm.endpoint" placeholder="http://localhost:11434/api/generate" />
              </el-form-item>
              <el-form-item label="API Key">
                <el-input v-model="modelForm.api_key" placeholder="可选，如使用 OpenAI 等第三方 API 时需要" />
              </el-form-item>
              <el-form-item label="描述">
                <el-input v-model="modelForm.description" type="textarea" :rows="2" placeholder="模型功能描述" />
              </el-form-item>
              <el-form-item label="默认参数 (JSON)">
                <el-input v-model="modelForm.default_params" type="textarea" :rows="2" />
              </el-form-item>
            </el-form>
            <template #footer>
              <el-button @click="showModelDialog = false">取消</el-button>
              <el-button type="primary" @click="saveModel" :loading="savingModel">
                {{ editingModel ? '保存修改' : '添加' }}
              </el-button>
            </template>
          </el-dialog>
        </el-tab-pane>

        <!-- ===== 提示词模板管理 ===== -->
        <el-tab-pane label="提示词管理" name="prompts">
          <el-button type="primary" @click="openPromptDialog()" style="margin-bottom:16px">添加提示词</el-button>
          <el-table :data="adminPrompts" style="width:100%" dark>
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="name" label="名称" />
            <el-table-column prop="description" label="描述" show-overflow-tooltip />
            <el-table-column prop="model_type" label="适用类型" width="90">
              <template #default="{ row }">
                <el-tag size="small">{{ typeLabel(row.model_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="is_public" label="可见性" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_public ? 'success' : 'info'" size="small">
                  {{ row.is_public ? '公开' : '私有' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="160" />
            <el-table-column label="操作" width="180">
              <template #default="{ row }">
                <el-button size="small" @click="openPromptDialog(row)">编辑</el-button>
                <el-popconfirm title="确定删除此提示词？" @confirm="deletePrompt(row.id)">
                  <template #reference>
                    <el-button size="small" type="danger" text>删除</el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>

          <!-- 提示词新增/编辑对话框 -->
          <el-dialog v-model="showPromptDialog" :title="editingPrompt ? '编辑提示词' : '添加提示词'" width="650px">
            <el-form :model="promptForm" label-position="top">
              <el-form-item label="名称" required>
                <el-input v-model="promptForm.name" placeholder="提示词模板名称" />
              </el-form-item>
              <el-form-item label="描述">
                <el-input v-model="promptForm.description" placeholder="简要描述该模板的用途" />
              </el-form-item>
              <el-form-item label="适用模型类型">
                <el-select v-model="promptForm.model_type" style="width:100%">
                  <el-option label="LLM (大语言模型)" value="llm" />
                  <el-option label="图片生成" value="image_gen" />
                  <el-option label="视频生成" value="video_gen" />
                </el-select>
              </el-form-item>
              <el-form-item label="模板内容" required>
                <el-input v-model="promptForm.template_content" type="textarea" :rows="8"
                  placeholder="使用 {user_input} 作为用户输入占位符。&#10;&#10;示例：&#10;你是一位专业导演。请将以下内容转化为导演脚本：&#10;{user_input}" />
              </el-form-item>
              <el-form-item label="公开">
                <el-switch v-model="promptForm.is_public" />
                <span style="margin-left:8px;color:var(--text-secondary)">公开后所有用户可见和使用</span>
              </el-form-item>
            </el-form>
            <template #footer>
              <el-button @click="showPromptDialog = false">取消</el-button>
              <el-button type="primary" @click="savePrompt" :loading="savingPrompt">
                {{ editingPrompt ? '保存修改' : '添加' }}
              </el-button>
            </template>
          </el-dialog>
        </el-tab-pane>

        <!-- 用户管理 -->
        <el-tab-pane label="用户管理" name="users">
          <el-button type="primary" @click="openUserDialog()" style="margin-bottom:16px">添加用户</el-button>
          <el-table :data="adminUsers" style="width:100%" dark>
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="username" label="用户名" />
            <el-table-column prop="email" label="邮箱" />
            <el-table-column prop="nickname" label="昵称" />
            <el-table-column prop="role" label="角色" width="100">
              <template #default="{ row }">
                <el-select
                  :model-value="row.role"
                  size="small"
                  @change="(val) => changeRole(row.id, val)"
                  style="width:90px"
                >
                  <el-option label="管理员" value="admin" />
                  <el-option label="用户" value="user" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column prop="is_active" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
                  {{ row.is_active ? '启用' : '禁用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="注册时间" width="160" />
            <el-table-column label="操作" width="100">
              <template #default="{ row }">
                <el-popconfirm
                  :title="row.is_active ? '确定禁用该用户？' : '确定启用该用户？'"
                  @confirm="toggleUser(row.id)"
                >
                  <template #reference>
                    <el-button size="small" :type="row.is_active ? 'warning' : 'success'">
                      {{ row.is_active ? '禁用' : '启用' }}
                    </el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>

          <!-- 用户新增对话框 -->
          <el-dialog v-model="showUserDialog" :title="editingUser ? '编辑用户' : '添加用户'" width="500px">
            <el-form :model="userForm" label-position="top">
              <el-form-item label="用户名" required>
                <el-input v-model="userForm.username" placeholder="3-50 个字符" />
              </el-form-item>
              <el-form-item label="邮箱" required>
                <el-input v-model="userForm.email" placeholder="user@example.com" />
              </el-form-item>
              <el-form-item label="密码" required>
                <el-input v-model="userForm.password" type="password" placeholder="至少 6 位" show-password />
              </el-form-item>
              <el-form-item label="昵称">
                <el-input v-model="userForm.nickname" placeholder="可选，默认使用用户名" />
              </el-form-item>
              <el-form-item label="角色">
                <el-select v-model="userForm.role" style="width:100%">
                  <el-option label="普通用户" value="user" />
                  <el-option label="管理员" value="admin" />
                </el-select>
              </el-form-item>
              <el-form-item label="启用账户">
                <el-switch v-model="userForm.is_active" />
              </el-form-item>
            </el-form>
            <template #footer>
              <el-button @click="showUserDialog = false">取消</el-button>
              <el-button type="primary" @click="saveUser" :loading="savingUser">添加</el-button>
            </template>
          </el-dialog>
        </el-tab-pane>

        <!-- 任务审计 -->
        <el-tab-pane label="任务审计" name="tasks">
          <el-table :data="adminTasks" style="width:100%" dark>
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="user_id" label="用户ID" width="80" />
            <el-table-column prop="task_type" label="类型" width="90">
              <template #default="{ row }">
                {{ row.task_type === 'image_gen' ? '🖼️ 图片' : '🎬 视频' }}
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="statusTagType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="model_name" label="模型" />
            <el-table-column prop="created_at" label="创建时间" width="160" />
            <el-table-column prop="completed_at" label="完成时间" width="160" />
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </div>
  </Layout>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import api from '@/api'
import Layout from './Layout.vue'

const activeTab = ref('overview')
const stats = ref(null)
const adminModels = ref([])
const adminPrompts = ref([])
const adminUsers = ref([])
const adminTasks = ref([])

// ===== 模型管理 =====
const showModelDialog = ref(false)
const editingModel = ref(null)
const savingModel = ref(false)
const modelForm = reactive({ name: '', display_name: '', model_type: 'llm', version: 'latest', description: '', endpoint: '', api_key: '', default_params: '{}' })

function typeLabel(t) {
  const map = { llm: 'LLM', image_gen: '图片生成', video_gen: '视频生成' }
  return map[t] || t
}

function statusTagType(s) {
  const map = { pending: 'info', processing: 'warning', completed: 'success', failed: 'danger', cancelled: '' }
  return map[s] || ''
}
function statusLabel(s) {
  const map = { pending: '等待中', processing: '处理中', completed: '已完成', failed: '失败', cancelled: '已取消' }
  return map[s] || s
}

function openModelDialog(row = null) {
  if (row) {
    editingModel.value = row
    Object.assign(modelForm, {
      name: row.name, display_name: row.display_name, model_type: row.model_type,
      version: row.version, description: row.description || '', endpoint: row.endpoint,
      api_key: row.api_key || '', default_params: row.default_params || '{}',
    })
  } else {
    editingModel.value = null
    Object.assign(modelForm, { name: '', display_name: '', model_type: 'llm', version: 'latest', description: '', endpoint: '', api_key: '', default_params: '{}' })
  }
  showModelDialog.value = true
}

async function saveModel() {
  savingModel.value = true
  try {
    if (editingModel.value) {
      await api.patch(`/admin/models/${editingModel.value.id}`, modelForm)
    } else {
      await api.post('/admin/models', modelForm)
    }
    showModelDialog.value = false
    await loadData()
  } catch { /* handled */ }
  finally { savingModel.value = false }
}

async function toggleModelActive(row) {
  try {
    await api.patch(`/admin/models/${row.id}`, { is_active: !row.is_active })
    row.is_active = !row.is_active
  } catch { /* handled */ }
}

async function deleteModel(id) {
  try { await api.delete(`/admin/models/${id}`); await loadData() } catch { /* handled */ }
}

// ===== 提示词管理 =====
const showPromptDialog = ref(false)
const editingPrompt = ref(null)
const savingPrompt = ref(false)
const promptForm = reactive({ name: '', description: '', template_content: '', model_type: 'llm', is_public: false })

function openPromptDialog(row = null) {
  if (row) {
    editingPrompt.value = row
    Object.assign(promptForm, {
      name: row.name, description: row.description || '', template_content: row.template_content,
      model_type: row.model_type, is_public: row.is_public,
    })
  } else {
    editingPrompt.value = null
    Object.assign(promptForm, { name: '', description: '', template_content: '', model_type: 'llm', is_public: false })
  }
  showPromptDialog.value = true
}

async function savePrompt() {
  savingPrompt.value = true
  try {
    if (editingPrompt.value) {
      await api.patch(`/admin/prompts/${editingPrompt.value.id}`, promptForm)
    } else {
      await api.post('/admin/prompts', promptForm)
    }
    showPromptDialog.value = false
    await loadData()
  } catch { /* handled */ }
  finally { savingPrompt.value = false }
}

async function deletePrompt(id) {
  try { await api.delete(`/admin/prompts/${id}`); await loadData() } catch { /* handled */ }
}

// ===== 用户管理 =====
const showUserDialog = ref(false)
const editingUser = ref(null)
const savingUser = ref(false)
const userForm = reactive({
  username: '', email: '', password: '', nickname: '', role: 'user', is_active: true,
})

function openUserDialog(row = null) {
  if (row) {
    editingUser.value = row
    Object.assign(userForm, {
      username: row.username,
      email: row.email,
      password: '',
      nickname: row.nickname || '',
      role: row.role,
      is_active: row.is_active,
    })
  } else {
    editingUser.value = null
    Object.assign(userForm, {
      username: '', email: '', password: '', nickname: '', role: 'user', is_active: true,
    })
  }
  showUserDialog.value = true
}

async function saveUser() {
  if (!userForm.username || !userForm.email || !userForm.password) return
  savingUser.value = true
  try {
    await api.post('/admin/users', userForm)
    showUserDialog.value = false
    await loadData()
  } catch { /* handled */ }
  finally { savingUser.value = false }
}

async function toggleUser(id) {
  try { await api.patch(`/admin/users/${id}/toggle-active`); await loadData() } catch { /* handled */ }
}

async function changeRole(id, role) {
  try {
    await api.patch(`/admin/users/${id}/change-role`, { role })
    await loadData()
  } catch { /* handled */ }
}

// ===== 数据加载 =====
async function loadData() {
  try { stats.value = await api.get('/admin/stats') } catch { stats.value = null }
  try { adminModels.value = await api.get('/admin/models') } catch { adminModels.value = [] }
  try { adminPrompts.value = await api.get('/admin/prompts') } catch { adminPrompts.value = [] }
  try { adminUsers.value = await api.get('/admin/users') } catch { adminUsers.value = [] }
  try { adminTasks.value = await api.get('/admin/tasks') } catch { adminTasks.value = [] }
}

onMounted(loadData)
</script>

<style scoped>
.admin-page { max-width: 1300px; }
.page-desc { color: var(--text-secondary); margin-bottom: 24px; }
.stat-card { background: var(--bg-card); border-color: var(--border-color); }
.stat-item { text-align: center; padding: 16px 0; }
.stat-value { font-size: 32px; font-weight: 700; color: var(--primary-color); }
.stat-label { color: var(--text-secondary); font-size: 14px; margin-top: 4px; }
</style>
