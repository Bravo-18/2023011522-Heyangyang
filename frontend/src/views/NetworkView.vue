<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElButton, ElCard, ElTag, ElTable, ElTableColumn, ElRow, ElCol } from 'element-plus'
import { VideoPlay, Refresh, DArrowRight, Monitor, Link, Connection, Rank, SwitchButton, ZoomIn, ZoomOut, ArrowLeft } from '@element-plus/icons-vue'

const router = useRouter()

function handleBack() {
  router.push('/home')
}

const currentStep = ref(-1)
const isPlaying = ref(false)
let playTimer = null

// 缩放和拖动状态
const scale = ref(1)
const translateX = ref(0)
const translateY = ref(0)
const isDragging = ref(false)
const dragStart = ref({ x: 0, y: 0 })
const viewportRef = ref(null)

// 可拖动节点位置
const nodePos = ref({
  switch: { x: 300, y: 200 },
  h1: { x: 150, y: 350 },
  h2: { x: 450, y: 350 },
  dns: { x: 150, y: 80 },
  router: { x: 450, y: 80 },
  web: { x: 600, y: 80 },
})

// 当前拖动的节点
const draggingNode = ref(null)
const dragOffset = ref({ x: 0, y: 0 })

// 路径指示器拖动
const pathIndicatorPos = ref({ x: 16, y: 360 })
const draggingPath = ref(null)
const pathDragOffset = ref({ x: 0, y: 0 })

const networkTopology = {
  switch: { id: 'switch', name: '交换机 S', ip: '192.168.1.0/25', mac: '00-11-22-33-44-aa' },
  h1: { id: 'h1', name: 'H1', position: { x: 150, y: 350 }, ip: '192.168.1.2/25', mac: '00-11-22-33-44-cc' },
  h2: { id: 'h2', name: 'H2', position: { x: 450, y: 350 }, ip: '192.168.1.3/25', mac: '00-11-22-33-44-dd' },
  dns: { id: 'dns', name: '本地DNS', position: { x: 150, y: 80 }, ip: '192.168.1.126/25', mac: '00-11-22-33-44-bb' },
  router: { id: 'router', name: '路由器 R', position: { x: 450, y: 80 }, ip: '192.168.1.1/25', mac: '00-11-22-33-44-aa' },
  webServer: { id: 'web', name: 'Web服务器', position: { x: 600, y: 80 }, ip: '203.0.113.50', mac: 'aa-bb-cc-dd-ee-ff' },
}

const arpTable = ref([])
const switchTable = ref([])

