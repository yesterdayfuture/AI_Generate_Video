<template>
  <Layout>
    <div class="scripts-page">
      <div class="page-header">
        <h2>脚本创作</h2>
        <el-button type="primary" @click="showCreateDialog = true">+ 新建脚本</el-button>
      </div>

      <!-- 脚本列表 -->
      <div v-if="scripts.length === 0 && !loading" class="empty-state">
        <p>暂无脚本，点击上方按钮开始创作</p>
      </div>
      <div v-else class="script-list">
        <el-card v-for="script in scripts" :key="script.id" class="script-card" shadow="hover">
          <div class="script-header">
            <h3>{{ script.title }}</h3>
            <el-tag :type="script.status === 'polished' ? 'success' : 'info'" size="small">
              {{ script.status === 'polished' ? '已润色' : '草稿' }}
            </el-tag>
          </div>
          <p class="script-preview">{{ script.original_text.slice(0, 100) }}...</p>
          <div class="script-meta">
            <span>{{ script.target_modality === 'video' ? '🎬 视频' : '🖼️ 图片' }}</span>
            <span>{{ formatDate(script.created_at) }}</span>
          </div>
          <div class="script-actions">
            <el-button size="small" @click="$router.push(`/scripts/${script.id}`)">查看详情</el-button>
            <el-button size="small" type="warning" @click="openPolishDialog(script.id)" :loading="polishingId === script.id">AI 润色</el-button>
            <el-popconfirm title="确定删除？" @confirm="deleteScript(script.id)">
              <template #reference>
                <el-button size="small" type="danger" text>删除</el-button>
              </template>
            </el-popconfirm>
          </div>
        </el-card>
      </div>

      <!-- 新建对话框 -->
      <el-dialog v-model="showCreateDialog" title="新建脚本" width="600px">
        <el-form :model="newScript" label-position="top">
          <el-form-item label="标题">
            <el-input v-model="newScript.title" placeholder="给脚本起个名字" />
          </el-form-item>
          <el-form-item label="创作意图 / 原始文本">
            <el-input v-model="newScript.original_text" type="textarea" :rows="6"
              placeholder="输入您的创作意图，例如：一只橘猫在夕阳下的海滩上漫步，画面要有电影质感..." />
          </el-form-item>
          <el-form-item label="目标模态">
            <el-radio-group v-model="newScript.target_modality">
              <el-radio value="image">图片</el-radio>
              <el-radio value="video">视频</el-radio>
            </el-radio-group>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showCreateDialog = false">取消</el-button>
          <el-button type="primary" @click="createScript" :loading="creating">创建脚本</el-button>
        </template>
      </el-dialog>

      <!-- 润色配置弹窗 -->
      <el-dialog v-model="showPolishDialog" title="选择润色配置" width="500px">
        <el-form label-position="top">
          <el-form-item label="选择模型">
            <el-select v-model="polishModelId" placeholder="选择 LLM 模型（留空则自动选择）" clearable style="width:100%">
              <el-option v-for="m in llmModels" :key="m.id" :label="`${m.display_name} (${m.name})`" :value="m.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="选择提示词模板">
            <el-select v-model="polishPromptId" placeholder="选择提示词模板（留空则使用默认）" clearable style="width:100%">
              <el-option v-for="p in prompts" :key="p.id" :label="p.name" :value="p.id">
                <span>{{ p.name }}</span>
                <span style="float:right;font-size:12px;color:var(--text-secondary)">{{ p.description }}</span>
              </el-option>
            </el-select>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showPolishDialog = false">取消</el-button>
          <el-button type="primary" @click="doPolish" :loading="polishingId">开始润色</el-button>
        </template>
      </el-dialog>
    </div>
  </Layout>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'
import Layout from './Layout.vue'

const scripts = ref([])
const loading = ref(false)
const showCreateDialog = ref(false)
const creating = ref(false)
const polishingId = ref(null)

const newScript = reactive({ title: '未命名脚本', original_text: '', target_modality: 'image' })

// 润色弹窗
const showPolishDialog = ref(false)
const polishScriptId = ref(null)
const polishModelId = ref(null)
const polishPromptId = ref(null)
const llmModels = ref([])
const prompts = ref([])

async function fetchScripts() {
  loading.value = true
  try {
    const data = await api.get('/scripts/')
    scripts.value = data.items
  } finally { loading.value = false }
}

async function createScript() {
  if (!newScript.original_text) return
  creating.value = true
  try {
    await api.post('/scripts/', {
      title: newScript.title,
      original_text: newScript.original_text,
      target_modality: newScript.target_modality,
    })
    showCreateDialog.value = false
    Object.assign(newScript, { title: '未命名脚本', original_text: '', target_modality: 'image' })
    await fetchScripts()
  } finally { creating.value = false }
}

async function openPolishDialog(id) {
  polishScriptId.value = id
  polishModelId.value = null
  polishPromptId.value = null
  try {
    const [modelsData, promptsData] = await Promise.all([
      api.get('/models-info/?model_type=llm'),
      api.get('/models-info/prompts'),
    ])
    llmModels.value = modelsData || []
    prompts.value = promptsData || []
  } catch { llmModels.value = []; prompts.value = [] }
  showPolishDialog.value = true
}

async function doPolish() {
  polishingId.value = polishScriptId.value
  try {
    await api.post('/scripts/polish', {
      script_id: polishScriptId.value,
      model_id: polishModelId.value || undefined,
      prompt_template_id: polishPromptId.value || undefined,
    })
    ElMessage.success('AI 润色完成')
    showPolishDialog.value = false
    await fetchScripts()
  } catch { /* handled */ }
  finally { polishingId.value = null }
}

async function deleteScript(id) {
  try {
    await api.delete(`/scripts/${id}`)
    await fetchScripts()
  } catch { /* handled */ }
}

function formatDate(d) {
  return new Date(d).toLocaleString('zh-CN')
}

onMounted(fetchScripts)
</script>

<style scoped>
.scripts-page { max-width: 1200px; }
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 22px;
  padding: 24px;
  border-radius: 24px;
  background: linear-gradient(135deg, rgba(124, 92, 255, 0.18), rgba(32, 227, 255, 0.08));
  border: 1px solid var(--border-color);
}
.page-header h2 {
  font-size: 30px;
  letter-spacing: 0.2px;
}
.script-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.script-card {
  position: relative;
  min-height: 210px;
  overflow: hidden;
  transition: transform .22s ease, border-color .22s ease;
}
.script-card::after {
  content: '';
  position: absolute;
  inset: auto -40px -60px auto;
  width: 160px;
  height: 160px;
  background: radial-gradient(circle, rgba(32, 227, 255, 0.12), transparent 70%);
  pointer-events: none;
}
.script-card:hover { transform: translateY(-4px); }
.script-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 14px;
}
.script-header h3 {
  font-size: 18px;
  line-height: 1.4;
}
.script-preview {
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.75;
  margin-bottom: 16px;
}
.script-meta {
  display: flex;
  justify-content: space-between;
  color: var(--text-muted);
  font-size: 12px;
  padding: 10px 0;
  border-top: 1px solid var(--border-color);
  border-bottom: 1px solid var(--border-color);
  margin-bottom: 14px;
}
.script-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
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
  .script-list { grid-template-columns: 1fr; }
}
</style>
