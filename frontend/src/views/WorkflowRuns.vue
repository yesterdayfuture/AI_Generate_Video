<template>
  <Layout>
    <div class="runs-page">
      <section class="runs-hero">
        <div class="hero-copy">
          <div class="eyebrow">Workflow Runs / Execution Results</div>
          <h2 class="page-title">工作流执行结果</h2>
          <p class="page-desc">查看每次工作流执行的详细结果、日志与产出，支持重新执行历史记录。</p>
        </div>
        <div class="hero-stats">
          <div class="stat-pill">
            <span class="stat-label">Total</span>
            <strong>{{ total }}</strong>
          </div>
          <div class="stat-pill" :class="successClass">
            <span class="stat-label">Success</span>
            <strong>{{ successCount }}</strong>
          </div>
          <div class="stat-pill accent">
            <span class="stat-label">Failed</span>
            <strong>{{ failedCount }}</strong>
          </div>
        </div>
      </section>

      <div class="filter-bar">
        <el-select v-model="filterWorkflowId" placeholder="全部工作流" clearable @change="onFilterChange" style="width:240px">
          <el-option v-for="wf in workflows" :key="wf.id" :label="wf.name" :value="wf.id" />
        </el-select>
        <el-button @click="fetchRuns">刷新</el-button>
      </div>

      <div v-if="runs.length === 0 && !loading" class="empty-state">
        <div class="empty-icon">📊</div>
        <p>暂无执行记录</p>
        <span>前往「工作流」页面编辑并运行工作流</span>
      </div>

      <div class="runs-list" v-loading="loading">
        <el-card v-for="run in runs" :key="run.id" class="run-card" :class="`status-${run.status}`" shadow="never">
          <div class="run-card-head">
            <div class="run-id">
              <span class="run-badge">#{{ run.id }}</span>
              <span class="run-wf-name">{{ getWorkflowName(run.workflow_id) }}</span>
            </div>
            <div class="run-status">
              <span class="status-dot" :class="`dot-${run.status}`"></span>
              <el-tag :type="statusTagType(run.status)" size="small" effect="dark" round>
                {{ statusLabel(run.status) }}
              </el-tag>
            </div>
          </div>

          <div class="run-meta">
            <span class="meta-item">
              <span class="meta-label">耗时</span>
              <strong>{{ run.duration ? run.duration.toFixed(1) + 's' : '-' }}</strong>
            </span>
            <span class="meta-item">
              <span class="meta-label">输出类型</span>
              <strong>{{ outputTypeLabel(run.output_type) }}</strong>
            </span>
            <span class="meta-item">
              <span class="meta-label">创建时间</span>
              <strong>{{ formatDate(run.created_at) }}</strong>
            </span>
          </div>

          <div class="run-output" v-if="run.final_output">
            <div class="output-label">最终输出</div>
            <div class="output-content">
              <img v-if="run.output_type === 'image'" :src="run.final_output" class="output-image" />
              <video v-else-if="run.output_type === 'video'" :src="run.final_output" controls class="output-video" />
              <pre v-else class="output-text">{{ run.final_output }}</pre>
            </div>
          </div>

          <div class="run-error" v-if="run.error_message">
            <span class="error-label">错误信息</span>
            <pre class="error-text">{{ run.error_message }}</pre>
          </div>

          <div class="run-actions">
            <el-button size="small" @click="viewDetail(run)">查看详情</el-button>
            <el-button size="small" type="primary" @click="rerun(run)" :loading="rerunLoading[run.id]">
              重新执行
            </el-button>
            <el-popconfirm title="确定删除此执行记录？" @confirm="deleteRun(run.id)">
              <template #reference>
                <el-button size="small" type="danger" text>删除</el-button>
              </template>
            </el-popconfirm>
          </div>
        </el-card>
      </div>

      <div class="pagination" v-if="total > pageSize">
        <el-pagination
          :current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          @current-change="onPageChange"
        />
      </div>

      <!-- 详情对话框 -->
      <el-dialog v-model="detailVisible" title="执行详情" width="70%" top="5vh">
        <div v-if="currentRun" class="detail-content">
          <div class="detail-actions">
            <el-button @click="goToWorkflowEditor(currentRun.workflow_id)">进入工作流编辑</el-button>
            <el-button type="primary" @click="openOriginalWorkflow(currentRun.workflow_id)">查看原工作流</el-button>
          </div>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="运行 ID">#{{ currentRun.id }}</el-descriptions-item>
            <el-descriptions-item label="工作流">{{ getWorkflowName(currentRun.workflow_id) }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="statusTagType(currentRun.status)" size="small">{{ statusLabel(currentRun.status) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="耗时">{{ currentRun.duration ? currentRun.duration.toFixed(1) + 's' : '-' }}</el-descriptions-item>
            <el-descriptions-item label="输出类型">{{ outputTypeLabel(currentRun.output_type) }}</el-descriptions-item>
            <el-descriptions-item label="创建时间">{{ formatDate(currentRun.created_at) }}</el-descriptions-item>
            <el-descriptions-item label="完成时间" :span="2">{{ currentRun.completed_at ? formatDate(currentRun.completed_at) : '-' }}</el-descriptions-item>
          </el-descriptions>

          <div class="detail-section" v-if="currentRun.error_message">
            <h4>错误信息</h4>
            <pre class="detail-log error">{{ currentRun.error_message }}</pre>
          </div>

          <div class="detail-section" v-if="currentRun.final_output">
            <h4>最终输出</h4>
            <div class="detail-output">
              <img v-if="currentRun.output_type === 'image'" :src="currentRun.final_output" />
              <video v-else-if="currentRun.output_type === 'video'" :src="currentRun.final_output" controls />
              <pre v-else>{{ currentRun.final_output }}</pre>
            </div>
          </div>

          <div class="detail-section">
            <h4>节点执行结果</h4>
            <div class="node-results">
              <div v-for="(res, nid) in currentRun.node_results" :key="nid" class="node-result-item" :class="`nr-${res.status}`">
                <span class="nr-status">{{ nodeStatusIcon(res.status) }}</span>
                <span class="nr-id">节点 #{{ nid }}</span>
                <span class="nr-status-text">{{ res.status }}</span>
                <pre class="nr-output" v-if="res.output">{{ res.output.slice(0, 200) }}{{ res.output.length > 200 ? '...' : '' }}</pre>
                <pre class="nr-error" v-if="res.error">{{ res.error }}</pre>
              </div>
            </div>
          </div>

          <div class="detail-section">
            <h4>执行日志</h4>
            <pre class="detail-log">{{ currentRun.execution_log || '无日志' }}</pre>
          </div>
        </div>
      </el-dialog>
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

const runs = ref([])
const workflows = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)
const filterWorkflowId = ref(route.query.workflow_id ? Number(route.query.workflow_id) : null)
const detailVisible = ref(false)
const currentRun = ref(null)
const rerunLoading = reactive({})

const successCount = computed(() => runs.value.filter(r => r.status === 'completed').length)
const failedCount = computed(() => runs.value.filter(r => r.status === 'failed').length)
const successClass = computed(() => successCount.value > 0 ? 'success' : '')

async function fetchWorkflows() {
  try {
    const data = await api.get('/workflows/')
    workflows.value = data.items
  } catch { /* handled */ }
}

async function fetchRuns() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (filterWorkflowId.value) params.workflow_id = filterWorkflowId.value
    const data = await api.get('/workflow-runs/', { params })
    runs.value = data.items
    total.value = data.total
  } catch { /* handled */ } finally {
    loading.value = false
  }
}

