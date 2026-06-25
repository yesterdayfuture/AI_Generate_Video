<template>
  <Layout>
    <div class="tasks-page">
      <section class="tasks-hero">
        <div class="hero-copy">
          <div class="eyebrow">Task Center / Realtime Pipeline</div>
          <h2 class="page-title">任务中心</h2>
          <p class="page-desc">追踪每一次 AI 生成任务的实时进度、日志与产出。</p>
        </div>
        <div class="hero-stats">
          <div class="stat-pill">
            <span class="stat-label">Total</span>
            <strong>{{ total }}</strong>
          </div>
          <div class="stat-pill accent">
            <span class="stat-label">Live</span>
            <strong>{{ activeStreamId ? 'Streaming' : 'Idle' }}</strong>
          </div>
        </div>
      </section>

      <div class="filter-bar">
        <el-tabs v-model="statusFilter" @tab-change="fetchTasks" class="tech-tabs">
          <el-tab-pane label="全部" name="" />
          <el-tab-pane label="处理中" name="processing" />
          <el-tab-pane label="已完成" name="completed" />
          <el-tab-pane label="失败" name="failed" />
        </el-tabs>
      </div>

      <div v-if="tasks.length === 0" class="empty-state">
        <div class="empty-orb">∅</div>
        <p>暂无任务</p>
        <span>提交生成任务后将在此处实时展示</span>
      </div>

      <div class="task-list">
        <el-card v-for="task in tasks" :key="task.id" class="task-card" shadow="never">
          <div class="task-header">
            <div class="task-info">
              <span class="task-type-badge" :class="task.task_type">
                {{ task.task_type === 'image_gen' ? 'IMG' : 'VID' }}
              </span>
              <el-tag :type="statusTagType(task.status)" effect="dark" round>{{ statusLabel(task.status) }}</el-tag>
              <span class="task-model">{{ task.model_name }}</span>
              <span class="task-id">#{{ task.id }}</span>
            </div>
            <span class="task-time">{{ formatDate(task.created_at) }}</span>
          </div>

          <!-- 进度条 (进行中显示) -->
          <el-progress
            v-if="task.status === 'processing' || task.status === 'pending'"
            :percentage="task.progress"
            :status="task.status === 'processing' ? '' : 'warning'"
            :stroke-width="8"
            style="margin: 14px 0"
          />

          <!-- 错误信息 -->
          <el-alert v-if="task.error_message" :title="task.error_message" type="error" show-icon :closable="false" />

          <!-- 输出预览 -->
          <div v-if="task.output_url" class="output-preview" @click="openMedia(task.output_url)">
            <video v-if="task.task_type === 'video_gen'" :src="task.output_url" controls />
            <img v-else :src="task.output_url" />
            <div class="preview-overlay">点击查看完整内容</div>
          </div>

          <!-- 实时日志面板 -->
          <div v-if="activeStreamId === task.id" class="log-panel">
            <div class="log-panel-head">
              <span class="log-dot live"></span>
              <span>实时日志流</span>
            </div>
            <div v-for="(log, i) in streamLogs" :key="i" :class="['log-line', log.level]">
              <span class="log-time">{{ log.created_at?.slice(11, 19) }}</span>
              <span class="log-level">[{{ log.level }}]</span>
              {{ log.message }}
            </div>
          </div>

          <div class="task-actions">
            <el-button size="small" @click="showDetail(task)">详情</el-button>
            <el-button size="small" v-if="!activeStreamId" @click="startStream(task.id)">实时日志</el-button>
            <el-button size="small" v-else @click="closeStream">关闭日志</el-button>
            <el-button
              size="small" type="primary"
              v-if="task.status === 'completed' || task.status === 'failed' || task.status === 'cancelled'"
              @click="rerunTask(task.id)"
              :loading="rerunningId === task.id"
            >重新运行</el-button>
            <el-popconfirm
              title="确认取消此任务？"
              @confirm="cancelTask(task.id)"
              v-if="task.status === 'processing' || task.status === 'pending'"
            >
              <template #reference>
                <el-button size="small" type="warning" text>取消</el-button>
              </template>
            </el-popconfirm>
            <el-popconfirm
              title="确认删除此任务？此操作不可恢复"
              @confirm="deleteTask(task.id)"
            >
              <template #reference>
                <el-button size="small" type="danger" text>删除</el-button>
              </template>
            </el-popconfirm>
          </div>
        </el-card>
      </div>

      <el-pagination
        v-if="total > pageSize"
        :current-page="currentPage"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next"
        @current-change="page => { currentPage = page; fetchTasks() }"
        style="margin-top: 24px; justify-content: center;"
      />

      <!-- 任务详情对话框 -->
      <el-dialog v-model="detailVisible" title="任务详情" width="700px" destroy-on-close>
        <template v-if="detailTask">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="任务ID">{{ detailTask.id }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="statusTagType(detailTask.status)">{{ statusLabel(detailTask.status) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="生成类型">
              {{ detailTask.task_type === 'image_gen' ? '🖼️ 图片生成' : '🎬 视频生成' }}
            </el-descriptions-item>
            <el-descriptions-item label="模型">{{ detailTask.model_name }} (v{{ detailTask.model_version }})</el-descriptions-item>
            <el-descriptions-item label="脚本ID">{{ detailTask.script_id }}</el-descriptions-item>
            <el-descriptions-item label="进度">{{ detailTask.progress }}%</el-descriptions-item>
            <el-descriptions-item label="创建时间">{{ formatDate(detailTask.created_at) }}</el-descriptions-item>
            <el-descriptions-item label="更新时间">{{ formatDate(detailTask.updated_at) }}</el-descriptions-item>
            <el-descriptions-item v-if="detailTask.completed_at" label="完成时间">{{ formatDate(detailTask.completed_at) }}</el-descriptions-item>
            <el-descriptions-item v-if="detailTask.celery_task_id" label="Celery ID" :span="2">{{ detailTask.celery_task_id }}</el-descriptions-item>
            <el-descriptions-item label="耗时" v-if="detailTask.duration">{{ detailTask.duration }} 秒</el-descriptions-item>
            <el-descriptions-item label="文件大小" v-if="detailTask.file_size">{{ (detailTask.file_size / 1024).toFixed(1) }} KB</el-descriptions-item>
          </el-descriptions>

          <div v-if="detailTask.error_message" style="margin-top:16px">
            <h4>错误信息</h4>
            <el-alert :title="detailTask.error_message" type="error" show-icon :closable="false" />
          </div>

          <div v-if="detailTask.params && Object.keys(detailTask.params).length" style="margin-top:16px">
            <h4>生成参数</h4>
            <pre class="params-pre">{{ JSON.stringify(detailTask.params, null, 2) }}</pre>
          </div>

          <div v-if="detailTask.output_url" style="margin-top:16px">
            <h4>输出预览</h4>
            <video v-if="detailTask.task_type === 'video_gen'" :src="detailTask.output_url" controls style="width:100%;max-height:400px;border-radius:8px" />
            <img v-else :src="detailTask.output_url" style="width:100%;max-height:400px;object-fit:contain;border-radius:8px" />
          </div>

          <div style="margin-top:16px">
            <h4>执行日志 (最近 50 条)</h4>
            <div class="detail-log-panel">
              <div v-if="detailLogs.length === 0" style="color:var(--text-secondary);padding:12px">无日志</div>
              <div v-for="(log, i) in detailLogs" :key="i" :class="['log-line', log.level]">
                <span class="log-time">{{ log.created_at?.slice(11, 19) }}</span>
                <span>[{{ log.level }}]</span>
                {{ log.message }}
              </div>
            </div>
          </div>
        </template>
      </el-dialog>
    </div>
  </Layout>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'
import Layout from './Layout.vue'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const tasks = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)
const statusFilter = ref('')

// SSE streaming
const activeStreamId = ref(null)
const streamLogs = ref([])
let eventSource = null

// Re-run
const rerunningId = ref(null)

// Detail modal
const detailVisible = ref(false)
const detailTask = ref(null)
const detailLogs = ref([])

async function fetchTasks() {
  try {
    const data = await api.get('/generation/', {
      params: { page: currentPage.value, page_size: pageSize.value, status_filter: statusFilter.value },
    })
    tasks.value = data.items
    total.value = data.total
  } catch { /* handled */ }
}

function statusTagType(status) {
  const map = { pending: 'info', processing: 'warning', completed: 'success', failed: 'danger', cancelled: '' }
  return map[status] || ''
}

function statusLabel(status) {
  const map = { pending: '等待中', processing: '处理中', completed: '已完成', failed: '失败', cancelled: '已取消' }
  return map[status] || status
}

function formatDate(d) { return d ? new Date(d).toLocaleString('zh-CN') : '-' }

// ========== SSE Streaming ==========

function startStream(taskId) {
  activeStreamId.value = taskId
  streamLogs.value = []
  const url = `/api/v1/tasks/${taskId}/stream?token=${encodeURIComponent(authStore.accessToken)}`
  eventSource = new EventSource(url)

  eventSource.addEventListener('log', (e) => {
    streamLogs.value.push(JSON.parse(e.data))
  })
  eventSource.addEventListener('status', (e) => {
    const data = JSON.parse(e.data)
    const task = tasks.value.find(t => t.id === taskId)
    if (task) {
      task.status = data.status
      task.progress = data.progress
      task.output_url = data.output_url
      task.error_message = data.error_message
    }
  })
  eventSource.addEventListener('progress', (e) => {
    const data = JSON.parse(e.data)
    const task = tasks.value.find(t => t.id === taskId)
    if (task) task.progress = data.progress
  })
  eventSource.addEventListener('complete', () => {
    closeStream()
    fetchTasks()
  })
  eventSource.addEventListener('error', () => {
    closeStream()
  })
}

function closeStream() {
  if (eventSource) { eventSource.close(); eventSource = null }
  activeStreamId.value = null
  streamLogs.value = []
}

// ========== 任务操作 ==========

async function cancelTask(taskId) {
  try {
    await api.post(`/generation/${taskId}/cancel`)
    ElMessage.success('任务已取消')
    await fetchTasks()
  } catch { /* handled */ }
}

async function rerunTask(taskId) {
  rerunningId.value = taskId
  try {
    await api.post(`/generation/${taskId}/rerun`)
    ElMessage.success('任务已重新提交')
    await fetchTasks()
  } catch { /* handled */ }
  finally { rerunningId.value = null }
}

async function deleteTask(taskId) {
  try {
    await api.delete(`/generation/${taskId}`)
    ElMessage.success('任务已删除')
    await fetchTasks()
  } catch { /* handled */ }
}

async function showDetail(task) {
  detailTask.value = task
  detailVisible.value = true
  // 加载日志
  try {
    detailLogs.value = await api.get(`/generation/${task.id}/logs`)
  } catch {
    detailLogs.value = []
  }
}

function openMedia(url) {
  window.open(url, '_blank')
}

onMounted(fetchTasks)
onUnmounted(() => { if (eventSource) eventSource.close() })
</script>

<style scoped>
.tasks-page { max-width: 1180px; }

.tasks-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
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
.hero-stats { display: flex; gap: 12px; }
.stat-pill {
  padding: 12px 18px;
  border-radius: 16px;
  background: rgba(7, 12, 28, 0.6);
  border: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 100px;
}
.stat-pill.accent {
  border-color: rgba(61, 242, 163, 0.4);
  box-shadow: 0 0 24px rgba(61, 242, 163, 0.12);
}
.stat-label {
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--text-muted);
}
.stat-pill strong { font-size: 18px; color: var(--text-primary); }

.filter-bar {
  padding: 4px 16px;
  border-radius: 18px;
  background: rgba(16, 23, 49, 0.5);
  border: 1px solid var(--border-color);
  margin-bottom: 20px;
}

.task-list { display: flex; flex-direction: column; gap: 16px; }

.task-card {
  position: relative;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 18px;
  overflow: hidden;
  transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
}
.task-card:hover {
  transform: translateY(-2px);
  border-color: var(--border-strong);
  box-shadow: var(--shadow-card);
}
.task-card::before {
  content: '';
  position: absolute;
  left: 0; top: 0; bottom: 0;
  width: 3px;
  background: linear-gradient(180deg, var(--primary-color), var(--cyan-color));
  opacity: 0.7;
}
.task-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
  flex-wrap: wrap;
  gap: 8px;
}
.task-info { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.task-type-badge {
  width: 38px;
  height: 26px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
}
.task-type-badge.image_gen {
  background: rgba(32, 227, 255, 0.16);
  color: var(--cyan-color);
  border: 1px solid rgba(32, 227, 255, 0.3);
}
.task-type-badge.video_gen {
  background: rgba(255, 79, 216, 0.16);
  color: var(--pink-color);
  border: 1px solid rgba(255, 79, 216, 0.3);
}
.task-model { font-size: 13px; color: var(--text-secondary); font-weight: 500; }
.task-id {
  font-size: 12px;
  color: var(--text-muted);
  font-family: 'SF Mono', ui-monospace, monospace;
  padding: 2px 8px;
  border-radius: 6px;
  background: rgba(7, 12, 28, 0.5);
}
.task-time { font-size: 12px; color: var(--text-muted); }
.task-actions { margin-top: 14px; display: flex; gap: 8px; flex-wrap: wrap; }

.output-preview {
  position: relative;
  margin-top: 14px;
  cursor: pointer;
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid var(--border-color);
}
.output-preview video,
.output-preview img {
  width: 100%;
  max-height: 320px;
  object-fit: cover;
  display: block;
  transition: transform 0.4s ease;
}
.output-preview:hover video,
.output-preview:hover img { transform: scale(1.03); }
.preview-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(180deg, transparent 50%, rgba(0, 0, 0, 0.6));
  color: #fff;
  font-size: 13px;
  letter-spacing: 0.08em;
  opacity: 0;
  transition: opacity 0.25s ease;
}
.output-preview:hover .preview-overlay { opacity: 1; }