const steps = ref([
  {
    id: 1,
    name: 'ARP请求（网关）',
    from: 'h1',
    to: 'router',
    protocol: 'ARP',
    type: '广播',
    srcMac: '00-11-22-33-44-cc',
    dstMac: 'FF-FF-FF-FF-FF-FF',
    srcIp: '192.168.1.2',
    dstIp: '192.168.1.1',
    description: 'H1需要访问Internet，但不知道默认网关（路由器R）的MAC地址，发送ARP广播请求。',
    switchAction: '接收ARP广播帧，泛洪除入端口外的所有端口',
    arpChange: [{ operation: 'query', ip: '192.168.1.1', mac: '?' }],
    switchChange: [{ port: 4, mac: '00-11-22-33-44-cc', learned: true }],
    path: ['h1', 'switch', 'router']
  },
  {
    id: 2,
    name: 'ARP响应',
    from: 'router',
    to: 'h1',
    protocol: 'ARP',
    type: '单播',
    srcMac: '00-11-22-33-44-aa',
    dstMac: '00-11-22-33-44-cc',
    srcIp: '192.168.1.1',
    dstIp: '192.168.1.2',
    description: '路由器R收到ARP请求，识别到目标IP是自己，发送ARP响应返回自己的MAC地址。',
    switchAction: '接收ARP响应帧，学习路由器MAC地址到端口2',
    arpChange: [{ operation: 'add', ip: '192.168.1.1', mac: '00-11-22-33-44-aa' }],
    switchChange: [{ port: 2, mac: '00-11-22-33-44-aa', learned: true }],
    path: ['router', 'switch', 'h1']
  },
  {
    id: 3,
    name: 'DNS请求',
    from: 'h1',
    to: 'dns',
    protocol: 'DNS (UDP)',
    type: '单播',
    srcMac: '00-11-22-33-44-cc',
    dstMac: '00-11-22-33-44-bb',
    srcIp: '192.168.1.2',
    dstIp: '192.168.1.126',
    description: 'H1向本地DNS服务器发送DNS查询请求，查询www.abc.com对应的IP地址。',
    switchAction: '接收DNS请求帧，查询MAC地址表，转发到端口1',
    arpChange: [{ operation: 'add', ip: '192.168.1.126', mac: '00-11-22-33-44-bb' }],
    switchChange: [{ port: 1, mac: '00-11-22-33-44-bb', learned: true }],
    path: ['h1', 'switch', 'dns']
  },
  {
    id: 4,
    name: 'DNS响应',
    from: 'dns',
    to: 'h1',
    protocol: 'DNS (UDP)',
    type: '单播',
    srcMac: '00-11-22-33-44-bb',
    dstMac: '00-11-22-33-44-cc',
    srcIp: '192.168.1.126',
    dstIp: '192.168.1.2',
    description: '本地DNS服务器返回www.abc.com对应的IP地址：203.0.113.50。',
    switchAction: '接收DNS响应帧，查询MAC地址表，转发到端口4',
    arpChange: [],
    switchChange: [],
    path: ['dns', 'switch', 'h1']
  },
  {
    id: 5,
    name: 'TCP SYN',
    from: 'h1',
    to: 'web',
    protocol: 'TCP',
    type: '单播',
    srcMac: '00-11-22-33-44-cc',
    dstMac: '00-11-22-33-44-aa',
    srcIp: '192.168.1.2',
    dstIp: '203.0.113.50',
    description: 'H1向Web服务器发送TCP SYN报文，发起三次握手的第一步。',
    switchAction: '接收TCP SYN帧，查询MAC地址表，转发到端口2',
    arpChange: [],
    switchChange: [],
    path: ['h1', 'switch', 'router', 'web']
  },
  {
    id: 6,
    name: 'TCP SYN+ACK',
    from: 'web',
    to: 'h1',
    protocol: 'TCP',
    type: '单播',
    srcMac: 'aa-bb-cc-dd-ee-ff',
    dstMac: '00-11-22-33-44-aa',
    srcIp: '203.0.113.50',
    dstIp: '192.168.1.2',
    description: 'Web服务器收到SYN后，返回SYN+ACK报文，确认收到请求并同步序列号。',
    switchAction: '接收TCP SYN+ACK帧，查询MAC地址表，转发到端口4',
    arpChange: [],
    switchChange: [],
    path: ['web', 'router', 'switch', 'h1']
  },
  {
    id: 7,
    name: 'TCP ACK',
    from: 'h1',
    to: 'web',
    protocol: 'TCP',
    type: '单播',
    srcMac: '00-11-22-33-44-cc',
    dstMac: '00-11-22-33-44-aa',
    srcIp: '192.168.1.2',
    dstIp: '203.0.113.50',
    description: 'H1发送ACK确认，TCP三次握手完成，连接建立。',
    switchAction: '接收TCP ACK帧，查询MAC地址表，转发到端口2',
    arpChange: [],
    switchChange: [],
    path: ['h1', 'switch', 'router', 'web']
  },
  {
    id: 8,
    name: 'HTTP请求',
    from: 'h1',
    to: 'web',
    protocol: 'HTTP',
    type: '单播',
    srcMac: '00-11-22-33-44-cc',
    dstMac: '00-11-22-33-44-aa',
    srcIp: '192.168.1.2',
    dstIp: '203.0.113.50',
    description: 'H1通过已建立的TCP连接发送HTTP GET请求，请求www.abc.com的页面内容。',
    switchAction: '接收HTTP请求帧，查询MAC地址表，转发到端口2',
    arpChange: [],
    switchChange: [],
    path: ['h1', 'switch', 'router', 'web']
  }
])

const currentStepData = computed(() => {
  if (currentStep.value < 0 || currentStep.value >= steps.value.length) {
    return null
  }
  return steps.value[currentStep.value]
})

