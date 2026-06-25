<template>
  <Layout>
    <div class="generation-page">
      <section class="generation-hero">
        <div>
          <div class="eyebrow">Generation Console</div>
          <h2>内容生成</h2>
          <p class="page-desc">选择脚本、生成类型与模型参数，将润色后的导演脚本转化为图片或视频资产。</p>
        </div>
        <div class="hero-chip">OpenAI Compatible Pipeline</div>
      </section>

      <div class="generation-shell">
        <el-form :model="form" label-position="top" class="gen-form">
          <el-form-item label="选择脚本">
            <el-select v-model="form.script_id" placeholder="选择一个脚本" filterable style="width:100%">
              <el-option v-for="s in scripts" :key="s.id" :label="s.title" :value="s.id">
                <span>{{ s.title }}</span>
                <span style="float:right;color:var(--text-secondary);font-size:12px">
                  {{ s.target_modality === 'video' ? '🎬' : '🖼️' }}
                </span>
              </el-option>
            </el-select>
          </el-form-item>

          <el-form-item label="生成类型">
            <div class="type-switcher">
              <button type="button" :class="['type-card', { active: form.task_type === 'image_gen' }]" @click="form.task_type = 'image_gen'">
                <span>🖼️</span>
                <strong>图片生成</strong>
                <small>适合海报、概念图、分镜静帧</small>
              </button>
              <button type="button" :class="['type-card', { active: form.task_type === 'video_gen' }]" @click="form.task_type = 'video_gen'">
                <span>🎬</span>
                <strong>视频生成</strong>
                <small>适合镜头片段、广告短片、动态分镜</small>
              </button>
            </div>
          </el-form-item>

          <el-form-item label="选择模型">
            <el-select v-model="form.model_name" placeholder="选择模型" style="width:100%">
              <el-option v-for="m in availableModels" :key="m.name" :label="`${m.display_name} (${m.version})`" :value="m.name" />
            </el-select>
          </el-form-item>

          <el-form-item label="额外参数 (JSON)">
            <el-input v-model="paramsText" type="textarea" :rows="5" placeholder='{"size": "1024x1024", "style": "cinematic"}' />
          </el-form-item>

          <el-form-item>
            <el-button type="primary" size="large" @click="submitTask" :loading="submitting">
              🚀 提交生成任务
            </el-button>
          </el-form-item>
        </el-form>

        <aside class="gen-preview">
          <div class="preview-orb">{{ form.task_type === 'image_gen' ? 'IMG' : 'VID' }}</div>
          <h3>生成预检</h3>
          <div class="preview-row">
            <span>脚本</span>
            <strong>{{ selectedScript?.title || '未选择' }}</strong>
          </div>
          <div class="preview-row">
            <span>模型</span>
            <strong>{{ selectedModel?.display_name || '未选择' }}</strong>
          </div>
          <div class="preview-row">
            <span>队列</span>
            <strong>{{ form.task_type === 'image_gen' ? 'Image Queue' : 'Video Queue' }}</strong>
          </div>
          <div class="preview-note">任务提交后可在任务中心查看实时日志、进度和最终输出。</div>
        </aside>
      </div>
    </div>
  </Layout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api'
import Layout from './Layout.vue'

const route = useRoute()
const router = useRouter()
const scripts = ref([])
const models = ref([])
const submitting = ref(false)
const paramsText = ref('{}')

const form = reactive({
  script_id: '',
  task_type: 'image_gen',
  model_name: '',
  model_version: 'latest',
  params: {},
})

const availableModels = computed(() => {
  const type = form.task_type === 'image_gen' ? 'image_gen' : 'video_gen'
  return models.value.filter(m => m.model_type === type)
})

const selectedScript = computed(() => scripts.value.find(s => s.id === form.script_id))
const selectedModel = computed(() => models.value.find(m => m.name === form.model_name))

async function fetchData() {
  try {
    const [scriptData, modelData] = await Promise.all([
      api.get('/scripts/'),
      api.get('/models-info/'),
    ])
    scripts.value = scriptData.items
    models.value = modelData

    // 从路由参数预填充
    if (route.query.script_id) form.script_id = Number(route.query.script_id)
    if (route.query.type) form.task_type = route.query.type + '_gen'
  } catch { /* handled */ }
}

