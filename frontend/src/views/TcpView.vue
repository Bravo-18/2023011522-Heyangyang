<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Connection,
  Refresh,
  VideoPlay,
  DArrowRight,
  Link,
  SwitchButton,
  Rank,
  Monitor,
} from '@element-plus/icons-vue'
import { getTcpState, resetTcp, startHandshake, startTeardown } from '@/api/tcp'

const router = useRouter()

function handleBack() {
  router.push('/home')
}

const NODE_W = 140
const NODE_H = 110

const loading = ref(false)
const running = ref(false)
const autoPlaying = ref(false)
const mode = ref('') // handshake | teardown
const steps = ref([])
const currentStepIndex = ref(-1)
const finalResult = ref('')
const connectionStatus = ref('idle')

const topologyRef = ref(null)
let autoTimer = null

// 可拖动节点位置
const nodePos = ref({
  client: { x: 80, y: 160 },
  server: { x: 480, y: 160 },
})

// 可拖动面板位置（相对拓扑容器）
const panelPos = ref({
  legend: { x: 16, y: 16 },
  packetInfo: { x: 16, y: 280 },
})

const dragging = ref(null) // { type: 'node'|'panel', id, offsetX, offsetY }

const clientState = computed(() => {
  if (currentStepIndex.value >= 0 && steps.value[currentStepIndex.value]) {
    return steps.value[currentStepIndex.value].clientState
  }
  return liveClientState.value
})

const serverState = computed(() => {
  if (currentStepIndex.value >= 0 && steps.value[currentStepIndex.value]) {
    return steps.value[currentStepIndex.value].serverState
  }
  return liveServerState.value
})

const liveClientState = ref('CLOSED')
const liveServerState = ref('LISTEN')

const currentStep = computed(() => {
  if (currentStepIndex.value < 0 || currentStepIndex.value >= steps.value.length) {
    return null
  }
  return steps.value[currentStepIndex.value]
})

const visibleSteps = computed(() => {
  if (currentStepIndex.value < 0) return []
  return steps.value.slice(0, currentStepIndex.value + 1)
})

const isFinished = computed(
  () => steps.value.length > 0 && currentStepIndex.value >= steps.value.length - 1,
)

const canNext = computed(() => running.value && !isFinished.value && steps.value.length > 0)

const canHandshake = computed(
  () => !loading.value && !running.value && connectionStatus.value === 'idle',
)

const canTeardown = computed(
  () => !loading.value && !running.value && connectionStatus.value === 'established',
)

const STATE_COLORS = {
  CLOSED: '#909399',
  LISTEN: '#E6A23C',
  'SYN-SENT': '#409EFF',
  'SYN-RCVD': '#409EFF',
  ESTABLISHED: '#67C23A',
  'FIN-WAIT-1': '#F56C6C',
  'FIN-WAIT-2': '#F56C6C',
  'CLOSE-WAIT': '#E6A23C',
  'LAST-ACK': '#F56C6C',
  'TIME-WAIT': '#909399',
}

function stateColor(state) {
  return STATE_COLORS[state] ?? '#606266'
}

function nodeCenter(id) {
  const p = nodePos.value[id]
  return { x: p.x + NODE_W / 2, y: p.y + NODE_H / 2 }
}

const linkPath = computed(() => {
  const c = nodeCenter('client')
  const s = nodeCenter('server')
  return { x1: c.x, y1: c.y, x2: s.x, y2: s.y }
})

const animationProgress = ref(0)
let animationTimer = null

function startPacketAnimation() {
  stopPacketAnimation()
  animationProgress.value = 0
  const duration = 2500
  const startTime = Date.now()
  
  animationTimer = setInterval(() => {
    const elapsed = Date.now() - startTime
    animationProgress.value = Math.min(elapsed / duration, 1)
    
    if (animationProgress.value >= 1) {
      stopPacketAnimation()
    }
  }, 16)
}

