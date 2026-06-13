<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Connection,
  Refresh,
  VideoPlay,
  DArrowRight,
  Link,
  Upload,
  Download,
  User,
  Folder,
  Monitor,
  Rank,
  Plus,
  Key,
  Document
} from '@element-plus/icons-vue'
import {
  connectFtp,
  getFtpState,
  loginFtp,
  resetFtp,
  registerFtp,
  transferFtp,
  uploadFtpFile,
  getDownloadUrl,
  getFtpFiles
} from '@/api/ftp'

const router = useRouter()

function handleBack() {
  router.push('/home')
}

const NODE_W = 140
const NODE_H = 110

const loading = ref(false)
const running = ref(false)
const autoPlaying = ref(false)
const mode = ref('') // connect | login | upload | download
const steps = ref([])
const currentStepIndex = ref(-1)
const finalResult = ref('')

const controlConnected = ref(false)
const authenticated = ref(false)
const username = ref('')
const dataConnected = ref(false)
const transferComplete = ref(false)
const currentFile = ref('')
const fileList = ref([])

const loginForm = ref({ username: '', password: '' })
const transferForm = ref({ filename: '', mode: 'download' })

// 注册对话框
const registerDialogVisible = ref(false)
const registerForm = ref({ username: '', password: '', confirmPassword: '', email: '' })

// 上传对话框
const uploadDialogVisible = ref(false)
const uploading = ref(false)
const uploadFileRef = ref(null)

const topologyRef = ref(null)
let autoTimer = null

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

const nodePos = ref({
  client: { x: 80, y: 160 },
  server: { x: 480, y: 160 },
})

const panelPos = ref({
  legend: { x: 16, y: 16 },
  packetInfo: { x: 16, y: 280 },
})

const dragging = ref(null)

function nodeCenter(id) {
  const p = nodePos.value[id]
  return { x: p.x + NODE_W / 2, y: p.y + NODE_H / 2 }
}

const linkPath = computed(() => {
  const c = nodeCenter('client')
  const s = nodeCenter('server')
  return { x1: c.x, y1: c.y, x2: s.x, y2: s.y }
})

const packetDot = computed(() => {
  const step = currentStep.value
  if (!step || step.direction === 'local' || step.from === step.to) return null

  const from = step.from === 'client' ? nodeCenter('client') : nodeCenter('server')
  const to = step.to === 'client' ? nodeCenter('client') : nodeCenter('server')
  const t = animationProgress.value

  const charWidth = 8
  const padding = 16
  const rectWidth = Math.max((step.packetType?.length || 0) * charWidth + padding, 48)
  const rectHeight = 28

  return {
    x: from.x + (to.x - from.x) * t,
    y: from.y + (to.y - from.y) * t,
    label: step.packetType,
    color: getPacketColor(step.packetType),
    rectWidth,
    rectHeight,
  }
})

function getPacketColor(packetType) {
  if (['SYN', 'SYN+ACK', 'ACK', 'PASV', 'RETR', 'STOR'].includes(packetType)) return '#409EFF'
  if (['USER', 'PASS'].includes(packetType)) return '#E6A23C'
  if (['DATA'].includes(packetType)) return '#67C23A'
  if (['220', '331', '230', '227', '150', '226'].includes(packetType)) return '#909399'
  if (['530'].includes(packetType)) return '#F56C6C'
  return '#606266'
}

const linkActive = computed(() => {
  const step = currentStep.value
  return step && step.from !== step.to && step.direction !== 'local'
})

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

