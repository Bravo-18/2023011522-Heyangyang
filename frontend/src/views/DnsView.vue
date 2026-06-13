<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import {
  Monitor,
  Connection,
  Refresh,
  VideoPlay,
  DArrowRight,
  CircleCheckFilled,
} from '@element-plus/icons-vue'
import { getCache, resetCache, resolveDomain } from '@/api/dns'

const domainInput = ref('www.example.com')
const loading = ref(false)
const resolving = ref(false)
const autoPlaying = ref(false)
const hitCache = ref(false)
const finalIp = ref('')
const steps = ref([])
const currentStepIndex = ref(-1)
const cacheTable = ref([])

const chartRef = ref(null)
let chartInstance = null
let autoTimer = null

const NODE_META = {
  client: { label: '客户端 (PC)', x: 90, y: 210, color: '#409EFF' },
  localDns: { label: '本地 DNS', x: 300, y: 210, color: '#67C23A' },
  rootDns: { label: '根 DNS', x: 520, y: 80, color: '#E6A23C' },
  tldDns: { label: '顶级域 DNS (.com)', x: 520, y: 210, color: '#F56C6C' },
  authDns: { label: '权威 DNS', x: 520, y: 340, color: '#909399' },
}

const LINKS = [
  ['client', 'localDns'],
  ['localDns', 'rootDns'],
  ['localDns', 'tldDns'],
  ['localDns', 'authDns'],
]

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

const canNext = computed(
  () => resolving.value && !isFinished.value && steps.value.length > 0,
)

const resultTagType = computed(() => (hitCache.value ? 'success' : 'warning'))
const resultText = computed(() => {
  if (!finalIp.value) return '等待解析...'
  return hitCache.value
    ? `缓存命中 — ${domainInput.value} → ${finalIp.value}`
    : `解析完成 — ${domainInput.value} → ${finalIp.value}`
})

function buildGraphOption(activeLink = null, packetPos = null) {
  const nodes = Object.entries(NODE_META).map(([id, meta]) => ({
    id,
    name: meta.label,
    x: meta.x,
    y: meta.y,
    symbolSize: id === 'client' ? 62 : 54,
    itemStyle: {
      color: meta.color,
      borderColor: '#fff',
      borderWidth: 2,
      shadowBlur: 8,
      shadowColor: 'rgba(0,0,0,0.15)',
    },
    label: {
      show: true,
      position: 'bottom',
      distance: 8,
      fontSize: 12,
      color: '#303133',
    },
  }))

  const links = LINKS.map(([source, target]) => {
    const isActive =
      activeLink &&
      ((activeLink.from === source && activeLink.to === target) ||
        (activeLink.from === target && activeLink.to === source))

    return {
      source,
      target,
      lineStyle: {
        color: isActive ? '#409EFF' : '#dcdfe6',
        width: isActive ? 3 : 1.5,
        type: isActive ? 'solid' : 'dashed',
        curveness: source === 'localDns' && target !== 'client' ? 0.08 : 0,
        opacity: isActive ? 1 : 0.55,
      },
    }
  })

  const graphic = []
  if (packetPos) {
    graphic.push({
      type: 'circle',
      shape: { r: 8 },
      style: { fill: packetPos.color, stroke: '#fff', lineWidth: 2 },
      position: [packetPos.x, packetPos.y],
      z: 100,
    })
    if (packetPos.label) {
      graphic.push({
        type: 'text',
        style: {
          text: packetPos.label,
          fill: '#409EFF',
          fontSize: 11,
          fontWeight: 'bold',
        },
        position: [packetPos.x + 12, packetPos.y - 18],
        z: 100,
      })
    }
  }

  return {
    animation: true,
    animationDurationUpdate: 400,
    graphic,
    series: [
      {
        type: 'graph',
        layout: 'none',
        roam: false,
        data: nodes,
        links,
        edgeSymbol: activeLink ? ['none', 'arrow'] : ['none', 'none'],
        edgeSymbolSize: activeLink ? 10 : 0,
        emphasis: { disabled: true },
        lineStyle: { opacity: 0.8 },
      },
    ],
  }
}

function getPacketPosition(step) {
  if (!step || step.action === 'check_cache' || step.action === 'update_cache') {
    return null
  }
  const from = NODE_META[step.from]
  const to = NODE_META[step.to]
  if (!from || !to) return null

  const t = step.direction === 'backward' ? 0.35 : 0.65
  const x = from.x + (to.x - from.x) * t
  const y = from.y + (to.y - from.y) * t
  const color = step.packetType === 'REQUEST' ? '#E6A23C' : '#67C23A'
  const label = step.packetType === 'REQUEST' ? 'Query' : 'Response'
  return { x, y, color, label }
}