function stopPacketAnimation() {
  if (animationTimer) {
    clearInterval(animationTimer)
    animationTimer = null
  }
}

const packetDot = computed(() => {
  const step = currentStep.value
  if (!step || step.direction === 'local' || step.from === step.to) return null

  const from = step.from === 'client' ? nodeCenter('client') : nodeCenter('server')
  const to = step.to === 'client' ? nodeCenter('client') : nodeCenter('server')
  const t = animationProgress.value
  
  // 根据文字长度计算矩形尺寸（每个字符约8px，加上左右padding 16px）
  const charWidth = 8
  const padding = 16
  const rectWidth = Math.max(step.packet.length * charWidth + padding, 48)
  const rectHeight = 28
  
  return {
    x: from.x + (to.x - from.x) * t,
    y: from.y + (to.y - from.y) * t,
    label: step.packet,
    color: step.packet.includes('FIN')
      ? '#F56C6C'
      : step.packet.includes('SYN')
        ? '#409EFF'
        : '#67C23A',
    fromX: from.x,
    fromY: from.y,
    toX: to.x,
    toY: to.y,
    rectWidth,
    rectHeight,
  }
})

const linkActive = computed(() => {
  const step = currentStep.value
  return step && step.from !== step.to && step.direction !== 'local'
})

function clamp(val, min, max) {
  return Math.max(min, Math.min(max, val))
}

function onPointerDown(type, id, e) {
  if (e.button !== 0) return
  e.preventDefault()
  const rect = topologyRef.value.getBoundingClientRect()
  const pos = type === 'node' ? nodePos.value[id] : panelPos.value[id]
  dragging.value = {
    type,
    id,
    offsetX: e.clientX - rect.left - pos.x,
    offsetY: e.clientY - rect.top - pos.y,
  }
  document.addEventListener('pointermove', onPointerMove)
  document.addEventListener('pointerup', onPointerUp)
}

function onPointerMove(e) {
  if (!dragging.value || !topologyRef.value) return
  const rect = topologyRef.value.getBoundingClientRect()
  const w = typeWidth(dragging.value)
  const h = typeHeight(dragging.value)
  const x = clamp(e.clientX - rect.left - dragging.value.offsetX, 0, rect.width - w)
  const y = clamp(e.clientY - rect.top - dragging.value.offsetY, 0, rect.height - h)

  if (dragging.value.type === 'node') {
    nodePos.value[dragging.value.id] = { x, y }
  } else {
    panelPos.value[dragging.value.id] = { x, y }
  }
}

function typeWidth(d) {
  if (d.type === 'node') return NODE_W
  if (d.id === 'legend') return 200
  return 260
}

function typeHeight(d) {
  if (d.type === 'node') return NODE_H
  if (d.id === 'legend') return 72
  return 56
}

function onPointerUp() {
  dragging.value = null
  document.removeEventListener('pointermove', onPointerMove)
  document.removeEventListener('pointerup', onPointerUp)
}

function stopAutoPlay() {
  autoPlaying.value = false
  if (autoTimer) {
    clearInterval(autoTimer)
    autoTimer = null
  }
}

function applyStep(index) {
  if (index < 0 || index >= steps.value.length) return
  currentStepIndex.value = index
  startPacketAnimation()
}

async function loadState() {
  try {
    const { data } = await getTcpState()
    liveClientState.value = data.clientState
    liveServerState.value = data.serverState
    connectionStatus.value = data.connectionStatus
  } catch {
    ElMessage.error('加载 TCP 状态失败，请确认后端已启动')
  }
}

function resetView() {
  stopAutoPlay()
  steps.value = []
  currentStepIndex.value = -1
  finalResult.value = ''
  mode.value = ''
  running.value = false
}