const canConnect = computed(() => !loading.value && !running.value && !controlConnected.value)
const canLogin = computed(() => !loading.value && !running.value && controlConnected.value && !authenticated.value)
const canTransfer = computed(() => !loading.value && !running.value && authenticated.value && !dataConnected.value)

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
    const { data } = await getFtpState()
    controlConnected.value = data.controlConnected
    authenticated.value = data.authenticated
    username.value = data.username
    dataConnected.value = data.dataConnected
    transferComplete.value = data.transferComplete
    currentFile.value = data.currentFile
    fileList.value = data.fileList
  } catch {
    ElMessage.error('加载 FTP 状态失败，请确认后端已启动')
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

async function handleConnect() {
  loading.value = true
  resetView()
  try {
    const { data } = await connectFtp()
    mode.value = data.mode
    steps.value = data.steps ?? []
    controlConnected.value = data.controlConnected
    running.value = true
    applyStep(0)
    ElMessage.success('开始建立控制连接')
    
    // 延迟弹出欢迎消息（等动画播放完）
    setTimeout(() => {
      if (steps.value.length >= 4) {
        const welcomeMsg = steps.value[3].message
        if (welcomeMsg && welcomeMsg.includes('Welcome')) {
          ElMessage.info(welcomeMsg)
        }
      }
    }, 3000)
  } catch (err) {
    await loadState()
    ElMessage.error(err.response?.data?.detail || '建立连接失败')
  } finally {
    loading.value = false
  }
}

async function handleLogin() {
  if (!loginForm.value.username || !loginForm.value.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  resetView()
  try {
    const { data } = await loginFtp(loginForm.value.username, loginForm.value.password)
    mode.value = data.mode
    steps.value = data.steps ?? []
    authenticated.value = data.authenticated
    username.value = data.username
    running.value = true
    applyStep(0)
    ElMessage.success('登录成功')
  } catch (err) {
    await loadState()
    ElMessage.error(err.response?.data?.detail || '登录失败')
  } finally {
    loading.value = false
  }
}

async function handleTransfer() {
  if (!transferForm.value.filename && transferForm.value.mode === 'download') {
    ElMessage.warning('请选择或输入要下载的文件名')
    return
  }
  
  // 如果是下载，先检查文件是否存在
  if (transferForm.value.mode === 'download') {
    const exists = fileList.value.includes(transferForm.value.filename)
    if (!exists) {
      ElMessage.warning('文件不存在，请选择列表中的文件')
      return
    }
  }
  
  loading.value = true
  resetView()
  try {
    const { data } = await transferFtp(transferForm.value.filename, transferForm.value.mode)
    mode.value = data.mode
    steps.value = data.steps ?? []
    dataConnected.value = data.dataConnected
    transferComplete.value = data.transferComplete
    currentFile.value = data.currentFile
    fileList.value = data.fileList
    running.value = true
    applyStep(0)
    
    // 完成传输后，触发真实的下载/上传
    if (transferForm.value.mode === 'download') {
      ElMessage.success('下载成功！正在触发浏览器保存...')
      // 延迟触发下载，让动画先播放一下
      setTimeout(() => {
        window.open(getDownloadUrl(transferForm.value.filename), '_blank')
      }, 500)
    } else {
      ElMessage.success('上传成功！请选择本地文件进行实际上传')
    }
  } catch (err) {
    await loadState()
    ElMessage.error(err.response?.data?.detail || '传输失败')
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
    const { data } = await resetFtp()
    resetView()
    controlConnected.value = data.controlConnected
    authenticated.value = data.authenticated
    username.value = data.username
    dataConnected.value = data.dataConnected
    transferComplete.value = data.transferComplete
    currentFile.value = data.currentFile
    fileList.value = data.fileList
    loginForm.value = { username: '', password: '' }
    transferForm.value = { filename: '', mode: 'download' }
    ElMessage.success('已重置 FTP 会话')
  } catch {
    ElMessage.error('重置失败')
  } finally {
    loading.value = false
  }
}

async function openRegisterDialog() {
  registerForm.value = { username: '', password: '', confirmPassword: '', email: '' }
  registerDialogVisible.value = true
}

async function handleRegister() {
  if (!registerForm.value.username || !registerForm.value.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  if (registerForm.value.password !== registerForm.value.confirmPassword) {
    ElMessage.warning('两次输入的密码不一致')
    return
  }
  if (registerForm.value.password.length < 6) {
    ElMessage.warning('密码长度至少为6位')
    return
  }
  if (registerForm.value.username.length < 3) {
    ElMessage.warning('用户名长度至少为3位')
    return
  }

  loading.value = true
  try {
    const { data } = await registerFtp(
      registerForm.value.username,
      registerForm.value.password,
      registerForm.value.email
    )
    ElMessage.success('注册成功！请登录')
    registerDialogVisible.value = false
    // 自动填充登录表单
    loginForm.value.username = data.username
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '注册失败')
  } finally {
    loading.value = false
  }
}

async function handleLogout() {
  try {
    const { data } = await resetFtp()
    resetView()
    controlConnected.value = data.controlConnected
    authenticated.value = data.authenticated
    username.value = data.username
    dataConnected.value = data.dataConnected
    transferComplete.value = data.transferComplete
    currentFile.value = data.currentFile
    fileList.value = data.fileList
    loginForm.value = { username: '', password: '' }
    transferForm.value = { filename: '', mode: 'download' }
    ElMessage.success('已退出登录')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '退出失败')
  }
}

function openUploadDialog() {
  uploadDialogVisible.value = true
  // 重置上传组件
  if (uploadFileRef.value) {
    uploadFileRef.value.clearFiles()
  }
}

async function triggerUpload() {
  if (!uploadFileRef.value || !uploadFileRef.value.uploadFiles || uploadFileRef.value.uploadFiles.length === 0) {
    ElMessage.error('请先选择要上传的文件')
    return
  }
  
  const file = uploadFileRef.value.uploadFiles[0]
  
  // 检查文件是否为空
  if (!file.size || file.size === 0) {
    ElMessage.error('不能上传空文件')
    return
  }
  
  await doUpload(file)
}

async function handleUpload(file, fileList) {
  // 清除之前的文件，只保留当前选择的
  if (uploadFileRef.value && fileList.length > 1) {
    uploadFileRef.value.clearFiles()
    uploadFileRef.value.handleChange(file)
    return
  }
  
  // 验证文件（只是检查，不立即上传）
  if (!file) {
    ElMessage.error('请选择要上传的文件')
    return
  }
  
  if (!file.size || file.size === 0) {
    ElMessage.error('不能上传空文件')
    // 清除无效文件
    if (uploadFileRef.value) {
      uploadFileRef.value.clearFiles()
    }
    return
  }
}

async function doUpload(file) {
  uploading.value = true
  try {
    const { data } = await uploadFtpFile(file)
    ElMessage.success(`文件 ${data.filename} 上传成功！`)
    // 更新文件列表
    await loadState()
    uploadDialogVisible.value = false
    // 重置上传组件
    if (uploadFileRef.value) {
      uploadFileRef.value.clearFiles()
    }
  } catch (err) {
    const errorMsg = err.response?.data?.detail || 
                     err.message || 
                     '上传失败，请检查网络连接或登录状态'
    ElMessage.error(errorMsg)
  } finally {
    uploading.value = false
  }
}

function handleFileClick(filename) {
  transferForm.value.filename = filename
}

function handleDownloadReal(filename) {
  if (!authenticated.value) {
    ElMessage.warning('请先登录')
    return
  }
  window.open(getDownloadUrl(filename), '_blank')
}

watch(isFinished, (done) => {
  if (done && steps.value.length) {
    stopAutoPlay()
    const last = steps.value[steps.value.length - 1]
    finalResult.value =
      mode.value === 'connect'
        ? 'FTP 控制连接建立成功'
        : mode.value === 'login'
          ? `用户 '${username.value}' 登录成功`
          : mode.value === 'download'
            ? `文件 '${currentFile.value}' 下载成功`
            : `文件 '${currentFile.value}' 上传成功`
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
  <div class="ftp-page">
    <el-page-header content="FTP 文件传输" class="page-header" @back="handleBack">
      <template #extra>
        <div style="display: flex; gap: 8px; align-items: center;">
          <el-tag type="info" effect="plain" style="display: inline-flex; align-items: center;">
            <el-icon style="vertical-align: -2px;"><Rank /></el-icon>
            拓扑节点与信息块均可拖动
          </el-tag>
          <el-button :icon="Plus" type="primary" @click="openRegisterDialog">注册</el-button>
          <el-button 
            v-if="authenticated" 
            :icon="Key" 
            type="danger" 
            @click="handleLogout"
            :loading="loading"
          >
            退出登录
          </el-button>
        </div>
      </template>
    </el-page-header>

    <el-row :gutter="16">
      <el-col :xs="24" :lg="14">
        <el-card shadow="hover" class="panel-card">
          <template #header>
            <div class="card-header">
              <span>网络拓扑与报文传递</span>
            </div>
          </template>

          <div class="control-bar">
            <el-button
              type="primary"
              :icon="Link"
              :loading="loading"
              :disabled="!canConnect"
              @click="handleConnect"
            >
              建立连接
            </el-button>
            <el-button
              :icon="DArrowRight"
              :disabled="!canNext"
              @click="handleNext"
            >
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
                <span><i class="dot control" /> 控制连接</span>
                <span><i class="dot data" /> 数据连接</span>
                <span><i class="dot auth" /> 认证</span>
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
                v-if="currentStep.packetType && currentStep.packetType !== '—'"
                :type="currentStep.packetType === 'DATA' ? 'success' : 'primary'"
                size="small"
                effect="dark"
              >
                {{ currentStep.packetType }}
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
                <el-tag :type="controlConnected ? 'success' : 'info'" effect="dark" size="small">
                  {{ controlConnected ? '已连接' : '未连接' }}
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
                <el-icon><Rank /></el-icon> FTP 服务器
              </div>
              <div class="node-icon server-icon">
                <el-icon :size="36"><Connection /></el-icon>
              </div>
              <div class="node-state">
                <span class="state-label">状态</span>
                <el-tag :type="controlConnected ? 'success' : 'info'" effect="dark" size="small">
                  {{ controlConnected ? '运行中' : '等待连接' }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 操作面板 -->
        <el-card shadow="hover" class="panel-card">
          <template #header>
            <div class="card-header"><span>FTP 操作</span></div>
          </template>

          <el-form v-if="canLogin" :model="loginForm" label-width="80px">
            <el-form-item label="用户名">
              <el-input v-model="loginForm.username" placeholder="请输入用户名" :prefix-icon="User" />
            </el-form-item>
            <el-form-item label="密码">
              <el-input v-model="loginForm.password" type="password" placeholder="请输入密码" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :icon="User" :loading="loading" @click="handleLogin">
                登录
              </el-button>
              <el-button :icon="Plus" @click="openRegisterDialog">注册新用户</el-button>
            </el-form-item>
          </el-form>

          <el-form v-else-if="canTransfer" :model="transferForm" label-width="80px">
            <el-form-item label="操作">
              <el-radio-group v-model="transferForm.mode">
                <el-radio value="download">
                  <el-icon><Download /></el-icon> 下载
                </el-radio>
                <el-radio value="upload">
                  <el-icon><Upload /></el-icon> 上传
                </el-radio>
              </el-radio-group>
            </el-form-item>
            
            <el-form-item v-if="transferForm.mode === 'download'" label="文件">
              <el-select v-model="transferForm.filename" placeholder="请选择要下载的文件" style="width: 100%;">
                <el-option v-for="file in fileList" :key="file" :label="file" :value="file" />
              </el-select>
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary" :icon="transferForm.mode === 'download' ? Download : Upload" :loading="loading" @click="handleTransfer">
                {{ transferForm.mode === 'download' ? '开始下载' : '开始上传' }}
              </el-button>
              
              <el-button
                v-if="transferForm.mode === 'upload'"
                :icon="Plus"
                @click="openUploadDialog"
              >
                直接上传文件
              </el-button>
            </el-form-item>
          </el-form>

          <el-empty v-else-if="!controlConnected" description="请先点击「建立连接」" />
          <el-empty v-else-if="!authenticated" description="请先登录" />
          <el-empty v-else description="传输已完成，请点击「重置」重新开始" />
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
                ? mode === 'connect'
                  ? 'success'
                  : mode === 'login'
                    ? 'success'
                    : 'success'
                : controlConnected
                  ? 'success'
                  : 'info'
            "
            :title="
              finalResult ||
              (controlConnected
                ? authenticated
                  ? '已登录'
                  : '控制连接已建立'
                : '未连接')
            "
            :sub-title="
              finalResult ||
              (controlConnected
                ? authenticated
                  ? '可进行文件传输'
                  : '请登录后进行文件传输'
                : '点击「建立连接」开始')
            "
          />
        </el-card>

        <el-card shadow="hover" class="panel-card state-card">
          <template #header>
            <div class="card-header"><span>FTP 会话状态</span></div>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="控制连接">
              <el-tag :type="controlConnected ? 'success' : 'info'">
                {{ controlConnected ? '已建立' : '未建立' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="登录状态">
              <el-tag :type="authenticated ? 'success' : 'info'">
                {{ authenticated ? `已登录 (${username})` : '未登录' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="数据连接">
              <el-tag :type="dataConnected ? 'success' : 'info'">
                {{ dataConnected ? '已建立' : '未建立' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="传输状态">
              <el-tag :type="transferComplete ? 'success' : 'info'">
                {{ transferComplete ? '已完成' : '未开始' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="文件列表">
              <div style="display: flex; flex-wrap: wrap; gap: 4px;">
                <el-tag 
                  v-for="file in fileList" 
                  :key="file" 
                  size="small" 
                  style="cursor: pointer;"
                  @click="handleFileClick(file)"
                >
                  {{ file }}
                  <el-icon style="margin-left: 4px;" @click.stop="handleDownloadReal(file)"><Download /></el-icon>
                </el-tag>
                <el-empty v-if="fileList.length === 0" description="暂无文件" :image-size="60" />
              </div>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>

        <el-card shadow="hover" class="panel-card steps-card">
          <template #header>
            <div class="card-header">
              <span>协议执行步骤</span>
              <el-tag v-if="mode === 'connect'" type="primary" size="small">建立连接</el-tag>
              <el-tag v-else-if="mode === 'login'" type="warning" size="small">用户登录</el-tag>
              <el-tag v-else-if="mode === 'download'" type="success" size="small">文件下载</el-tag>
              <el-tag v-else-if="mode === 'upload'" type="success" size="small">文件上传</el-tag>
            </div>
          </template>

          <el-empty v-if="!visibleSteps.length" description="请点击「建立连接」开始" />

          <el-timeline v-else>
            <el-timeline-item
              v-for="(item, index) in visibleSteps"
              :key="item.step"
              :type="index === currentStepIndex ? 'primary' : 'success'"
              :hollow="index === currentStepIndex"
              :timestamp="`步骤 ${item.step}`"
              placement="top"
            >
              <el-card :class="['step-item', { active: index === currentStepIndex }]" shadow="never">
                <div class="step-head">
                  <el-tag
                    v-if="item.packetType && item.packetType !== '—'"
                    size="small"
                    :type="item.packetType === 'DATA' ? 'success' : item.packetType === '530' ? 'danger' : 'primary'"
                    effect="dark"
                  >
                    {{ item.packetType }}
                  </el-tag>
                  <el-tag v-if="item.from !== item.to" size="small" effect="plain">
                    {{ item.from === 'client' ? '客户端' : '服务器' }}
                    →
                    {{ item.to === 'client' ? '客户端' : '服务器' }}
                  </el-tag>
                </div>
                <p class="step-msg">{{ item.message }}</p>
              </el-card>
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>
    </el-row>

    <!-- 注册对话框 -->
    <el-dialog v-model="registerDialogVisible" title="用户注册" width="400px">
      <el-form :model="registerForm" label-width="80px">
        <el-form-item label="用户名">
          <el-input v-model="registerForm.username" placeholder="请输入用户名（至少3位）" :prefix-icon="User" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="registerForm.password" type="password" placeholder="请输入密码（至少6位）" show-password />
        </el-form-item>
        <el-form-item label="确认密码">
          <el-input v-model="registerForm.confirmPassword" type="password" placeholder="请再次输入密码" show-password />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="registerForm.email" placeholder="请输入邮箱（可选）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="registerDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="loading" @click="handleRegister">注册</el-button>
      </template>
    </el-dialog>

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadDialogVisible" title="上传文件" width="400px">
      <el-upload
        ref="uploadFileRef"
        :action="''"
        :show-file-list="true"
        drag
        :auto-upload="false"
        :on-change="handleUpload"
        :on-remove="() => {}"
        :limit="1"
        accept="*"
        class="upload-demo"
      >
        <el-icon class="el-icon--upload" size="48"><Upload /></el-icon>
        <div class="el-upload__text">
          将文件拖到此处，或 <em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">只能上传一个文件，大小不限</div>
        </template>
      </el-upload>
      <template #footer>
        <el-button @click="uploadDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="triggerUpload">
          {{ uploading ? '上传中...' : '确认上传' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.ftp-page {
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
  flex-wrap: wrap;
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

.dot.control {
  background: #409eff;
}
.dot.data {
  background: #67c23a;
}
.dot.auth {
  background: #e6a23c;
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
</style>
