<template>
  <Layout>
    <div class="models-page">
      <div class="page-header">
        <h2>大模型信息</h2>
        <el-button v-if="authStore.isAdmin" type="primary" @click="openModelDialog()">
          + 添加模型
        </el-button>
      </div>
      <p class="page-desc">平台当前可用的 AI 模型列表，用于脚本润色和内容生成</p>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="全部" name="" />
        <el-tab-pane label="LLM (文本润色)" name="llm" />
        <el-tab-pane label="图片生成" name="image_gen" />
        <el-tab-pane label="视频生成" name="video_gen" />
      </el-tabs>

      <div v-if="filteredModels.length === 0 && !loading" class="empty-state">暂无模型信息</div>

      <div class="model-grid">
        <el-card v-for="m in filteredModels" :key="m.id" class="model-card" shadow="hover">
          <div class="model-header">
            <div class="model-icon">{{ typeIcon(m.model_type) }}</div>
            <div>
              <h3>{{ m.display_name }}</h3>
              <span class="model-name-tag">{{ m.name }} · v{{ m.version }}</span>
            </div>
          </div>
          <p class="model-desc">{{ m.description || '暂无描述' }}</p>
          <div class="model-params" v-if="m.default_params">
            <span class="params-label">默认参数：</span>
            <code>{{ m.default_params }}</code>
          </div>
          <div class="model-footer">
            <el-tag size="small">{{ typeLabel(m.model_type) }}</el-tag>
            <el-tag :type="m.is_active ? 'success' : 'danger'" size="small">
              {{ m.is_active ? '运行中' : '已停用' }}
            </el-tag>
          </div>
          <div v-if="authStore.isAdmin" class="model-admin-actions">
            <el-button size="small" @click="openModelDialog(m)">编辑</el-button>
            <el-popconfirm title="确定删除此模型？" @confirm="deleteModel(m.id)">
              <template #reference>
                <el-button size="small" type="danger" text>删除</el-button>
              </template>
            </el-popconfirm>
          </div>
        </el-card>
      </div>

      <!-- 模型新增/编辑对话框（管理员） -->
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
          <el-form-item label="启用">
            <el-switch v-model="modelForm.is_active" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showModelDialog = false">取消</el-button>
          <el-button type="primary" @click="saveModel" :loading="savingModel">
            {{ editingModel ? '保存修改' : '添加' }}
          </el-button>
        </template>
      </el-dialog>
    </div>
  </Layout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import api from '@/api'
import Layout from './Layout.vue'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const models = ref([])
const loading = ref(false)
const activeTab = ref('')

const showModelDialog = ref(false)
const editingModel = ref(null)
const savingModel = ref(false)
const modelForm = reactive({
  name: '', display_name: '', model_type: 'llm', version: 'latest',
  description: '', endpoint: '', api_key: '', default_params: '{}', is_active: true,
})

const filteredModels = computed(() => {
  if (!activeTab.value) return models.value
  return models.value.filter(m => m.model_type === activeTab.value)
})

function typeLabel(t) {
  const map = { llm: 'LLM 文本润色', image_gen: '图片生成', video_gen: '视频生成' }
  return map[t] || t
}

function typeIcon(t) {
  const map = { llm: '🤖', image_gen: '🖼️', video_gen: '🎬' }
  return map[t] || '🧠'
}

async function fetchModels() {
  loading.value = true
  try {
    models.value = await api.get('/models-info/')
  } finally { loading.value = false }
}

function openModelDialog(row = null) {
  if (row) {
    editingModel.value = row
    Object.assign(modelForm, {
      name: row.name, display_name: row.display_name, model_type: row.model_type,
      version: row.version, description: row.description || '', endpoint: row.endpoint,
      api_key: row.api_key || '', default_params: row.default_params || '{}', is_active: row.is_active,
    })
  } else {
    editingModel.value = null
    Object.assign(modelForm, {
      name: '', display_name: '', model_type: 'llm', version: 'latest',
      description: '', endpoint: '', api_key: '', default_params: '{}', is_active: true,
    })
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
    await fetchModels()
  } catch { /* handled */ }
  finally { savingModel.value = false }
}

async function deleteModel(id) {
  try { await api.delete(`/admin/models/${id}`); await fetchModels() } catch { /* handled */ }
}

onMounted(fetchModels)
</script>

<style scoped>
.models-page { max-width: 1180px; }
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
  padding: 24px;
  border-radius: 24px;
  background: linear-gradient(135deg, rgba(32, 227, 255, 0.12), rgba(124, 92, 255, 0.12));
  border: 1px solid var(--border-color);
}
.page-header h2 { font-size: 30px; }
.page-desc { margin-bottom: 18px; }
.model-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.model-card {
  position: relative;
  overflow: hidden;
  min-height: 250px;
}
.model-card::before {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.06), transparent 38%);
  pointer-events: none;
}
.model-card::after {
  content: '';
  position: absolute;
  right: -60px;
  top: -60px;
  width: 180px;
  height: 180px;
  background: radial-gradient(circle, rgba(32, 227, 255, 0.16), transparent 68%);
  pointer-events: none;
}
.model-header {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 16px;
}
.model-icon {
  width: 54px;
  height: 54px;
  border-radius: 18px;
  display: grid;
  place-items: center;
  font-size: 26px;
  background: linear-gradient(135deg, rgba(124, 92, 255, 0.24), rgba(32, 227, 255, 0.14));
  border: 1px solid rgba(32, 227, 255, 0.24);
  box-shadow: 0 0 24px rgba(32, 227, 255, 0.12);
}
.model-header h3 { margin: 0; font-size: 18px; }
.model-name-tag { font-size: 12px; color: var(--text-muted); }
.model-desc {
  position: relative;
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.75;
  margin-bottom: 14px;
  min-height: 44px;
}
.model-params {
  position: relative;
  margin-bottom: 14px;
  padding: 12px;
  border-radius: 14px;
  background: rgba(7, 12, 28, 0.56);
  border: 1px solid var(--border-color);
}
.params-label { display: block; font-size: 12px; color: var(--text-muted); margin-bottom: 6px; }
.model-params code {
  font-size: 11px;
  color: var(--cyan-color);
  word-break: break-all;
}
.model-footer {
  position: relative;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.model-admin-actions {
  position: relative;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color);
  display: flex;
  gap: 8px;
}
.empty-state {
  text-align: center;
  padding: 90px 0;
  color: var(--text-secondary);
  border: 1px dashed var(--border-color);
  border-radius: 24px;
  background: rgba(16, 23, 49, 0.36);
}
@media (max-width: 1100px) {
  .model-grid { grid-template-columns: 1fr; }
}
</style>