async function handleHandshake() {
  loading.value = true
  resetView()
  try {
    const { data } = await startHandshake()
    mode.value = data.mode
    steps.value = data.steps ?? []
    connectionStatus.value = data.connectionStatus
    liveClientState.value = data.clientState
    liveServerState.value = data.serverState
    running.value = true
    applyStep(0)
    ElMessage.success('开始三次握手')
  } catch (err) {
    await loadState()
    ElMessage.error(err.response?.data?.detail || '建立连接失败')
  } finally {
    loading.value = false
  }
}

async function handleTeardown() {
  loading.value = true
  resetView()
  try {
    const { data } = await startTeardown()
    mode.value = data.mode
    steps.value = data.steps ?? []
    connectionStatus.value = data.connectionStatus
    liveClientState.value = data.clientState
    liveServerState.value = data.serverState
    running.value = true
    applyStep(0)
    ElMessage.info('开始四次挥手')
  } catch (err) {
    await loadState()
    ElMessage.error(err.response?.data?.detail || '释放连接失败')
  } finally {
    loading.value = false
  }
}

function handleNext() {
  if (!canNext.value) return
  applyStep(currentStepIndex.value + 1)
}

function handleAutoPlay() {
  if (!running.value || isFinished.value) return
  if (autoPlaying.value) {
    stopAutoPlay()
    return
  }
  autoPlaying.value = true
  autoTimer = setInterval(() => {
    if (currentStepIndex.value >= steps.value.length - 1) {
      stopAutoPlay()
      return
    }
    applyStep(currentStepIndex.value + 1)
  }, 1400)
}

async function handleReset() {
  stopAutoPlay()
  loading.value = true
  try {
    const { data } = await resetTcp()
    resetView()
    liveClientState.value = data.clientState
    liveServerState.value = data.serverState
    connectionStatus.value = data.connectionStatus
    ElMessage.success('已重置 TCP 连接状态')
  } catch {
    ElMessage.error('重置失败')
  } finally {
    loading.value = false
  }
}

watch(isFinished, (done) => {
  if (done && steps.value.length) {
    stopAutoPlay()
    const last = steps.value[steps.value.length - 1]
    finalResult.value =
      mode.value === 'handshake'
        ? 'TCP 连接建立成功 — 双方 ESTABLISHED'
        : 'TCP 连接释放成功 — 客户端 CLOSED，服务器 LISTEN'
    liveClientState.value = last.clientState
    liveServerState.value = last.serverState
    running.value = false
  }
})

onMounted(loadState)

onBeforeUnmount(() => {
  stopAutoPlay()
  stopPacketAnimation()
  document.removeEventListener('pointermove', onPointerMove)
  document.removeEventListener('pointerup', onPointerUp)
})
</script>