function onPageChange(p) {
  page.value = p
  fetchRuns()
}

function onFilterChange() {
  page.value = 1
  router.replace({
    path: '/workflow-runs',
    query: filterWorkflowId.value ? { workflow_id: filterWorkflowId.value } : {},
  })
  fetchRuns()
}

function getWorkflowName(wfId) {
  const wf = workflows.value.find(w => w.id === wfId)
  return wf ? wf.name : `工作流 #${wfId}`
}

function statusLabel(status) {
  const map = { pending: '等待中', running: '运行中', completed: '已完成', failed: '失败', cancelled: '已取消' }
  return map[status] || status
}

function statusTagType(status) {
  const map = { pending: 'info', running: 'warning', completed: 'success', failed: 'danger', cancelled: 'info' }
  return map[status] || 'info'
}

function outputTypeLabel(type) {
  const map = { text: '文本', image: '图片', video: '视频', '': '-' }
  return map[type] || type || '-'
}

function nodeStatusIcon(status) {
  const map = { running: '⏳', completed: '✅', failed: '❌', pending: '⏸️' }
  return map[status] || '•'
}

function formatDate(dt) {
  if (!dt) return '-'
  const d = new Date(dt)
  return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}:${String(d.getSeconds()).padStart(2,'0')}`
}

function viewDetail(run) {
  currentRun.value = run
  detailVisible.value = true
}

function goToWorkflowEditor(workflowId) {
  if (!workflowId) return
  router.push(`/workflows/${workflowId}`)
}

function openOriginalWorkflow(workflowId) {
  if (!workflowId) return
  const url = router.resolve({ name: 'WorkflowEditor', params: { id: workflowId } }).href
  window.open(url, '_blank')
}

async function rerun(run) {
  rerunLoading[run.id] = true
  try {
    const newRun = await api.post(`/workflow-runs/${run.id}/rerun`)
    ElMessage.success(`已创建新的执行记录 #${newRun.id}`)
    await fetchRuns()
  } catch (e) {
    ElMessage.error('重新执行失败')
  } finally {
    rerunLoading[run.id] = false
  }
}