function renderChart() {
  if (!chartInstance) return
  const step = currentStep.value
  const activeLink = step && step.from !== step.to ? step : null
  const packetPos = getPacketPosition(step)
  chartInstance.setOption(buildGraphOption(activeLink, packetPos), true)
}

function initChart() {
  if (!chartRef.value) return
  chartInstance = echarts.init(chartRef.value)
  chartInstance.setOption(buildGraphOption())
  window.addEventListener('resize', handleResize)
}

function handleResize() {
  chartInstance?.resize()
}

function applyStep(index) {
  if (index < 0 || index >= steps.value.length) return
  currentStepIndex.value = index
  const step = steps.value[index]
  if (step?.cacheAfter) {
    cacheTable.value = step.cacheAfter
  }
  nextTick(renderChart)
}

function stopAutoPlay() {
  autoPlaying.value = false
  if (autoTimer) {
    clearInterval(autoTimer)
    autoTimer = null
  }
}

async function loadCache() {
  try {
    const { data } = await getCache()
    cacheTable.value = data.cacheTable ?? []
  } catch {
    ElMessage.error('加载缓存表失败，请确认后端已启动')
  }
}

async function handleStart() {
  const domain = domainInput.value.trim()
  if (!domain) {
    ElMessage.warning('请输入域名')
    return
  }

  stopAutoPlay()
  loading.value = true
  resolving.value = false
  steps.value = []
  currentStepIndex.value = -1
  finalIp.value = ''
  hitCache.value = false

  try {
    const { data } = await resolveDomain(domain)
    hitCache.value = data.hitCache
    steps.value = data.steps ?? []
    finalIp.value = data.finalIp ?? ''
    cacheTable.value = data.cacheTable ?? []
    resolving.value = true
    applyStep(0)

    if (data.hitCache) {
      ElMessage.success('缓存命中，直接返回结果')
    } else {
      ElMessage.info('缓存未命中，开始递归查询')
    }
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || 'DNS 解析请求失败')
  } finally {
    loading.value = false
  }
}

function handleNext() {
  if (!canNext.value) return
  applyStep(currentStepIndex.value + 1)
}

function handleAutoPlay() {
  if (!resolving.value || isFinished.value) return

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
  }, 1200)
}

async function handleReset() {
  stopAutoPlay()
  loading.value = true
  try {
    const { data } = await resetCache()
    cacheTable.value = data.cacheTable ?? []
    steps.value = []
    currentStepIndex.value = -1
    finalIp.value = ''
    hitCache.value = false
    resolving.value = false
    domainInput.value = ''
    renderChart()
    ElMessage.success('已重置缓存与解析状态')
  } catch {
    ElMessage.error('重置失败')
  } finally {
    loading.value = false
  }
}

watch(currentStepIndex, () => {
  if (isFinished.value) stopAutoPlay()
})

onMounted(async () => {
  initChart()
  await loadCache()
})

onBeforeUnmount(() => {
  stopAutoPlay()
  window.removeEventListener('resize', handleResize)
  chartInstance?.dispose()
})
</script>