<template>
  <div class="tcp-page">
    <el-page-header content="TCP 三次握手 / 四次挥手" class="page-header" @back="handleBack">
      <template #extra>
        <el-tag type="info" effect="plain">
          <el-icon style="vertical-align: -2px"><Rank /></el-icon>
          拓扑节点与信息块均可拖动
        </el-tag>
      </template>
    </el-page-header>

    <el-row :gutter="16">
      <el-col :xs="24" :lg="14">
        <el-card shadow="hover" class="panel-card">
          <template #header>
            <div class="card-header">
              <span>网络拓扑与报文传递</span>
              <el-text type="info" size="small">拖动客户端 / 服务器 / 信息块调整布局</el-text>
            </div>
          </template>

          <div class="control-bar">
            <el-button
              type="primary"
              :icon="Link"
              :loading="loading"
              :disabled="!canHandshake"
              @click="handleHandshake"
            >
              建立连接
            </el-button>
            <el-button
              type="danger"
              :icon="SwitchButton"
              :loading="loading"
              :disabled="!canTeardown"
              @click="handleTeardown"
            >
              释放连接
            </el-button>
            <el-button :icon="DArrowRight" :disabled="!canNext" @click="handleNext">
              下一步
            </el-button>
            <el-button
              :type="autoPlaying ? 'warning' : 'success'"
              :icon="VideoPlay"
              :disabled="!running || isFinished"
              @click="handleAutoPlay"
            >
              {{ autoPlaying ? '暂停' : '自动播放' }}
            </el-button>
            <el-button :icon="Refresh" @click="handleReset">重置</el-button>
          </div>

          <div ref="topologyRef" class="topology-canvas">
            <!-- SVG 连线层 -->
            <svg class="link-layer">
              <defs>
                <marker
                  id="arrow-active"
                  markerWidth="8"
                  markerHeight="8"
                  refX="6"
                  refY="3"
                  orient="auto"
                >
                  <path d="M0,0 L6,3 L0,6 Z" fill="#409EFF" />
                </marker>
                <marker
                  id="arrow-idle"
                  markerWidth="8"
                  markerHeight="8"
                  refX="6"
                  refY="3"
                  orient="auto"
                >
                  <path d="M0,0 L6,3 L0,6 Z" fill="#dcdfe6" />
                </marker>
              </defs>
              <line
                :x1="linkPath.x1"
                :y1="linkPath.y1"
                :x2="linkPath.x2"
                :y2="linkPath.y2"
                :class="['conn-line', { active: linkActive }]"
                marker-end="url(#arrow-idle)"
              />
              <line
                v-if="linkActive"
                :x1="linkPath.x1"
                :y1="linkPath.y1"
                :x2="linkPath.x2"
                :y2="linkPath.y2"
                class="conn-line active"
                marker-end="url(#arrow-active)"
              />
              <g v-if="packetDot" class="packet-group">
                <rect
                  :x="packetDot.x - packetDot.rectWidth / 2"
                  :y="packetDot.y - packetDot.rectHeight / 2"
                  :width="packetDot.rectWidth"
                  :height="packetDot.rectHeight"
                  rx="6"
                  :fill="packetDot.color"
                  stroke="#fff"
                  stroke-width="2"
                />
                <text
                  :x="packetDot.x"
                  :y="packetDot.y + 4"
                  text-anchor="middle"
                  fill="#fff"
                  font-size="12"
                  font-weight="bold"
                >
                  {{ packetDot.label }}
                </text>
              </g>
            </svg>

            <!-- 可拖动图例 -->
            <div
              class="float-panel legend-panel"
              :style="{ left: panelPos.legend.x + 'px', top: panelPos.legend.y + 'px' }"
              @pointerdown="onPointerDown('panel', 'legend', $event)"
            >
              <span class="drag-handle">⠿ 图例</span>
              <div class="legend-items">
                <span><i class="dot syn" /> SYN</span>
                <span><i class="dot ack" /> ACK</span>
                <span><i class="dot fin" /> FIN</span>
              </div>
            </div>

            <!-- 可拖动报文信息 -->
            <div
              v-if="currentStep"
              class="float-panel packet-panel"
              :style="{ left: panelPos.packetInfo.x + 'px', top: panelPos.packetInfo.y + 'px' }"
              @pointerdown="onPointerDown('panel', 'packetInfo', $event)"
            >
              <span class="drag-handle">⠿ 当前报文</span>
              <el-tag
                v-if="currentStep.packet && currentStep.packet !== '—'"
                :type="currentStep.packet.includes('FIN') ? 'danger' : 'primary'"
                size="small"
                effect="dark"
              >
                {{ currentStep.packet }}
              </el-tag>
              <span class="packet-msg">{{ currentStep.message }}</span>
            </div>

            <!-- 可拖动：客户端 -->
            <div
              class="topo-node client-node"
              :class="{ highlight: currentStep?.from === 'client' || currentStep?.to === 'client' }"
              :style="{ left: nodePos.client.x + 'px', top: nodePos.client.y + 'px' }"
              @pointerdown="onPointerDown('node', 'client', $event)"
            >
              <div class="node-drag-bar">
                <el-icon><Rank /></el-icon> 客户端
              </div>
              <div class="node-icon client-icon">
                <el-icon :size="36"><Monitor /></el-icon>
              </div>
              <div class="node-state">
                <span class="state-label">状态</span>
                <el-tag :color="stateColor(clientState)" effect="dark" size="small">
                  {{ clientState }}
                </el-tag>
              </div>
            </div>

            <!-- 可拖动：服务器 -->
            <div
              class="topo-node server-node"
              :class="{ highlight: currentStep?.from === 'server' || currentStep?.to === 'server' }"
              :style="{ left: nodePos.server.x + 'px', top: nodePos.server.y + 'px' }"
              @pointerdown="onPointerDown('node', 'server', $event)"
            >
              <div class="node-drag-bar">
                <el-icon><Rank /></el-icon> 服务器
              </div>
              <div class="node-icon server-icon">
                <el-icon :size="36"><Connection /></el-icon>
              </div>
              <div class="node-state">
                <span class="state-label">状态</span>
                <el-tag :color="stateColor(serverState)" effect="dark" size="small">
                  {{ serverState }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="10">
        <el-card shadow="hover" class="panel-card">
          <template #header>
            <div class="card-header"><span>连接结果</span></div>
          </template>
          <el-result
            :icon="
              finalResult
                ? mode === 'handshake'
                  ? 'success'
                  : 'info'
                : connectionStatus === 'established'
                  ? 'success'
                  : 'info'
            "
            :title="
              finalResult ||
              (connectionStatus === 'established' ? '连接已建立' : '连接未建立')
            "
            :sub-title="
              finalResult ||
              (connectionStatus === 'established'
                ? '可进行四次挥手释放连接'
                : '点击「建立连接」开始三次握手')
            "
          />
        </el-card>

        <el-card shadow="hover" class="panel-card state-card">
          <template #header>
            <div class="card-header"><span>TCP 连接状态</span></div>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="客户端状态">
              <el-tag :color="stateColor(clientState)" effect="dark">{{ clientState }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="服务器状态">
              <el-tag :color="stateColor(serverState)" effect="dark">{{ serverState }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="连接状态">
              <el-tag :type="connectionStatus === 'established' ? 'success' : 'info'">
                {{ connectionStatus === 'established' ? '已建立 (ESTABLISHED)' : '空闲 (IDLE)' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="当前模式">
              {{
                mode === 'handshake'
                  ? '三次握手'
                  : mode === 'teardown'
                    ? '四次挥手'
                    : '—'
              }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>

        <el-card shadow="hover" class="panel-card steps-card">
          <template #header>
            <div class="card-header">
              <span>协议执行步骤</span>
              <el-tag v-if="mode === 'handshake'" type="primary" size="small">三次握手</el-tag>
              <el-tag v-else-if="mode === 'teardown'" type="danger" size="small">四次挥手</el-tag>
            </div>
          </template>

          <el-empty v-if="!visibleSteps.length" description="请点击「建立连接」或「释放连接」" />

          <el-timeline v-else>
            <el-timeline-item
              v-for="(item, idx) in visibleSteps"
              :key="item.step"
              :type="idx === currentStepIndex ? 'primary' : 'success'"
              :hollow="idx === currentStepIndex"
              :timestamp="`步骤 ${item.step}`"
              placement="top"
            >
              <el-card :class="['step-item', { active: idx === currentStepIndex }]" shadow="never">
                <div class="step-head">
                  <el-tag
                    v-if="item.packet && item.packet !== '—'"
                    size="small"
                    :type="item.packet.includes('FIN') ? 'danger' : 'primary'"
                    effect="dark"
                  >
                    {{ item.packet }}
                  </el-tag>
                  <el-tag v-if="item.from !== item.to" size="small" effect="plain">
                    {{ item.from === 'client' ? '客户端' : '服务器' }}
                    →
                    {{ item.to === 'client' ? '客户端' : '服务器' }}
                  </el-tag>
                </div>
                <p class="step-msg">{{ item.message }}</p>
                <div class="step-states">
                  <el-text size="small">客户端: {{ item.clientState }}</el-text>
                  <el-text size="small">服务器: {{ item.serverState }}</el-text>
                </div>
              </el-card>
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.tcp-page {
  min-height: 100vh;
  padding: 20px 24px 32px;
  background: linear-gradient(160deg, #f0f4ff 0%, #f5f7fa 45%, #eef2f8 100%);
}

.page-header {
  margin-bottom: 16px;
  background: #fff;
  padding: 16px 20px;
  border-radius: 8px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}

.panel-card {
  margin-bottom: 16px;
  border-radius: 10px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-weight: 600;
}

.control-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 12px;
}

.topology-canvas {
  position: relative;
  width: 100%;
  height: 440px;
  border-radius: 8px;
  background: linear-gradient(180deg, #fafbfc 0%, #eef1f6 100%);
  border: 1px solid #ebeef5;
  overflow: hidden;
  user-select: none;
}

.link-layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 1;
}

.conn-line {
  stroke: #dcdfe6;
  stroke-width: 2;
  stroke-dasharray: 8 6;
  transition: stroke 0.3s;
}

.conn-line.active {
  stroke: #409eff;
  stroke-width: 3;
  stroke-dasharray: none;
}

.packet-group {
  animation: pulse 1s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.75;
  }
}

.topo-node {
  position: absolute;
  width: 140px;
  z-index: 2;
  background: #fff;
  border-radius: 10px;
  border: 2px solid #e4e7ed;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  cursor: grab;
  transition: border-color 0.25s, box-shadow 0.25s;
}

.topo-node:active {
  cursor: grabbing;
}

.topo-node.highlight {
  border-color: #409eff;
  box-shadow: 0 0 0 3px rgba(64, 158, 255, 0.2);
}

.node-drag-bar {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 10px;
  font-size: 12px;
  font-weight: 600;
  color: #606266;
  background: #f5f7fa;
  border-radius: 8px 8px 0 0;
  border-bottom: 1px solid #ebeef5;
}

.client-node .node-drag-bar {
  color: #409eff;
  background: #ecf5ff;
}

.server-node .node-drag-bar {
  color: #67c23a;
  background: #f0f9eb;
}

.node-icon {
  display: flex;
  justify-content: center;
  padding: 12px 0 8px;
  color: #409eff;
}

.server-icon {
  color: #67c23a;
}

.node-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 0 10px 12px;
}

.state-label {
  font-size: 11px;
  color: #909399;
}

.float-panel {
  position: absolute;
  z-index: 3;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid #dcdfe6;
  border-radius: 8px;
  padding: 8px 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  cursor: grab;
  font-size: 12px;
}

.float-panel:active {
  cursor: grabbing;
}

.drag-handle {
  display: block;
  font-weight: 600;
  color: #909399;
  margin-bottom: 6px;
  font-size: 11px;
}

.legend-items {
  display: flex;
  gap: 12px;
}

.legend-items span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.dot.syn {
  background: #409eff;
}
.dot.ack {
  background: #67c23a;
}
.dot.fin {
  background: #f56c6c;
}

.packet-panel {
  display: flex;
  flex-direction: column;
  gap: 6px;
  width: fit-content;
  min-width: 180px;
}

.packet-msg {
  color: #303133;
  line-height: 1.4;
}

.steps-card {
  max-height: 400px;
  overflow-y: auto;
}

.step-item {
  border: 1px solid #ebeef5;
}

.step-item.active {
  border-color: #409eff;
  box-shadow: 0 0 0 1px rgba(64, 158, 255, 0.2);
}

.step-head {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
}

.step-msg {
  margin: 0 0 8px;
  font-size: 13px;
}

.step-states {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
</style>