async function deleteRun(id) {
  try {
    await api.delete(`/workflow-runs/${id}`)
    ElMessage.success('已删除')
    await fetchRuns()
  } catch { /* handled */ }
}

onMounted(async () => {
  await fetchWorkflows()
  await fetchRuns()
})
</script>

<style scoped>
.runs-page { max-width: 1200px; margin: 0 auto; }

.runs-hero {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 28px 32px;
  margin-bottom: 24px;
  border-radius: 24px;
  background:
    linear-gradient(135deg, rgba(124, 92, 255, 0.18), rgba(32, 227, 255, 0.1)),
    rgba(11, 16, 36, 0.6);
  border: 1px solid var(--border-color);
  backdrop-filter: blur(20px);
}
.hero-copy .eyebrow {
  font-size: 11px;
  letter-spacing: 1.5px;
  text-transform: uppercase;
  color: var(--cyan-color);
  margin-bottom: 8px;
}
.page-title {
  font-size: 26px;
  font-weight: 800;
  margin: 0 0 6px;
  background: linear-gradient(135deg, #fff, var(--cyan-color));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.page-desc { color: var(--text-secondary); font-size: 14px; margin: 0; }
.hero-stats { display: flex; gap: 12px; }
.stat-pill {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px 20px;
  border-radius: 16px;
  background: rgba(7, 12, 28, 0.6);
  border: 1px solid var(--border-color);
  min-width: 80px;
}
.stat-pill.success { border-color: rgba(16, 223, 167, 0.4); }
.stat-pill.accent { border-color: rgba(255, 95, 122, 0.4); }
.stat-label { font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; }
.stat-pill strong { font-size: 22px; font-weight: 800; color: var(--text-primary); }

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  align-items: center;
}

.empty-state {
  text-align: center;
  padding: 80px 20px;
  color: var(--text-muted);
}
.empty-icon { font-size: 48px; margin-bottom: 16px; }
.empty-state p { font-size: 18px; color: var(--text-secondary); margin: 0 0 4px; }
.empty-state span { font-size: 13px; }

.runs-list { display: flex; flex-direction: column; gap: 16px; }
.run-card {
  border-radius: 18px;
  background: rgba(11, 16, 36, 0.52);
  border: 1px solid var(--border-color);
  backdrop-filter: blur(18px);
  transition: all 0.25s ease;
  position: relative;
  overflow: hidden;
}
.run-card::before {
  content: '';
  position: absolute;
  left: 0; top: 0; bottom: 0;
  width: 4px;
  background: var(--border-color);
}
.run-card.status-completed::before { background: linear-gradient(180deg, #10dfa7, #20e3ff); }
.run-card.status-failed::before { background: linear-gradient(180deg, #ff5f7a, #ff9a62); }
.run-card.status-running::before { background: linear-gradient(180deg, #ffa940, #ffd666); }
.run-card:hover { transform: translateY(-2px); border-color: rgba(32, 227, 255, 0.3); }

.run-card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}
.run-id { display: flex; align-items: center; gap: 10px; }
.run-badge {
  font-size: 13px;
  font-weight: 800;
  color: var(--cyan-color);
  background: rgba(32, 227, 255, 0.12);
  padding: 3px 10px;
  border-radius: 8px;
  border: 1px solid rgba(32, 227, 255, 0.24);
}
.run-wf-name { font-size: 15px; font-weight: 700; color: var(--text-primary); }
.run-status { display: flex; align-items: center; gap: 8px; }
.status-dot { width: 8px; height: 8px; border-radius: 999px; }
.dot-pending { background: #909399; }
.dot-running { background: #ffa940; box-shadow: 0 0 12px #ffa940; animation: pulse 1.2s infinite; }
.dot-completed { background: #10dfa7; box-shadow: 0 0 12px #10dfa7; }
.dot-failed { background: #ff5f7a; box-shadow: 0 0 12px #ff5f7a; }
.dot-cancelled { background: #909399; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }

.run-meta {
  display: flex;
  gap: 24px;
  padding: 12px 0;
  border-top: 1px solid var(--border-color);
  border-bottom: 1px solid var(--border-color);
  margin-bottom: 14px;
}
.meta-item { display: flex; flex-direction: column; gap: 2px; }
.meta-label { font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.8px; }
.meta-item strong { font-size: 14px; color: var(--text-primary); }

.run-output { margin-bottom: 14px; }
.output-label {
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 8px;
  text-transform: uppercase;
  letter-spacing: 1px;
}
.output-content {
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--border-color);
  background: rgba(7, 12, 28, 0.4);
}
.output-image { max-width: 100%; display: block; }
.output-video { max-width: 100%; display: block; }
.output-text {
  padding: 14px;
  margin: 0;
  font-size: 13px;
  color: var(--text-primary);
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 200px;
  overflow-y: auto;
}

.run-error {
  margin-bottom: 14px;
  padding: 12px;
  border-radius: 12px;
  background: rgba(255, 95, 122, 0.08);
  border: 1px solid rgba(255, 95, 122, 0.3);
}
.error-label { font-size: 12px; color: var(--danger-color); font-weight: 600; }
.error-text {
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--danger-color);
  white-space: pre-wrap;
}

.run-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  flex-wrap: wrap;
}

.pagination { margin-top: 24px; display: flex; justify-content: center; }

/* 详情对话框 */
.detail-content { padding: 0 8px; }
.detail-actions {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.detail-section { margin-top: 20px; }
.detail-section h4 {
  font-size: 14px;
  color: var(--text-secondary);
  margin: 0 0 10px;
  letter-spacing: 0.5px;
}
.detail-log {
  padding: 14px;
  background: rgba(7, 12, 28, 0.6);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  font-size: 12px;
  color: var(--text-secondary);
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 300px;
  overflow-y: auto;
  margin: 0;
  font-family: 'SF Mono', 'Fira Code', monospace;
}
.detail-log.error { color: var(--danger-color); background: rgba(255, 95, 122, 0.08); }
.detail-output img, .detail-output video { max-width: 100%; border-radius: 12px; }
.detail-output pre {
  padding: 14px;
  background: rgba(7, 12, 28, 0.6);
  border-radius: 12px;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 300px;
  overflow-y: auto;
}

.node-results { display: flex; flex-direction: column; gap: 8px; }
.node-result-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 10px;
  background: rgba(7, 12, 28, 0.4);
  border: 1px solid var(--border-color);
  flex-wrap: wrap;
}
.nr-completed { border-color: rgba(16, 223, 167, 0.3); }
.nr-failed { border-color: rgba(255, 95, 122, 0.3); }
.nr-running { border-color: rgba(255, 169, 64, 0.3); }
.nr-status { font-size: 16px; }
.nr-id { font-weight: 700; color: var(--text-primary); font-size: 13px; }
.nr-status-text { font-size: 12px; color: var(--text-muted); }
.nr-output, .nr-error {
  flex-basis: 100%;
  margin: 6px 0 0;
  font-size: 12px;
  color: var(--text-secondary);
  white-space: pre-wrap;
  word-break: break-word;
  font-family: 'SF Mono', 'Fira Code', monospace;
}
.nr-error { color: var(--danger-color); }
</style>