async function submitTask() {
  if (!form.script_id) {
    ElMessage.warning('请先选择一个脚本')
    return
  }
  if (!form.model_name) {
    ElMessage.warning('请选择一个生成模型')
    return
  }
  submitting.value = true
  try {
    let params = {}
    try { params = JSON.parse(paramsText.value) } catch { params = {} }
    await api.post('/generation/submit', { ...form, params })
    ElMessage.success('任务已提交，即将跳转到任务中心')
    router.push('/tasks')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '任务提交失败')
  } finally {
    submitting.value = false
  }
}

onMounted(fetchData)
</script>

<style scoped>
.generation-page { max-width: 1180px; }
.generation-hero {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  align-items: flex-start;
  margin-bottom: 18px;
  padding: 24px;
  border-radius: 24px;
  background: linear-gradient(135deg, rgba(124, 92, 255, 0.16), rgba(32, 227, 255, 0.08));
  border: 1px solid var(--border-color);
}
.eyebrow { color: var(--cyan-color); font-size: 12px; letter-spacing: 1.8px; text-transform: uppercase; margin-bottom: 8px; }
.generation-hero h2 { font-size: 30px; margin-bottom: 8px; }
.hero-chip {
  flex: 0 0 auto;
  padding: 10px 14px;
  border-radius: 999px;
  color: var(--cyan-color);
  background: rgba(32, 227, 255, 0.1);
  border: 1px solid rgba(32, 227, 255, 0.22);
  font-size: 12px;
  letter-spacing: 1px;
}
.generation-shell { display: grid; grid-template-columns: 1fr 330px; gap: 18px; }
.gen-form { background: var(--bg-card); padding: 28px; border-radius: 24px; border: 1px solid var(--border-color); box-shadow: var(--shadow-card); }
.type-switcher { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; width: 100%; }
.type-card {
  cursor: pointer;
  text-align: left;
  padding: 18px;
  border-radius: 18px;
  border: 1px solid var(--border-color);
  background: rgba(7, 12, 28, 0.52);
  color: var(--text-primary);
  transition: all .2s ease;
}
.type-card span { display: block; font-size: 28px; margin-bottom: 10px; }
.type-card strong { display: block; margin-bottom: 6px; }
.type-card small { color: var(--text-secondary); line-height: 1.6; }
.type-card.active {
  border-color: rgba(32, 227, 255, 0.55);
  background: linear-gradient(135deg, rgba(124, 92, 255, 0.22), rgba(32, 227, 255, 0.12));
  box-shadow: 0 0 26px rgba(32, 227, 255, 0.14);
}
.gen-preview {
  min-height: 420px;
  padding: 24px;
  border-radius: 24px;
  border: 1px solid var(--border-color);
  background:
    radial-gradient(circle at top, rgba(32, 227, 255, 0.14), transparent 40%),
    rgba(16, 23, 49, 0.72);
  box-shadow: var(--shadow-card);
  backdrop-filter: blur(20px);
}
.preview-orb {
  width: 96px;
  height: 96px;
  border-radius: 32px;
  display: grid;
  place-items: center;
  margin-bottom: 24px;
  background: linear-gradient(135deg, var(--primary-color), var(--cyan-color));
  box-shadow: 0 0 44px rgba(32, 227, 255, 0.28);
  font-weight: 900;
  letter-spacing: 2px;
}
.gen-preview h3 { margin-bottom: 18px; }
.preview-row {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  padding: 14px 0;
  border-bottom: 1px solid var(--border-color);
}
.preview-row span { color: var(--text-muted); }
.preview-row strong { text-align: right; }
.preview-note { margin-top: 22px; color: var(--text-secondary); line-height: 1.8; font-size: 13px; }
@media (max-width: 1100px) {
  .generation-shell { grid-template-columns: 1fr; }
  .type-switcher { grid-template-columns: 1fr; }
}
</style>
