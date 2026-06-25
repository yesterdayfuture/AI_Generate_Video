<template>
  <Layout>
    <div class="script-detail" v-if="script">
      <div class="page-header">
        <el-button @click="$router.back()" text>← 返回</el-button>
        <h2>{{ script.title }}</h2>
        <el-tag>{{ script.target_modality === 'video' ? '视频脚本' : '图片脚本' }}</el-tag>
      </div>

      <el-row :gutter="24">
        <el-col :span="12">
          <el-card class="text-card">
            <template #header><strong>原始文本</strong></template>
            <pre class="script-text">{{ script.original_text }}</pre>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card class="text-card" v-if="script.polished_text">
            <template #header>
              <div style="display:flex;justify-content:space-between;align-items:center">
                <strong>✨ 润色后的导演脚本</strong>
                <el-tag type="success" size="small">AI 润色</el-tag>
              </div>
            </template>
            <pre class="script-text polished">{{ script.polished_text }}</pre>
          </el-card>
          <el-card v-else class="text-card">
            <template #header><strong>导演脚本</strong></template>
            <div class="empty-polish">
              <p>暂未润色</p>
              <el-button type="primary" @click="openPolishDialog" :loading="polishing">立即 AI 润色</el-button>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <div class="generate-section">
        <h3>基于此脚本生成内容</h3>
        <el-button type="primary" size="large" @click="goGenerate('image')">🖼️ 生成图片</el-button>
        <el-button type="success" size="large" @click="goGenerate('video')">🎬 生成视频</el-button>
      </div>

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
          <el-button type="primary" @click="doPolish" :loading="polishing">开始润色</el-button>
        </template>
      </el-dialog>
    </div>
  </Layout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api'
import Layout from './Layout.vue'

const route = useRoute()
const router = useRouter()
const script = ref(null)
const polishing = ref(false)
const showPolishDialog = ref(false)
const polishModelId = ref(null)
const polishPromptId = ref(null)
const llmModels = ref([])
const prompts = ref([])

async function fetchScript() {
  try { script.value = await api.get(`/scripts/${route.params.id}`) } catch { /* handled */ }
}

async function openPolishDialog() {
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
  polishing.value = true
  try {
    await api.post('/scripts/polish', {
      script_id: script.value.id,
      model_id: polishModelId.value || undefined,
      prompt_template_id: polishPromptId.value || undefined,
    })
    ElMessage.success('AI 润色完成')
    showPolishDialog.value = false
    await fetchScript()
  } catch { /* handled */ }
  finally { polishing.value = false }
}

function goGenerate(type) {
  router.push({ path: '/generation', query: { script_id: script.value.id, type } })
}

onMounted(fetchScript)
</script>

<style scoped>
.script-detail { max-width: 1200px; }
.page-header { display: flex; align-items: center; gap: 12px; margin-bottom: 24px; }
.text-card { background: var(--bg-card); border-color: var(--border-color); height: 100%; }
.script-text { white-space: pre-wrap; font-family: 'SF Mono', monospace; font-size: 14px; line-height: 1.8; color: var(--text-primary); }
.polished { color: #a29bfe; }
.empty-polish { text-align: center; padding: 40px 0; color: var(--text-secondary); }
.generate-section { margin-top: 32px; padding: 24px; background: var(--bg-card); border-radius: 12px; border: 1px solid var(--border-color); }
.generate-section h3 { margin-bottom: 16px; }
.generate-section .el-button { margin-right: 12px; }
</style>