const canNext = computed(() => currentStep.value < steps.value.length - 1)
const canPrev = computed(() => currentStep.value > 0)

function updateTables(step) {
  if (!step) return
  
  step.arpChange.forEach(change => {
    if (change.operation === 'add') {
      const existing = arpTable.value.find(item => item.ip === change.ip)
      if (!existing) {
        arpTable.value.push({ ip: change.ip, mac: change.mac })
      }
    }
  })
  
  step.switchChange.forEach(change => {
    const existing = switchTable.value.find(item => item.port === change.port)
    if (!existing) {
      switchTable.value.push({ port: change.port, mac: change.mac })
    }
  })
}

function goToStep(index) {
  if (index < 0 || index >= steps.value.length) return
  
  arpTable.value = []
  switchTable.value = []
  
  for (let i = 0; i <= index; i++) {
    updateTables(steps.value[i])
  }
  
  currentStep.value = index
}

function nextStep() {
  if (canNext.value) {
    goToStep(currentStep.value + 1)
  }
}

function prevStep() {
  if (canPrev.value) {
    goToStep(currentStep.value - 1)
  }
}

function startPlay() {
  if (isPlaying.value) {
    stopPlay()
    return
  }
  
  if (currentStep.value >= steps.value.length - 1) {
    goToStep(0)
  }
  
  isPlaying.value = true
  playTimer = setInterval(() => {
    if (currentStep.value < steps.value.length - 1) {
      nextStep()
    } else {
      stopPlay()
      ElMessage.success('通信过程演示完成！')
    }
  }, 2000)
}

function stopPlay() {
  isPlaying.value = false
  if (playTimer) {
    clearInterval(playTimer)
    playTimer = null
  }
}

function reset() {
  stopPlay()
  currentStep.value = -1
  arpTable.value = []
  switchTable.value = []
  
  // 重置节点位置
  nodePos.value = {
    switch: { x: 300, y: 200 },
    h1: { x: 150, y: 350 },
    h2: { x: 450, y: 350 },
    dns: { x: 150, y: 80 },
    router: { x: 450, y: 80 },
    web: { x: 600, y: 80 },
  }
  
  // 重置视图
  scale.value = 1
  translateX.value = 0
  translateY.value = 0
}

function getNodeImage(nodeId) {
  switch(nodeId) {
    case 'h1':
      return 'http://localhost:8000/icons/host1.png'
    case 'h2':
      return 'http://localhost:8000/icons/host2.png'
    case 'switch':
      return 'http://localhost:8000/icons/switch.png'
    case 'router':
      return 'http://localhost:8000/icons/router.png'
    case 'web':
      return 'http://localhost:8000/icons/server.png'
    case 'dns':
      return 'http://localhost:8000/icons/dns.png'
    default:
      return 'http://localhost:8000/icons/server.png'
  }
}

function getNodeColor(nodeId) {
  const step = currentStepData.value
  if (!step) return '#d9d9d9'
  
  if (step.from === nodeId || step.to === nodeId) {
    return '#409EFF'
  }
  return '#d9d9d9'
}

function isNodeInPath(nodeId) {
  const step = currentStepData.value
  if (!step || !step.path) return false
  return step.path.includes(nodeId)
}

// 缩放控制
function zoomIn() {
  if (scale.value < 2) {
    scale.value = Math.min(2, scale.value + 0.1)
  }
}

function zoomOut() {
  if (scale.value > 0.5) {
    scale.value = Math.max(0.5, scale.value - 0.1)
  }
}

function resetZoom() {
  scale.value = 1
  translateX.value = 0
  translateY.value = 0
}

// 视图拖动
function handleViewportMouseDown(e) {
  if (e.button !== 0) return
  if (e.target === viewportRef.value || e.target.classList.contains('connection-layer')) {
    isDragging.value = true
    dragStart.value = { x: e.clientX - translateX.value, y: e.clientY - translateY.value }
  }
}

function handleViewportMouseMove(e) {
  if (isDragging.value) {
    translateX.value = e.clientX - dragStart.value.x
    translateY.value = e.clientY - dragStart.value.y
  }
}

function handleViewportMouseUp() {
  isDragging.value = false
}

