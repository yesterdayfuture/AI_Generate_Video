<template>
  <Layout>
    <div class="workflows-page">
      <div class="page-header">
        <div>
          <h2>工作流</h2>
          <p class="page-desc">创建、编辑并直接执行工作流，也可以查看历史执行结果。</p>
        </div>
        <div class="header-actions">
          <el-button @click="$router.push('/workflow-runs')">执行结果</el-button>
          <el-button type="primary" @click="createWorkflow">+ 新建工作流</el-button>
        </div>
      </div>

      <div v-if="workflows.length === 0" class="empty-state">
        <p>暂无工作流，点击上方按钮创建</p>
      </div>

      <div class="workflow-list">
        <el-card v-for="wf in workflows" :key="wf.id" class="wf-card">
          <h3>{{ wf.name }}</h3>
          <p class="wf-desc">{{ wf.description || '无描述' }}</p>
          <div class="wf-meta">
            <el-tag v-if="wf.is_public" type="success" size="small">公开</el-tag>
            <el-tag v-else size="small">私有</el-tag>
            <span>{{ formatDate(wf.updated_at) }}</span>
          </div>
          <div class="wf-actions">
            <el-button size="small" @click="$router.push(`/workflows/${wf.id}`)">编辑</el-button>
            <el-button size="small" type="success" @click="runWorkflow(wf)" :loading="runningMap[wf.id]">执行</el-button>
            <el-button size="small" type="primary" @click="viewRuns(wf.id)">执行结果</el-button>
            <el-popconfirm title="确定删除？" @confirm="deleteWorkflow(wf.id)">
              <template #reference>
                <el-button size="small" type="danger" text>删除</el-button>
              </template>
            </el-popconfirm>
          </div>
        </el-card>
      </div>
    </div>
  </Layout>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api'
import Layout from './Layout.vue'
const router = useRouter()
const workflows = ref([])
const runningMap = reactive({})

async function fetchWorkflows() {
  try {
    const data = await api.get('/workflows/')
    workflows.value = data.items
  } catch { /* handled */ }
}

async function createWorkflow() {
  try {
    const wf = await api.post('/workflows/', { name: '新工作流', flow_data: { nodes: [], edges: [] } })
    router.push(`/workflows/${wf.id}`)
  } catch { /* handled */ }
}

async function deleteWorkflow(id) {
  try {
    await api.delete(`/workflows/${id}`)
    await fetchWorkflows()
  } catch { /* handled */ }
}

async function runWorkflow(workflow) {
  if (!workflow.flow_data?.nodes?.length) {
    ElMessage.warning('该工作流还没有节点，请先编辑工作流')
    return
  }
  runningMap[workflow.id] = true
  try {
    const run = await api.post(`/workflow-runs/${workflow.id}/run`, {})
    ElMessage.success(`工作流已开始执行，记录 #${run.id}`)
    router.push({ path: '/workflow-runs', query: { workflow_id: workflow.id } })
  } catch { /* handled */ } finally {
    runningMap[workflow.id] = false
  }
}

function viewRuns(workflowId) {
  router.push({ path: '/workflow-runs', query: { workflow_id: workflowId } })
}

function formatDate(d) { return new Date(d).toLocaleString('zh-CN') }

onMounted(fetchWorkflows)
</script>

<style scoped>
.workflows-page { max-width: 1000px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
.workflow-list { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
.wf-card { background: var(--bg-card); border-color: var(--border-color); }
.wf-desc { color: var(--text-secondary); font-size: 14px; margin: 8px 0; }
.wf-meta { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; font-size: 12px; color: var(--text-secondary); }
.wf-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.header-actions { display: flex; gap: 10px; }
.page-desc { margin: 6px 0 0; color: var(--text-secondary); font-size: 13px; }
.empty-state { text-align: center; padding: 80px 0; color: var(--text-secondary); }
</style>