<template>
  <div class="dns-page">
    <el-page-header content="DNS 域名解析可视化" class="page-header">
      <template #extra>
        <el-tag type="info" effect="plain">协议原理动态演示</el-tag>
      </template>
    </el-page-header>

    <el-row :gutter="16" class="main-row">
      <!-- 左侧：控制与拓扑 -->
      <el-col :xs="24" :lg="14">
        <el-card shadow="hover" class="panel-card">
          <template #header>
            <div class="card-header">
              <span><el-icon><Monitor /></el-icon> 网络拓扑与报文传递</span>
            </div>
          </template>

          <div class="control-bar">
            <el-input
              v-model="domainInput"
              placeholder="输入域名，如 www.example.com 或 google.com"
              clearable
              :disabled="loading"
              class="domain-input"
              @keyup.enter="handleStart"
            >
              <template #prepend>域名</template>
            </el-input>
            <el-button
              type="primary"
              :icon="Connection"
              :loading="loading"
              @click="handleStart"
            >
              开始解析
            </el-button>
            <el-button :icon="DArrowRight" :disabled="!canNext" @click="handleNext">
              下一步
            </el-button>
            <el-button
              :type="autoPlaying ? 'warning' : 'success'"
              :icon="VideoPlay"
              :disabled="!resolving || isFinished"
              @click="handleAutoPlay"
            >
              {{ autoPlaying ? '暂停' : '自动播放' }}
            </el-button>
            <el-button :icon="Refresh" @click="handleReset">重置</el-button>
          </div>

          <div ref="chartRef" class="topology-chart" />

          <div v-if="currentStep" class="packet-banner">
            <el-tag
              v-if="currentStep.packetType"
              :type="currentStep.packetType === 'REQUEST' ? 'warning' : 'success'"
              effect="dark"
              size="small"
            >
              {{ currentStep.packetType }}
            </el-tag>
            <span>{{ currentStep.message }}</span>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：步骤、结果、缓存 -->
      <el-col :xs="24" :lg="10">
        <el-card shadow="hover" class="panel-card result-card">
          <template #header>
            <div class="card-header">
              <span><el-icon><CircleCheckFilled /></el-icon> 解析结果</span>
            </div>
          </template>
          <el-result
            :icon="finalIp ? (hitCache ? 'success' : 'info') : 'info'"
            :title="finalIp || '尚未解析'"
            :sub-title="finalIp ? `IP 地址：${finalIp}` : '输入域名并点击「开始解析」'"
          >
            <template #extra>
              <el-tag v-if="finalIp && isFinished" :type="resultTagType" size="large">
                {{ resultText }}
              </el-tag>
            </template>
          </el-result>
        </el-card>

        <el-card shadow="hover" class="panel-card steps-card">
          <template #header>
            <div class="card-header">
              <span>协议执行步骤</span>
              <el-tag v-if="hitCache && isFinished" type="success" size="small">缓存命中</el-tag>
              <el-tag v-else-if="resolving && !hitCache" type="warning" size="small">
                缓存未命中 · 递归查询
              </el-tag>
            </div>
          </template>

          <el-empty v-if="!visibleSteps.length" description="暂无步骤，请先开始解析" />

          <el-timeline v-else>
            <el-timeline-item
              v-for="(item, idx) in visibleSteps"
              :key="item.step"
              :type="idx === currentStepIndex ? 'primary' : idx < currentStepIndex ? 'success' : 'info'"
              :hollow="idx === currentStepIndex"
              :timestamp="`步骤 ${item.step}`"
              placement="top"
            >
              <el-card
                :class="['step-item', { active: idx === currentStepIndex }]"
                shadow="never"
              >
                <p class="step-msg">{{ item.message }}</p>
                <div class="step-meta">
                  <el-tag v-if="item.from !== item.to" size="small" effect="plain">
                    {{ NODE_META[item.from]?.label ?? item.from }}
                    →
                    {{ NODE_META[item.to]?.label ?? item.to }}
                  </el-tag>
                  <el-tag v-if="item.action === 'cache_hit'" type="success" size="small">
                    缓存命中
                  </el-tag>
                  <el-tag v-if="item.action === 'update_cache'" type="info" size="small">
                    缓存更新
                  </el-tag>
                </div>
              </el-card>
            </el-timeline-item>
          </el-timeline>
        </el-card>

        <el-card shadow="hover" class="panel-card cache-card">
          <template #header>
            <div class="card-header">
              <span>DNS 缓存表</span>
              <el-text type="info" size="small">预置 google.com → 8.8.8.8</el-text>
            </div>
          </template>

          <el-table :data="cacheTable" stripe border empty-text="缓存为空">
            <el-table-column prop="domain" label="域名" min-width="140" />
            <el-table-column prop="ip" label="IP 地址" min-width="130">
              <template #default="{ row }">
                <el-text type="primary">{{ row.ip }}</el-text>
              </template>
            </el-table-column>
            <el-table-column prop="ttl" label="TTL (s)" width="90" align="center" />
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.dns-page {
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

.main-row {
  align-items: flex-start;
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

.card-header span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.control-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 12px;
}

.domain-input {
  flex: 1;
  min-width: 220px;
}

.topology-chart {
  width: 100%;
  height: 420px;
  border-radius: 8px;
  background: linear-gradient(180deg, #fafbfc 0%, #f4f6f9 100%);
  border: 1px solid #ebeef5;
}

.packet-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  padding: 10px 14px;
  background: #ecf5ff;
  border-radius: 6px;
  border-left: 4px solid #409eff;
  font-size: 13px;
  color: #303133;
  line-height: 1.5;
}

.result-card :deep(.el-result) {
  padding: 12px 0 4px;
}

.steps-card {
  max-height: 360px;
  overflow-y: auto;
}

.step-item {
  border: 1px solid #ebeef5;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.step-item.active {
  border-color: #409eff;
  box-shadow: 0 0 0 1px rgba(64, 158, 255, 0.2);
}

.step-msg {
  margin: 0 0 8px;
  font-size: 13px;
  color: #303133;
}

.step-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.cache-card :deep(.el-table) {
  font-size: 13px;
}

@media (max-width: 992px) {
  .topology-chart {
    height: 360px;
  }
}
</style>
