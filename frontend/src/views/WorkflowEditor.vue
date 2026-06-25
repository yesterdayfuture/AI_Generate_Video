<template>
  <Layout>
    <div class="workflow-editor">
      <div class="editor-header">
        <el-button text @click="$router.push('/workflows')">← 返回</el-button>
        <div class="editor-title">
          <el-input v-model="workflowName" size="small" style="width:200px" />
          <el-button size="small" @click="$router.push('/workflow-runs')">执行结果</el-button>
          <el-button size="small" type="primary" @click="saveWorkflow" :loading="saving">保存</el-button>
          <el-button size="small" type="success" @click="runWorkflow" :loading="running">▶ 运行</el-button>
        </div>
      </div>

      <div class="flow-container">
        <div class="node-palette">
          <div class="palette-title">节 点</div>
          <div
            v-for="nodeType in nodeTypes"
            :key="nodeType.type"
            class="palette-node"
            draggable="true"
            @dragstart="onDragStart($event, nodeType)"
          >
            <span class="node-icon">{{ nodeType.icon }}</span>
            <span>{{ nodeType.label }}</span>
          </div>
          <div class="palette-tip">拖拽节点到画布，点击节点配置参数，从输出端口拖到输入端口建立连接</div>
        </div>

        <div
          class="flow-canvas"
          ref="canvasRef"
          @drop="onDrop"
          @dragover.prevent
          @dragenter.prevent
          @mousemove="onCanvasMouseMove"
          @mousedown.self="selectedNodeId = null"
        >
          <!-- 渲染节点 -->
          <div
            v-for="node in nodes"
            :key="node.id"
            class="flow-node"
            :style="{ left: node.x + 'px', top: node.y + 'px' }"
            :class="{ selected: selectedNodeId === node.id, running: runningNodeId === node.id, done: doneNodeIds.has(node.id) }"
            @mousedown.stop="selectNode(node.id); startDragNode($event, node)"
          >
            <div class="node-header">
              <span>{{ node.label }}</span>
              <button class="node-close" @click="removeNode(node.id)">×</button>
            </div>
            <div class="node-ports">
              <div
                class="port input-port"
                :class="{ 'port-active': connectingFrom !== null && connectingFrom !== node.id }"
                @mousedown.stop
                @mouseup.stop="completeConnection(node.id)"
              >▶ 输入</div>
              <div
                class="port output-port"
                :class="{ 'port-connecting': connectingFrom === node.id }"
                @mousedown.stop="startConnection(node.id, $event)"
              > 输出 ▶</div>
            </div>
            <div class="node-status" v-if="runningNodeId === node.id">运行中...</div>
            <div class="node-status done" v-else-if="doneNodeIds.has(node.id)">✓ 完成</div>
          </div>

          <!-- 渲染连线 -->
          <svg class="edges-svg" v-if="edges.length > 0 || connectingFrom !== null">
            <defs>
              <marker id="arrowhead" markerWidth="10" markerHeight="7"
                refX="10" refY="3.5" orient="auto">
                <polygon points="0 0, 10 3.5, 0 7" fill="#6C5CE7" />
              </marker>
            </defs>
            <line
              v-for="edge in edges"
              :key="edge.id"
              :x1="edge.sourceX" :y1="edge.sourceY"
              :x2="edge.targetX" :y2="edge.targetY"
              stroke="#6C5CE7" stroke-width="2"
              marker-end="url(#arrowhead)" />
            <line
              v-if="connectingFrom !== null"
              :x1="previewLine.x1" :y1="previewLine.y1"
              :x2="previewLine.x2" :y2="previewLine.y2"
              stroke="#a29bfe" stroke-width="2"
              stroke-dasharray="5,5"
              marker-end="url(#arrowhead)" />
          </svg>

          <div class="canvas-hint" v-if="connectingFrom !== null">
            释放鼠标到目标节点的「输入」端口以建立连接，按 Esc 取消
          </div>
          <div class="canvas-empty" v-if="nodes.length === 0">
            从左侧拖拽节点到此处开始编排
          </div>
        </div>

        <!-- 节点配置面板 -->
        <div class="config-panel" v-if="selectedNode">
          <div class="config-header">
            <span class="config-icon">{{ selectedNodeType?.icon }}</span>
            <h4>{{ selectedNode.label }} 配置</h4>
            <button class="config-close" @click="selectedNodeId = null">×</button>
          </div>
          <div class="config-body">
            <!-- 文本输入 -->
            <template v-if="selectedNode.type === 'text_input'">
              <el-form label-position="top" size="small">
                <el-form-item label="输入文本">
                  <el-input
                    v-model="selectedNode.params.text"
                    type="textarea"
                    :rows="6"
                    placeholder="请输入原始文本内容..."
                  />
                </el-form-item>
              </el-form>
            </template>

            <!-- LLM 润色 -->
            <template v-else-if="selectedNode.type === 'llm_polish'">
              <el-form label-position="top" size="small">
                <el-form-item label="选择模型">
                  <el-select v-model="selectedNode.params.model_id" placeholder="选择 LLM 模型" style="width:100%">
                    <el-option v-for="m in llmModels" :key="m.id" :label="m.display_name || m.name" :value="m.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="选择提示词">
                  <el-select v-model="selectedNode.params.prompt_id" placeholder="选择提示词模板" style="width:100%">
                    <el-option v-for="p in prompts" :key="p.id" :label="p.name" :value="p.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="温度">
                  <el-slider v-model="selectedNode.params.temperature" :min="0" :max="2" :step="0.1" />
                </el-form-item>
              </el-form>
            </template>

            <!-- 图片生成 -->
            <template v-else-if="selectedNode.type === 'image_gen'">
              <el-form label-position="top" size="small">
                <el-form-item label="选择模型">
                  <el-select v-model="selectedNode.params.model_id" placeholder="选择图片模型" style="width:100%">
                    <el-option v-for="m in imageModels" :key="m.id" :label="m.display_name || m.name" :value="m.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="图片尺寸">
                  <el-select v-model="selectedNode.params.size" style="width:100%">
                    <el-option label="1024x1024 (方形)" value="1024x1024" />
                    <el-option label="1792x1024 (横版)" value="1792x1024" />
                    <el-option label="1024x1792 (竖版)" value="1024x1792" />
                  </el-select>
                </el-form-item>
                <el-form-item label="生成数量">
                  <el-input-number v-model="selectedNode.params.n" :min="1" :max="4" />
                </el-form-item>
              </el-form>
            </template>

            <!-- 视频生成 -->
            <template v-else-if="selectedNode.type === 'video_gen'">
              <el-form label-position="top" size="small">
                <el-form-item label="选择模型">
                  <el-select v-model="selectedNode.params.model_id" placeholder="选择视频模型" style="width:100%">
                    <el-option v-for="m in videoModels" :key="m.id" :label="m.display_name || m.name" :value="m.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="视频时长(秒)">
                  <el-input-number v-model="selectedNode.params.duration" :min="3" :max="60" />
                </el-form-item>
              </el-form>
            </template>

            <!-- 结果输出 -->
            <template v-else-if="selectedNode.type === 'output'">
              <div class="config-tip">该节点用于展示工作流最终结果，无需配置参数。</div>
            </template>
          </div>
        </div>

        <!-- 运行结果面板 -->
        <div class="config-panel" v-else-if="runLogs.length > 0">
          <div class="config-header">
            <span class="config-icon">📊</span>
            <h4>运行日志</h4>
            <button class="config-close" @click="clearRunLogs">×</button>
          </div>
          <div class="config-body">
            <div class="run-logs">
              <div v-for="(log, i) in runLogs" :key="i" class="log-line" :class="log.level">
                <span class="log-time">{{ log.time }}</span>
                <span class="log-msg">{{ log.msg }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </Layout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'
import Layout from './Layout.vue'

const route = useRoute()
const workflowId = ref(route.params.id)
const workflowName = ref('未命名工作流')
const saving = ref(false)
const running = ref(false)
const selectedNodeId = ref(null)
const canvasRef = ref(null)
let nodeIdCounter = 0

const nodes = reactive([])
const edges = reactive([])

// 运行状态
const runningNodeId = ref(null)
const doneNodeIds = reactive(new Set())
const runLogs = reactive([])

// 模型与提示词
const allModels = ref([])
const prompts = ref([])

const llmModels = computed(() => allModels.value.filter(m => m.model_type === 'llm'))
const imageModels = computed(() => allModels.value.filter(m => m.model_type === 'image_gen'))
const videoModels = computed(() => allModels.value.filter(m => m.model_type === 'video_gen'))

const selectedNode = computed(() => nodes.find(n => n.id === selectedNodeId.value))
const selectedNodeType = computed(() => nodeTypes.find(t => t.type === selectedNode.value?.type))

const nodeTypes = [
  { type: 'text_input', label: '文本输入', icon: '📝' },
  { type: 'llm_polish', label: 'LLM 润色', icon: '🤖' },
  { type: 'image_gen', label: '图片生成', icon: '🖼️' },
  { type: 'video_gen', label: '视频生成', icon: '🎬' },
  { type: 'output', label: '结果输出', icon: '📤' },
]

async function loadModels() {
  try {
    const [models, promptList] = await Promise.all([
      api.get('/models-info'),
      api.get('/models-info/prompts'),
    ])
    allModels.value = models
    prompts.value = promptList
  } catch { /* ignore */ }
}

// 拖拽添加节点
function onDragStart(e, nodeType) {
  e.dataTransfer.setData('nodeType', JSON.stringify(nodeType))
  e.dataTransfer.effectAllowed = 'copy'
}

function onDrop(e) {
  e.preventDefault()
  const data = e.dataTransfer.getData('nodeType')
  if (!data || !canvasRef.value) return
  const canvasRect = canvasRef.value.getBoundingClientRect()
  const nodeType = JSON.parse(data)
  const defaultParams = {
    text_input: { text: '' },
    llm_polish: { model_id: llmModels.value[0]?.id, prompt_id: null, temperature: 0.7 },
    image_gen: { model_id: imageModels.value[0]?.id, size: '1024x1024', n: 1 },
    video_gen: { model_id: videoModels.value[0]?.id, duration: 5 },
    output: {},
  }[nodeType.type] || {}
  nodes.push({
    id: ++nodeIdCounter,
    type: nodeType.type,
    label: nodeType.label,
    x: e.clientX - canvasRect.left - 60,
    y: e.clientY - canvasRect.top - 20,
    params: defaultParams,
  })
  selectedNodeId.value = nodeIdCounter
}

// 拖拽移动节点
let draggingNode = null
let dragOffset = { x: 0, y: 0 }

function selectNode(id) { selectedNodeId.value = id }

function startDragNode(e, node) {
  draggingNode = node
  dragOffset = { x: e.clientX - node.x, y: e.clientY - node.y }
  const onMove = (ev) => {
    if (!draggingNode) return
    draggingNode.x = ev.clientX - dragOffset.x
    draggingNode.y = ev.clientY - dragOffset.y
    updateEdgePositions()
  }
  const onUp = () => {
    draggingNode = null
    document.removeEventListener('mousemove', onMove)
    document.removeEventListener('mouseup', onUp)
  }
  document.addEventListener('mousemove', onMove)
  document.addEventListener('mouseup', onUp)
}

function removeNode(id) {
  const idx = nodes.findIndex(n => n.id === id)
  if (idx !== -1) nodes.splice(idx, 1)
  const newEdges = edges.filter(e => e.source !== id && e.target !== id)
  edges.splice(0, edges.length, ...newEdges)
  if (selectedNodeId.value === id) selectedNodeId.value = null
}

// 连线
const connectingFrom = ref(null)
const previewLine = reactive({ x1: 0, y1: 0, x2: 0, y2: 0 })

const NODE_WIDTH = 150
const NODE_PORT_OFFSET_Y = 42

function startConnection(nodeId, e) {
  const node = nodes.find(n => n.id === nodeId)
  if (!node) return
  connectingFrom.value = nodeId
  previewLine.x1 = node.x + NODE_WIDTH
  previewLine.y1 = node.y + NODE_PORT_OFFSET_Y
  previewLine.x2 = e.clientX
  previewLine.y2 = e.clientY

  const onGlobalUp = () => {
    if (connectingFrom.value !== null) connectingFrom.value = null
    document.removeEventListener('mouseup', onGlobalUp)
    document.removeEventListener('keydown', onEsc)
  }
  const onEsc = (ev) => {
    if (ev.key === 'Escape') {
      connectingFrom.value = null
      document.removeEventListener('mouseup', onGlobalUp)
      document.removeEventListener('keydown', onEsc)
    }
  }
  document.addEventListener('mouseup', onGlobalUp)
  document.addEventListener('keydown', onEsc)
}

function onCanvasMouseMove(e) {
  if (connectingFrom.value === null) return
  const rect = canvasRef.value.getBoundingClientRect()
  previewLine.x2 = e.clientX - rect.left
  previewLine.y2 = e.clientY - rect.top
}

function completeConnection(targetNodeId) {
  if (connectingFrom.value === null) return
  const sourceNodeId = connectingFrom.value
  connectingFrom.value = null
  if (sourceNodeId === targetNodeId) return
  const exists = edges.some(e => e.source === sourceNodeId && e.target === targetNodeId)
  if (exists) return
  edges.push({
    id: Date.now(),
    source: sourceNodeId,
    target: targetNodeId,
    sourceX: 0, sourceY: 0, targetX: 0, targetY: 0,
  })
  updateEdgePositions()
}

function updateEdgePositions() {
  edges.forEach(edge => {
    const srcNode = nodes.find(n => n.id === edge.source)
    const tgtNode = nodes.find(n => n.id === edge.target)
    if (srcNode) {
      edge.sourceX = srcNode.x + NODE_WIDTH
      edge.sourceY = srcNode.y + NODE_PORT_OFFSET_Y
    }
    if (tgtNode) {
      edge.targetX = tgtNode.x
      edge.targetY = tgtNode.y + NODE_PORT_OFFSET_Y
    }
  })
}

async function saveWorkflow() {
  saving.value = true
  try {
    updateEdgePositions()
    await api.patch(`/workflows/${workflowId.value}`, {
      name: workflowName.value,
      flow_data: { nodes: [...nodes], edges: [...edges] },
    })
    ElMessage.success('工作流已保存')
  } catch (e) {
    ElMessage.error('保存失败')
  } finally { saving.value = false }
}

async function loadWorkflow() {
  try {
    const wf = await api.get(`/workflows/${workflowId.value}`)
    workflowName.value = wf.name
    if (wf.flow_data?.nodes) {
      nodes.splice(0, nodes.length, ...wf.flow_data.nodes)
    }
    if (wf.flow_data?.edges) {
      edges.splice(0, edges.length, ...wf.flow_data.edges)
    }
    const maxId = nodes.reduce((max, n) => Math.max(max, n.id), 0)
    nodeIdCounter = maxId
    updateEdgePositions()
  } catch { /* handled */ }
}

// ===== 工作流运行（调用后端 API） =====
function addLog(level, msg) {
  const now = new Date()
  const time = `${String(now.getHours()).padStart(2,'0')}:${String(now.getMinutes()).padStart(2,'0')}:${String(now.getSeconds()).padStart(2,'0')}`
  runLogs.push({ level, msg, time })
}

function clearRunLogs() {
  runLogs.splice(0, runLogs.length)
}

async function runWorkflow() {
  if (nodes.length === 0) {
    ElMessage.warning('请先添加节点')
    return
  }
  try {
    await ElMessageBox.confirm(
      '将保存工作流并提交到后端执行，执行结果可在「执行结果」页面查看。是否继续？',
      '运行工作流',
      { type: 'info' }
    )
  } catch { return }

  running.value = true
  runLogs.splice(0, runLogs.length)
  doneNodeIds.clear()

  try {
    // 1. 先保存工作流（确保后端 flow_data 最新）
    addLog('info', '保存工作流...')
    updateEdgePositions()
    await api.patch(`/workflows/${workflowId.value}`, {
      name: workflowName.value,
      flow_data: { nodes: [...nodes], edges: [...edges] },
    })
    addLog('success', '工作流已保存')

    // 2. 提交运行
    addLog('info', '提交工作流到后端执行...')
    const run = await api.post(`/workflow-runs/${workflowId.value}/run`, {})
    addLog('info', `已创建执行记录 #${run.id}，状态: ${run.status}`)

    // 3. 轮询执行状态
    const runId = run.id
    let lastLogLen = 0
    while (true) {
      await new Promise(r => setTimeout(r, 1500))
      const latest = await api.get(`/workflow-runs/${runId}`)

      // 增量输出日志
      if (latest.execution_log) {
        const lines = latest.execution_log.split('\n')
        for (let i = lastLogLen; i < lines.length; i++) {
          if (lines[i].trim()) addLog('info', lines[i])
        }
        lastLogLen = lines.length
      }

      // 更新节点状态
      if (latest.node_results) {
        for (const [nid, res] of Object.entries(latest.node_results)) {
          const numId = Number(nid)
          if (res.status === 'running') runningNodeId.value = numId
          else if (res.status === 'completed') doneNodeIds.add(numId)
        }
      }

      if (latest.status === 'completed') {
        runningNodeId.value = null
        addLog('success', `工作流执行完成，耗时 ${latest.duration.toFixed(1)}s`)
        if (latest.final_output) {
          addLog('success', `最终输出: ${latest.final_output.slice(0, 100)}${latest.final_output.length > 100 ? '...' : ''}`)
        }
        ElMessage.success('工作流执行完成，可在「执行结果」页面查看详情')
        break
      }
      if (latest.status === 'failed') {
        runningNodeId.value = null
        addLog('error', `执行失败: ${latest.error_message}`)
        ElMessage.error('工作流执行失败: ' + latest.error_message)
        break
      }
    }
  } catch (e) {
    addLog('error', e.message || '执行失败')
    ElMessage.error(e.message || '执行失败')
  } finally {
    running.value = false
    runningNodeId.value = null
  }
}

onMounted(async () => {
  await loadModels()
  await loadWorkflow()
})
</script>

<style scoped>
.workflow-editor { max-width: 100%; height: calc(100vh - 64px); display: flex; flex-direction: column; }
.editor-header { display: flex; justify-content: space-between; align-items: center; padding: 0 0 16px 0; }
.editor-title { display: flex; align-items: center; gap: 12px; }
.flow-container { display: flex; flex: 1; gap: 0; overflow: hidden; }
.node-palette {
  width: 180px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 12px;
  flex-shrink: 0;
  overflow-y: auto;
}
.palette-title { font-weight: 600; margin-bottom: 12px; color: var(--text-secondary); font-size: 12px; text-transform: uppercase; }
.palette-node {
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--bg-dark);
  margin-bottom: 8px;
  cursor: grab;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  transition: background 0.2s;
}
.palette-node:hover { background: rgba(108, 92, 231, 0.2); }
.palette-node:active { cursor: grabbing; }
.node-icon { font-size: 16px; }
.palette-tip {
  margin-top: 12px;
  padding: 10px;
  background: rgba(108, 92, 231, 0.1);
  border-radius: 6px;
  font-size: 11px;
  color: var(--text-secondary);
  line-height: 1.6;
}
.flow-canvas {
  flex: 1;
  background: var(--bg-dark);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  margin-left: 12px;
  position: relative;
  overflow: hidden;
  min-height: 500px;
}
.canvas-empty {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  color: var(--text-secondary);
  font-size: 14px;
  opacity: 0.5;
}
.flow-node {
  position: absolute;
  width: 150px;
  background: var(--bg-card);
  border: 2px solid var(--border-color);
  border-radius: 10px;
  cursor: move;
  z-index: 10;
  transition: border-color 0.2s, box-shadow 0.2s;
}
.flow-node.selected { border-color: var(--primary-color); box-shadow: 0 0 12px rgba(108, 92, 231, 0.4); }
.flow-node.running { border-color: #f39c12; box-shadow: 0 0 16px rgba(243, 156, 18, 0.6); animation: pulse-run 1s infinite; }
.flow-node.done { border-color: #2ecc71; }
@keyframes pulse-run { 0%, 100% { box-shadow: 0 0 8px rgba(243, 156, 18, 0.4); } 50% { box-shadow: 0 0 20px rgba(243, 156, 18, 0.8); } }
.node-header {
  padding: 6px 10px;
  border-bottom: 1px solid var(--border-color);
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  font-weight: 600;
}
.node-close { background: none; border: none; color: #ff6b6b; cursor: pointer; font-size: 14px; }
.node-ports { padding: 6px 10px; }
.port { font-size: 10px; padding: 4px 8px; margin: 2px 0; border-radius: 4px; cursor: crosshair; user-select: none; transition: all 0.2s; }
.input-port { background: rgba(76, 175, 80, 0.2); color: #4caf50; }
.output-port { background: rgba(108, 92, 231, 0.2); color: #a29bfe; text-align: right; }
.port:hover { transform: scale(1.05); box-shadow: 0 0 8px rgba(162, 155, 254, 0.5); }
.port-active { background: rgba(76, 175, 80, 0.4); animation: pulse-port 1s infinite; }
.port-connecting { background: rgba(108, 92, 231, 0.5); box-shadow: 0 0 10px rgba(162, 155, 254, 0.8); }
@keyframes pulse-port { 0%, 100% { box-shadow: 0 0 4px rgba(76, 175, 80, 0.5); } 50% { box-shadow: 0 0 12px rgba(76, 175, 80, 0.9); } }
.node-status {
  padding: 4px 10px;
  font-size: 10px;
  color: #f39c12;
  border-top: 1px solid var(--border-color);
}
.node-status.done { color: #2ecc71; }
.canvas-hint {
  position: absolute;
  bottom: 16px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(108, 92, 231, 0.9);
  color: #fff;
  padding: 8px 16px;
  border-radius: 20px;
  font-size: 12px;
  z-index: 20;
  white-space: nowrap;
}
.edges-svg {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 5;
}
/* 配置面板 */
.config-panel {
  width: 300px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  margin-left: 12px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.config-header {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  gap: 8px;
}
.config-header h4 { margin: 0; flex: 1; font-size: 14px; }
.config-icon { font-size: 18px; }
.config-close { background: none; border: none; color: var(--text-secondary); cursor: pointer; font-size: 18px; }
.config-body { padding: 16px; overflow-y: auto; flex: 1; }
.config-tip {
  padding: 12px;
  background: rgba(108, 92, 231, 0.1);
  border-radius: 6px;
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.6;
}
/* 运行日志 */
.run-logs {
  font-family: 'Courier New', monospace;
  font-size: 11px;
  line-height: 1.8;
}
.log-line { display: flex; gap: 8px; padding: 2px 0; }
.log-time { color: var(--text-secondary); flex-shrink: 0; }
.log-msg { word-break: break-all; }
.log-line.info .log-msg { color: var(--text-primary); }
.log-line.success .log-msg { color: #2ecc71; }
.log-line.error .log-msg { color: #ff6b6b; }
</style>
