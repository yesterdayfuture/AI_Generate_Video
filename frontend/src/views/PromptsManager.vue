<template>
  <Layout>
    <div class="prompts-page">
      <section class="prompts-hero">
        <div class="hero-copy">
          <div class="eyebrow">Prompt Library / Template Engine</div>
          <h2 class="page-title">提示词管理</h2>
          <p class="page-desc">管理您的个人提示词模板，用于指导 AI 生成更符合预期的内容。公开模板可被所有用户使用。</p>
        </div>
        <el-button type="primary" size="large" @click="openDialog()" class="hero-cta">+ 新建提示词</el-button>
      </section>

      <!-- 公开模板区 -->
      <div v-if="publicPrompts.length > 0" class="section">
        <div class="section-head">
          <span class="section-dot public"></span>
          <h3>公开模板</h3>
          <span class="section-count">{{ publicPrompts.length }}</span>
        </div>
        <div class="prompt-grid">
          <el-card v-for="p in publicPrompts" :key="p.id" class="prompt-card" shadow="never">
            <div class="card-header">
              <h4>{{ p.name }}</h4>
              <el-tag v-if="p.user_id === authStore.user?.id" type="success" size="small" effect="dark" round>我的</el-tag>
            </div>
            <p class="card-desc">{{ p.description || '无描述' }}</p>
            <div class="card-meta">
              <el-tag size="small" effect="plain">{{ typeLabel(p.model_type) }}</el-tag>
              <span class="card-time">{{ formatDate(p.updated_at) }}</span>
            </div>
            <div class="card-actions" v-if="p.user_id === authStore.user?.id">
              <el-button size="small" @click="openDialog(p)">编辑</el-button>
              <el-popconfirm title="确定删除？" @confirm="deletePrompt(p.id)">
                <template #reference>
                  <el-button size="small" type="danger" text>删除</el-button>
                </template>
              </el-popconfirm>
            </div>
            <div class="card-preview" @click="expandedPrompt = expandedPrompt === p.id ? null : p.id">
              <span class="preview-hint">{{ expandedPrompt === p.id ? '收起内容' : '查看模板内容' }}</span>
              <pre v-if="expandedPrompt === p.id" class="template-preview">{{ p.template_content }}</pre>
            </div>
          </el-card>
        </div>
      </div>

      <!-- 我的私有模板 -->
      <div v-if="myPrivatePrompts.length > 0" class="section">
        <div class="section-head">
          <span class="section-dot private"></span>
          <h3>我的私有模板</h3>
          <span class="section-count">{{ myPrivatePrompts.length }}</span>
        </div>
        <div class="prompt-grid">
          <el-card v-for="p in myPrivatePrompts" :key="p.id" class="prompt-card" shadow="never">
            <div class="card-header">
              <h4>{{ p.name }}</h4>
              <el-tag size="small" effect="dark" round>私有</el-tag>
            </div>
            <p class="card-desc">{{ p.description || '无描述' }}</p>
            <div class="card-meta">
              <el-tag size="small" effect="plain">{{ typeLabel(p.model_type) }}</el-tag>
              <span class="card-time">{{ formatDate(p.updated_at) }}</span>
            </div>
            <div class="card-actions">
              <el-button size="small" @click="openDialog(p)">编辑</el-button>
              <el-popconfirm title="确定删除？" @confirm="deletePrompt(p.id)">
                <template #reference>
                  <el-button size="small" type="danger" text>删除</el-button>
                </template>
              </el-popconfirm>
            </div>
            <div class="card-preview" @click="expandedPrompt = expandedPrompt === p.id ? null : p.id">
              <span class="preview-hint">{{ expandedPrompt === p.id ? '收起内容' : '查看模板内容' }}</span>
              <pre v-if="expandedPrompt === p.id" class="template-preview">{{ p.template_content }}</pre>
            </div>
          </el-card>
        </div>
      </div>

      <div v-if="prompts.length === 0 && !loading" class="empty-state">
        <div class="empty-orb">✦</div>
        <p>还没有提示词模板</p>
        <span>点击右上角按钮创建第一个模板</span>
      </div>

      <!-- 新建/编辑对话框 -->
      <el-dialog v-model="showDialog" :title="editingPrompt ? '编辑提示词' : '新建提示词'" width="650px">
        <el-form :model="form" label-position="top">
          <el-form-item label="名称" required>
            <el-input v-model="form.name" placeholder="提示词模板名称" />
          </el-form-item>
          <el-form-item label="描述">
            <el-input v-model="form.description" placeholder="简要描述该模板的用途" />
          </el-form-item>
          <el-form-item label="适用模型类型">
            <el-select v-model="form.model_type" style="width:100%">
              <el-option label="LLM (大语言模型)" value="llm" />
              <el-option label="图片生成" value="image_gen" />
              <el-option label="视频生成" value="video_gen" />
            </el-select>
          </el-form-item>
          <el-form-item label="模板内容" required>
            <el-input v-model="form.template_content" type="textarea" :rows="8"
              placeholder="使用 {user_input} 作为用户输入占位符。" />
          </el-form-item>
          <el-form-item label="公开">
            <el-switch v-model="form.is_public" />
            <span style="margin-left:8px;color:var(--text-secondary)">公开后所有用户可见和使用</span>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showDialog = false">取消</el-button>
          <el-button type="primary" @click="savePrompt" :loading="saving">
            {{ editingPrompt ? '保存修改' : '创建' }}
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
const prompts = ref([])
const loading = ref(false)
const showDialog = ref(false)
const editingPrompt = ref(null)
const saving = ref(false)
const expandedPrompt = ref(null)