.log-panel {
  margin-top: 14px;
  background: rgba(5, 8, 20, 0.85);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 14px;
  max-height: 240px;
  overflow-y: auto;
  font-family: 'SF Mono', ui-monospace, monospace;
  font-size: 12px;
}
.log-panel-head {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--text-muted);
  padding-bottom: 8px;
  margin-bottom: 8px;
  border-bottom: 1px solid var(--border-color);
}
.log-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--text-muted);
}
.log-dot.live {
  background: var(--success-color);
  box-shadow: 0 0 12px var(--success-color);
  animation: pulse 1.4s infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}
.log-line {
  padding: 3px 0;
  color: #c8d3f0;
  display: flex;
  gap: 8px;
  align-items: baseline;
}
.log-line.ERROR { color: #ff6b8a; }
.log-line.WARN { color: #ffd93d; }
.log-time { color: #5a6485; flex-shrink: 0; }
.log-level { color: #7c8bb5; flex-shrink: 0; min-width: 56px; }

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
  font-size: 32px;
  color: var(--text-muted);
  background: radial-gradient(circle, rgba(124, 92, 255, 0.18), transparent 70%);
  border: 1px solid var(--border-color);
}
.empty-state p { margin: 0 0 4px 0; font-size: 16px; color: var(--text-primary); }
.empty-state span { font-size: 13px; color: var(--text-muted); }

.params-pre {
  background: rgba(5, 8, 20, 0.85);
  color: #c8d3f0;
  padding: 12px;
  border-radius: 8px;
  font-size: 12px;
  overflow-x: auto;
}
.detail-log-panel {
  background: rgba(5, 8, 20, 0.85);
  border-radius: 8px;
  padding: 12px;
  max-height: 300px;
  overflow-y: auto;
  font-family: 'SF Mono', ui-monospace, monospace;
  font-size: 12px;
}
h4 { margin: 0 0 8px 0; font-size: 14px; color: var(--text-primary); }
</style>