// 节点拖动
function handleNodeMouseDown(nodeId, e) {
  if (e.button !== 0) return
  e.preventDefault()
  e.stopPropagation()
  const rect = viewportRef.value.getBoundingClientRect()
  const pos = nodePos.value[nodeId] || { x: 0, y: 0 }
  draggingNode.value = {
    id: nodeId,
    offsetX: e.clientX - rect.left - pos.x,
    offsetY: e.clientY - rect.top - pos.y
  }
}

function handleNodeMouseMove(e) {
  if (!draggingNode.value || !viewportRef.value) return
  const rect = viewportRef.value.getBoundingClientRect()
  const x = e.clientX - rect.left - draggingNode.value.offsetX
  const y = e.clientY - rect.top - draggingNode.value.offsetY
  nodePos.value[draggingNode.value.id] = { x, y }
}

function handleNodeMouseUp() {
  draggingNode.value = null
}

// 路径指示器拖动
function handlePathMouseDown(e) {
  if (e.button !== 0) return
  e.preventDefault()
  e.stopPropagation()
  const rect = viewportRef.value.getBoundingClientRect()
  draggingPath.value = {
    offsetX: e.clientX - rect.left - pathIndicatorPos.value.x,
    offsetY: e.clientY - rect.top - pathIndicatorPos.value.y
  }
}

function handlePathMouseMove(e) {
  if (!draggingPath.value || !viewportRef.value) return
  const rect = viewportRef.value.getBoundingClientRect()
  const x = Math.max(0, Math.min(e.clientX - rect.left - draggingPath.value.offsetX, rect.width - 200))
  const y = Math.max(0, Math.min(e.clientY - rect.top - draggingPath.value.offsetY, rect.height - 50))
  pathIndicatorPos.value = { x, y }
}

function handlePathMouseUp() {
  draggingPath.value = null
}

// 鼠标滚轮缩放
function handleWheel(e) {
  e.preventDefault()
  const delta = e.deltaY > 0 ? -0.1 : 0.1
  const newScale = Math.max(0.5, Math.min(2, scale.value + delta))
  scale.value = newScale
}

const finalResult = computed(() => {
  if (currentStep.value === steps.value.length - 1) {
    return {
      summary: '从 t0 到 t1 的通信过程完成',
      conclusions: [
        'H1 成功获取了默认网关（路由器R）的MAC地址',
        'H1 通过DNS解析获取了 www.abc.com 的IP地址：203.0.113.50',
        'H1 与 Web服务器成功建立TCP连接（三次握手）',
        'H1 成功发送HTTP GET请求到Web服务器',
        '交换机S的交换表学习到了4个MAC地址（端口1-4）',
        'H1的ARP表缓存了网关和DNS服务器的MAC地址'
      ],
      finalArpTable: arpTable.value,
      finalSwitchTable: switchTable.value
    }
  }
  return null
})

onMounted(() => {
  reset()
  document.addEventListener('mousemove', handleNodeMouseMove)
  document.addEventListener('mouseup', handleNodeMouseUp)
  document.addEventListener('mousemove', handlePathMouseMove)
  document.addEventListener('mouseup', handlePathMouseUp)
})

onUnmounted(() => {
  document.removeEventListener('mousemove', handleNodeMouseMove)
  document.removeEventListener('mouseup', handleNodeMouseUp)
  stopPlay()
})
</script>