const form = reactive({ name: '', description: '', template_content: '', model_type: 'llm', is_public: false })

const publicPrompts = computed(() => prompts.value.filter(p => p.is_public))
const myPrivatePrompts = computed(() => prompts.value.filter(p => !p.is_public))

function typeLabel(t) {
  const map = { llm: 'LLM', image_gen: '图片生成', video_gen: '视频生成' }
  return map[t] || t
}

function formatDate(d) { return new Date(d).toLocaleString('zh-CN') }

async function fetchPrompts() {
  loading.value = true
  try {
    prompts.value = await api.get('/models-info/prompts')
  } finally { loading.value = false }
}

function openDialog(row = null) {
  if (row) {
    editingPrompt.value = row
    Object.assign(form, {
      name: row.name, description: row.description || '',
      template_content: row.template_content, model_type: row.model_type, is_public: row.is_public,
    })
  } else {
    editingPrompt.value = null
    Object.assign(form, { name: '', description: '', template_content: '', model_type: 'llm', is_public: false })
  }
  showDialog.value = true
}

async function savePrompt() {
  if (!form.name || !form.template_content) return
  saving.value = true
  try {
    if (editingPrompt.value) {
      await api.patch(`/models-info/prompts/${editingPrompt.value.id}`, form)
    } else {
      await api.post('/models-info/prompts', form)
    }
    showDialog.value = false
    await fetchPrompts()
  } finally { saving.value = false }
}

async function deletePrompt(id) {
  try { await api.delete(`/models-info/prompts/${id}`); await fetchPrompts() } catch { /* handled */ }
}

onMounted(fetchPrompts)
</script>

<style scoped>
.prompts-page { max-width: 1200px; }

.prompts-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 24px;
  padding: 28px 32px;
  border-radius: 24px;
  margin-bottom: 28px;
  background:
    radial-gradient(circle at 0% 0%, rgba(124, 92, 255, 0.22), transparent 55%),
    radial-gradient(circle at 100% 100%, rgba(255, 79, 216, 0.16), transparent 55%),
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
.page-desc { color: var(--text-secondary); margin: 0; font-size: 14px; max-width: 640px; }
.hero-cta { flex-shrink: 0; }

.section { margin-bottom: 36px; }
.section-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 16px;
}
.section-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}
.section-dot.public {
  background: var(--cyan-color);
  box-shadow: 0 0 12px var(--cyan-color);
}
.section-dot.private {
  background: var(--pink-color);
  box-shadow: 0 0 12px var(--pink-color);
}
.section-head h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}
.section-count {
  font-size: 12px;
  color: var(--text-muted);
  padding: 2px 8px;
  border-radius: 6px;
  background: rgba(7, 12, 28, 0.5);
  border: 1px solid var(--border-color);
}

.prompt-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}

.prompt-card {
  position: relative;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 18px;
  overflow: hidden;
  transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
}
.prompt-card:hover {
  transform: translateY(-2px);
  border-color: var(--border-strong);
  box-shadow: var(--shadow-card);
}
.prompt-card::before {
  content: '';
  position: absolute;
  right: -50px;
  top: -50px;
  width: 140px;
  height: 140px;
  background: radial-gradient(circle, rgba(124, 92, 255, 0.16), transparent 70%);
  pointer-events: none;
}
.card-header {
  position: relative;
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.card-header h4 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: var(--text-primary);
}
.card-desc {
  position: relative;
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.7;
  margin-bottom: 12px;
  min-height: 22px;
}
.card-meta {
  position: relative;
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.card-time { font-size: 12px; color: var(--text-muted); }
.card-actions {
  position: relative;
  display: flex;
  gap: 8px;
  margin-bottom: 10px;
}
.card-preview {
  position: relative;
  cursor: pointer;
  padding: 10px 0 4px 0;
  border-top: 1px solid var(--border-color);
}
.preview-hint {
  font-size: 12px;
  color: var(--primary-strong);
  letter-spacing: 0.04em;
}
.template-preview {
  white-space: pre-wrap;
  font-family: 'SF Mono', ui-monospace, monospace;
  font-size: 12px;
  color: #c8d3f0;
  background: rgba(5, 8, 20, 0.85);
  padding: 12px;
  border-radius: 10px;
  margin-top: 10px;
  max-height: 220px;
  overflow-y: auto;
  line-height: 1.7;
  border: 1px solid var(--border-color);
}

.empty-state {
  text-align: center;
  padding: 100px 20px;
  color: var(--text-secondary);
  border: 1px dashed var(--border-color);
  border-radius: 24px;
  background: rgba(16, 23, 49, 0.36);
}
.empty-orb {
  width: 72px;
  height: 72px;
  margin: 0 auto 16px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 28px;
  color: var(--primary-strong);
  background: radial-gradient(circle, rgba(124, 92, 255, 0.22), transparent 70%);
  border: 1px solid var(--border-color);
}
.empty-state p { margin: 0 0 4px 0; font-size: 16px; color: var(--text-primary); }
.empty-state span { font-size: 13px; color: var(--text-muted); }

@media (max-width: 900px) {
  .prompt-grid { grid-template-columns: 1fr; }
  .prompts-hero { flex-direction: column; align-items: flex-start; }
}
</style>