<template>
  <div class="network-view">
    <ElCard class="header-card">
      <template #header>
        <div class="card-header">
          <div class="back-div" @click="handleBack">
            <span class="back-icon"><i class="el-icon"><ArrowLeft /></i></span>
            <span class="back-text">返回</span>
          </div>
          <span>综合网络场景模拟 - H1 访问 www.abc.com</span>
        </div>
      </template>
      
      <div class="control-bar">
        <ElButton @click="reset" :icon="Refresh">重置</ElButton>
        <ElButton @click="prevStep" :disabled="!canPrev">上一步</ElButton>
        <ElButton 
          type="primary" 
          :icon="isPlaying ? SwitchButton : VideoPlay" 
          @click="startPlay"
        >
          {{ isPlaying ? '暂停' : '播放' }}
        </ElButton>
        <ElButton @click="nextStep" :disabled="!canNext" :icon="DArrowRight">下一步</ElButton>
        
        <div class="zoom-controls">
          <ElButton @click="zoomOut" :icon="ZoomOut" size="small">缩小</ElButton>
          <span class="zoom-level">{{ Math.round(scale * 100) }}%</span>
          <ElButton @click="zoomIn" :icon="ZoomIn" size="small">放大</ElButton>
          <ElButton @click="resetZoom" :icon="Refresh" size="small">重置</ElButton>
        </div>
        
        <div class="step-indicator">
          <span v-for="(step, index) in steps" :key="step.id" 
                class="step-dot"
                :class="{ active: index <= currentStep, current: index === currentStep }"
                @click="goToStep(index)"
          >
            {{ step.id }}
          </span>
        </div>
      </div>
    </ElCard>
    
    <ElRow :gutter="16">
      <ElCol :xs="24" :lg="16">
        <ElCard class="topology-card">
          <template #header>
            <span>网络拓扑图</span>
            <span class="tip">提示：拖动空白区域可平移视图，滚轮可缩放，点击节点可拖动</span>
          </template>
          
          <div 
            ref="viewportRef"
            class="topology-container"
            @mousedown="handleViewportMouseDown"
            @mousemove="handleViewportMouseMove"
            @mouseup="handleViewportMouseUp"
            @mouseleave="handleViewportMouseUp"
            @wheel="handleWheel"
          >
            <div class="grid-background"></div>
            <div 
              class="topology-content"
              :style="{ 
                transform: `translate(${translateX}px, ${translateY}px) scale(${scale})`,
                transformOrigin: '0 0'
              }"
            >
            <!-- 连接线 -->
            <svg class="connection-layer">
              <!-- H1 - Switch -->
              <line 
                :x1="nodePos.h1.x + 40" 
                :y1="nodePos.h1.y + 25"
                :x2="nodePos.switch.x + 40" 
                :y2="nodePos.switch.y + 25"
                :class="['connection', { active: isNodeInPath('h1') && isNodeInPath('switch') }]" 
              />
              <!-- H2 - Switch -->
              <line 
                :x1="nodePos.h2.x + 40" 
                :y1="nodePos.h2.y + 25"
                :x2="nodePos.switch.x + 40" 
                :y2="nodePos.switch.y + 25"
                :class="['connection']" 
              />
              <!-- DNS - Switch -->
              <line 
                :x1="nodePos.dns.x + 40" 
                :y1="nodePos.dns.y + 25"
                :x2="nodePos.switch.x + 40" 
                :y2="nodePos.switch.y + 25"
                :class="['connection', { active: isNodeInPath('dns') && isNodeInPath('switch') }]" 
              />
              <!-- Router - Switch -->
              <line 
                :x1="nodePos.router.x + 40" 
                :y1="nodePos.router.y + 25"
                :x2="nodePos.switch.x + 40" 
                :y2="nodePos.switch.y + 25"
                :class="['connection', { active: isNodeInPath('router') && isNodeInPath('switch') }]" 
              />
              <!-- Router - Web -->
              <line 
                :x1="nodePos.router.x + 40" 
                :y1="nodePos.router.y + 25"
                :x2="nodePos.web.x + 40" 
                :y2="nodePos.web.y + 25"
                :class="['connection internet', { active: isNodeInPath('router') && isNodeInPath('web') }]" 
              />
            </svg>
            
            <!-- 节点 -->
            <div 
              v-for="(node, key) in networkTopology" 
              :key="key"
              class="network-node"
              :class="{ highlight: currentStepData?.from === key || currentStepData?.to === key }"
              :style="{ 
                left: (nodePos[key]?.x || node.position?.x || 0) + 'px', 
                top: (nodePos[key]?.y || node.position?.y || 0) + 'px' 
              }"
              @mousedown="handleNodeMouseDown(key, $event)"
            >
              <div class="node-icon" :style="{ borderColor: getNodeColor(key) }">
                <img :src="getNodeImage(key)" :alt="node.name" class="node-img" />
              </div>
              <div class="node-label">{{ node.name }}</div>
              <div class="node-ip">{{ node.ip }}</div>
            </div>
            
            <!-- 当前通信路径指示 -->
            <div 
              v-if="currentStepData" 
              class="path-indicator"
              :style="{ left: pathIndicatorPos.x + 'px', top: pathIndicatorPos.y + 'px' }"
              @mousedown="handlePathMouseDown"
            >
              <span class="path-label">当前路径：</span>
              <span class="path-nodes">
                {{ currentStepData.path.map(p => networkTopology[p]?.name).join(' → ') }}
              </span>
            </div>
            </div>
          </div>
        </ElCard>
        
        <!-- 当前步骤详情 -->
        <ElCard v-if="currentStepData" class="detail-card">
          <template #header>
            <div class="detail-header">
              <span>步骤 {{ currentStepData.id }}：{{ currentStepData.name }}</span>
              <ElTag :type="currentStepData.type === '广播' ? 'warning' : 'success'" size="small">
                {{ currentStepData.type }}
              </ElTag>
              <ElTag type="primary" size="small">{{ currentStepData.protocol }}</ElTag>
            </div>
          </template>
          
          <div class="detail-content">
            <ElRow :gutter="16">
              <ElCol :xs="12">
                <div class="info-item">
                  <span class="info-label">起点：</span>
                  <span class="info-value">{{ networkTopology[currentStepData.from]?.name }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">终点：</span>
                  <span class="info-value">{{ networkTopology[currentStepData.to]?.name }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">源MAC：</span>
                  <span class="info-value mono">{{ currentStepData.srcMac }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">目的MAC：</span>
                  <span class="info-value mono">{{ currentStepData.dstMac }}</span>
                </div>
              </ElCol>
              <ElCol :xs="12">
                <div class="info-item">
                  <span class="info-label">源IP：</span>
                  <span class="info-value mono">{{ currentStepData.srcIp }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">目的IP：</span>
                  <span class="info-value mono">{{ currentStepData.dstIp }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">协议：</span>
                  <span class="info-value">{{ currentStepData.protocol }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">类型：</span>
                  <span class="info-value">{{ currentStepData.type }}</span>
                </div>
              </ElCol>
            </ElRow>
            
            <div class="description-box">
              <span class="desc-label">说明：</span>
              <span class="desc-text">{{ currentStepData.description }}</span>
            </div>
            
            <div class="switch-action-box">
              <span class="action-label">交换机S处理：</span>
              <span class="action-text">{{ currentStepData.switchAction }}</span>
            </div>
          </div>
        </ElCard>
        
        <!-- 最终结果 -->
        <ElCard v-if="finalResult" class="result-card">
          <template #header>
            <span>最终结果总结</span>
          </template>
          
          <div class="result-content">
            <h4>{{ finalResult.summary }}</h4>
            <ul class="conclusion-list">
              <li v-for="(item, index) in finalResult.conclusions" :key="index">{{ item }}</li>
            </ul>
          </div>
        </ElCard>
      </ElCol>
      
      <ElCol :xs="24" :lg="8">
        <!-- ARP表 -->
        <ElCard class="table-card">
          <template #header>
            <span>H1 的 ARP 表</span>
          </template>
          
          <ElTable :data="arpTable" border size="small">
            <ElTableColumn prop="ip" label="IP地址" />
            <ElTableColumn prop="mac" label="MAC地址" />
          </ElTable>
          
          <div v-if="arpTable.length === 0" class="empty-hint">ARP表为空</div>
        </ElCard>
        
        <!-- 交换机交换表 -->
        <ElCard class="table-card">
          <template #header>
            <span>交换机 S 的交换表</span>
          </template>
          
          <ElTable :data="switchTable" border size="small">
            <ElTableColumn prop="port" label="端口" />
            <ElTableColumn prop="mac" label="MAC地址" />
          </ElTable>
          
          <div v-if="switchTable.length === 0" class="empty-hint">交换表为空</div>
        </ElCard>
        
        <!-- 步骤列表 -->
        <ElCard class="steps-card">
          <template #header>
            <span>步骤列表</span>
          </template>
          
          <div class="steps-list">
            <div 
              v-for="(step, index) in steps" 
              :key="step.id"
              class="step-item"
              :class="{ active: index === currentStep, completed: index < currentStep }"
              @click="goToStep(index)"
            >
              <span class="step-number">{{ step.id }}</span>
              <span class="step-name">{{ step.name }}</span>
              <ElTag :type="step.type === '广播' ? 'warning' : 'success'" size="mini">
                {{ step.protocol }}
              </ElTag>
            </div>
          </div>
        </ElCard>
      </ElCol>
    </ElRow>
  </div>
</template>

<style scoped>
.network-view {
  padding: 16px;
}

.header-card {
  margin-bottom: 16px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.back-div {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  color: #606266;
  transition: color 0.3s;
  border-radius: 4px;
}

.back-div:hover {
  color: #409eff;
  background: #f5f7fa;
}

.back-icon {
  font-size: 14px;
}

.back-text {
  font-size: 14px;
}

.control-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  flex-wrap: wrap;
}

.zoom-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-left: auto;
  padding: 4px 8px;
  background: #f5f7fa;
  border-radius: 6px;
}

.zoom-level {
  font-size: 12px;
  color: #606266;
  min-width: 50px;
  text-align: center;
}

.step-indicator {
  display: flex;
  gap: 8px;
  margin-left: 12px;
}

.step-dot {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #d9d9d9;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.3s;
}

.step-dot.active {
  background: #409EFF;
  color: white;
}

.step-dot.current {
  transform: scale(1.2);
  box-shadow: 0 0 8px rgba(64, 158, 255, 0.5);
}

.topology-card {
  height: 480px;
}

.topology-container {
  position: relative;
  height: 420px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
  border-radius: 12px;
  overflow: hidden;
  cursor: grab;
  border: 1px solid #e4e7ed;
}

.topology-container:active {
  cursor: grabbing;
}

.topology-content {
  position: relative;
  width: 800px;
  height: 500px;
  transition: transform 0.1s ease-out;
}

.grid-background {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-image: 
    linear-gradient(rgba(64, 158, 255, 0.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(64, 158, 255, 0.05) 1px, transparent 1px);
  background-size: 20px 20px;
  pointer-events: none;
}

.connection-layer {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.connection {
  stroke: #c0c4cc;
  stroke-width: 2;
  transition: all 0.3s ease;
  stroke-linecap: round;
}

.connection.active {
  stroke: #409EFF;
  stroke-width: 3;
  stroke-dasharray: 10, 5;
  animation: dash 0.8s linear infinite;
  filter: drop-shadow(0 0 4px rgba(64, 158, 255, 0.6));
}

.connection.internet {
  stroke: #67C23A;
  stroke-dasharray: 10, 5;
  stroke-width: 2;
}

.connection.internet.active {
  stroke: #67C23A;
  stroke-width: 3;
  filter: drop-shadow(0 0 4px rgba(103, 194, 58, 0.6));
}

@keyframes dash {
  to {
    stroke-dashoffset: -15;
  }
}

.network-node {
  position: absolute;
  width: 90px;
  text-align: center;
  transition: all 0.2s ease;
  cursor: move;
  z-index: 10;
}

.network-node:hover {
  transform: translateY(-2px);
  z-index: 20;
}

.network-node.highlight {
  transform: scale(1.15);
  z-index: 30;
}

.node-icon {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(145deg, #ffffff 0%, #f0f2f5 100%);
  border: 3px solid #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto;
  color: #606266;
  transition: all 0.3s ease;
  box-shadow: 
    0 4px 12px rgba(0, 0, 0, 0.1),
    0 1px 3px rgba(0, 0, 0, 0.05),
    inset 0 1px 0 rgba(255, 255, 255, 0.8);
}

.node-img {
  width: 32px;
  height: 32px;
  object-fit: contain;
}

.network-node:hover .node-icon {
  box-shadow: 
    0 6px 20px rgba(0, 0, 0, 0.15),
    0 2px 6px rgba(0, 0, 0, 0.1),
    inset 0 1px 0 rgba(255, 255, 255, 0.9);
  border-color: #409EFF;
  color: #409EFF;
}

.network-node.highlight .node-icon {
  background: linear-gradient(145deg, #409EFF 0%, #337ecc 100%);
  color: white;
  border-color: #409EFF;
  box-shadow: 
    0 0 20px rgba(64, 158, 255, 0.6),
    0 8px 24px rgba(64, 158, 255, 0.4),
    inset 0 1px 0 rgba(255, 255, 255, 0.3);
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    box-shadow: 
      0 0 20px rgba(64, 158, 255, 0.6),
      0 8px 24px rgba(64, 158, 255, 0.4);
  }
  50% {
    box-shadow: 
      0 0 30px rgba(64, 158, 255, 0.8),
      0 12px 32px rgba(64, 158, 255, 0.5);
  }
}

.node-label {
  font-size: 13px;
  font-weight: 600;
  margin-top: 6px;
  color: #303133;
  text-shadow: 0 1px 0 rgba(255, 255, 255, 0.8);
}

.node-ip {
  font-size: 10px;
  color: #808080;
  margin-top: 3px;
  font-family: 'Monaco', 'Consolas', monospace;
  background: rgba(255, 255, 255, 0.8);
  padding: 2px 6px;
  border-radius: 4px;
  display: inline-block;
}

.path-indicator {
  position: absolute;
  background: rgba(255, 255, 255, 0.95);
  padding: 10px 16px;
  border-radius: 8px;
  box-shadow: 
    0 4px 12px rgba(0, 0, 0, 0.15),
    0 2px 4px rgba(0, 0, 0, 0.1);
  border: 1px solid #e4e7ed;
  cursor: move;
  white-space: nowrap;
  transition: box-shadow 0.2s ease, transform 0.1s ease;
  z-index: 100;
}

.path-indicator:hover {
  box-shadow: 
    0 6px 20px rgba(0, 0, 0, 0.2),
    0 3px 8px rgba(0, 0, 0, 0.15);
  border-color: #409EFF;
}

.path-indicator:active {
  transform: scale(1.02);
  cursor: grabbing;
}

.path-label {
  font-size: 13px;
  color: #606266;
  font-weight: 500;
  margin-right: 6px;
}

.path-nodes {
  font-size: 13px;
  font-weight: 600;
  color: #409EFF;
}

.tip {
  font-size: 12px;
  color: #909399;
  margin-left: auto;
}

.detail-card {
  margin-top: 16px;
}

.detail-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.detail-content {
  padding-top: 12px;
}

.info-item {
  margin-bottom: 8px;
}

.info-label {
  font-size: 13px;
  color: #909399;
  width: 60px;
  display: inline-block;
}

.info-value {
  font-size: 13px;
  color: #303133;
}

.info-value.mono {
  font-family: monospace;
}

.description-box, .switch-action-box {
  margin-top: 16px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 6px;
}

.desc-label, .action-label {
  font-weight: 600;
  color: #606266;
}

.desc-text, .action-text {
  font-size: 13px;
  color: #303133;
}

.result-card {
  margin-top: 16px;
  background: #f0f9ff;
  border-color: #b3d9ff;
}

.result-content h4 {
  margin: 0 0 12px 0;
  color: #1f6feb;
}

.conclusion-list {
  margin: 0;
  padding-left: 20px;
}

.conclusion-list li {
  margin-bottom: 8px;
  font-size: 13px;
  color: #303133;
}

.table-card {
  margin-bottom: 16px;
}

.empty-hint {
  text-align: center;
  padding: 20px;
  color: #909399;
  font-size: 13px;
}

.steps-card {
  max-height: 300px;
  overflow-y: auto;
}

.steps-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.step-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}

.step-item:hover {
  background: #eef5ff;
}

.step-item.active {
  background: #409EFF;
  color: white;
}

.step-item.completed {
  background: #e8f5e9;
}

.step-item.completed .step-number {
  background: #67C23A;
  color: white;
}

.step-number {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #d9d9d9;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.step-item.active .step-number {
  background: rgba(255, 255, 255, 0.3);
}

.step-name {
  flex: 1;
  font-size: 13px;
}

.step-item.active .el-tag {
  background: rgba(255, 255, 255, 0.2);
  border-color: rgba(255, 255, 255, 0.3);
}
</style>
