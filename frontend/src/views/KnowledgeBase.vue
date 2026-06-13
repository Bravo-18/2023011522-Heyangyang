<template>
  <div class="knowledge-base">
    <div class="tabs-header">
      <div class="back-div" @click="handleBack">
        <span class="back-icon"><i class="el-icon"><ArrowLeft /></i></span>
        <span class="back-text">返回</span>
      </div>
      <el-tabs v-model="activeTab" type="card" @tab-change="handleTabChange">
      <!-- 知识图谱（第一个） -->
      <el-tab-pane label="知识图谱" name="graph">
        <div class="graph-container">
          <!-- 工具栏 -->
          <div class="graph-toolbar">
            <div class="toolbar-left">
              <el-input
                v-model="searchKeyword"
                placeholder="搜索知识点..."
                class="search-input"
                @input="handleSearch"
                prefix-icon="Search"
              />
            </div>
            <div class="toolbar-right">
              <el-button @click="resetLayout" class="btn-reset">
                <el-icon><Refresh /></el-icon>
                重置布局
              </el-button>
              <el-button @click="exportImage" class="btn-export">
                <el-icon><Download /></el-icon>
                导出图片
              </el-button>
            </div>
          </div>
          
          <!-- 图例 -->
          <div class="legend">
            <div class="legend-item">
              <span class="legend-dot" style="background: #E16B8C;"></span>
              <span>中心节点</span>
            </div>
            <div class="legend-item">
              <span class="legend-dot" style="background: #FFB347;"></span>
              <span>五层节点</span>
            </div>
            <div class="legend-item">
              <span class="legend-dot" style="background: #6DB36C;"></span>
              <span>知识点节点</span>
            </div>
          </div>
          
          <!-- 图谱区域 -->
          <div class="graph-wrapper">
            <div v-if="loading" class="loading-overlay">
              <div class="loading-text">加载中...</div>
            </div>
            <div ref="chartRef" class="chart-container"></div>
          </div>
        </div>
      </el-tab-pane>
      
      <!-- 应用层 -->
      <el-tab-pane label="应用层" name="application">
        <LayerView layer-name="应用层" />
      </el-tab-pane>
      
      <!-- 传输层 -->
      <el-tab-pane label="传输层" name="transport">
        <LayerView layer-name="传输层" />
      </el-tab-pane>
      
      <!-- 网络层 -->
      <el-tab-pane label="网络层" name="network">
        <LayerView layer-name="网络层" />
      </el-tab-pane>
      
      <!-- 数据链路层 -->
      <el-tab-pane label="数据链路层" name="datalink">
        <LayerView layer-name="数据链路层" />
      </el-tab-pane>
      
      <!-- 物理层 -->
      <el-tab-pane label="物理层" name="physical">
        <LayerView layer-name="物理层" />
      </el-tab-pane>
    </el-tabs>
    </div>

    <!-- 详情抽屉 -->
    <el-drawer
      v-model="drawerVisible"
      title="知识点详情"
      :direction="'rtl'"
      size="450px"
    >
      <div v-if="selectedNode" class="node-detail">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="名称">
            <span class="detail-name">{{ selectedNode.name }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="所属层">
            {{ getNodeLayer(selectedNode) }}
          </el-descriptions-item>
          <el-descriptions-item label="类型">
            {{ getCategoryLabel(selectedNode.category) }}
          </el-descriptions-item>
          <el-descriptions-item label="详细描述">
            <p class="detail-desc">{{ selectedNode.desc }}</p>
          </el-descriptions-item>
          <el-descriptions-item label="参考资料">
            <div v-if="selectedNode.url">
              <a :href="selectedNode.url" target="_blank">{{ selectedNode.url }}</a>
            </div>
            <span v-else>暂无信息</span>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { getKnowledgeGraph } from '../api/knowledge'
import { Refresh, Download, ArrowLeft } from '@element-plus/icons-vue'
import LayerView from './LayerView.vue'

const router = useRouter()

function handleBack() {
  router.push('/home')
}

const activeTab = ref('graph')
const chartRef = ref(null)
let chart = null
const loading = ref(true)
const drawerVisible = ref(false)
const selectedNode = ref(null)
const searchKeyword = ref('')
const graphData = ref({ nodes: [], links: [] })

// 按层分组的节点样式配置 - 层节点颜色深，边缘节点颜色浅
const layerColorConfig = {
  root: { color: '#FF4500', size: 55 },     // 中心节点：玫红色
  // 层节点配置（颜色较深，尺寸较大）
  '物理层_layer': { color: '#616161', size: 42 },     // 物理层节点：深灰色
  '数据链路层_layer': { color: '#4CAF50', size: 42 }, // 数据链路层节点：绿色
  '网络层_layer': { color: '#6A5ACD', size: 42 },     // 网络层节点：紫色
  '传输层_layer': { color: '#2196F3', size: 42 },     // 传输层节点：蓝色
  '应用层_layer': { color: '#FFD700', size: 42 },     // 应用层节点：黄色
  // 边缘节点配置（颜色较浅，尺寸较小）
  '物理层': { color: '#BDBDBD', size: 30 },           // 物理层边缘节点：浅灰色
  '数据链路层': { color: '#A5D6A7', size: 30 },      // 数据链路层边缘节点：淡绿色
  '网络层': { color: '#8470FF', size: 30 },          // 网络层边缘节点：淡紫色
  '传输层': { color: '#90CAF9', size: 30 },          // 传输层边缘节点：淡蓝色
  '应用层': { color: '#FFF68F', size: 30 },          // 应用层边缘节点：淡黄色
  default: { color: '#9E9E9E', size: 28 }    // 默认：灰色（用于未匹配的节点）
}

function getNodeConfig(category, layer) {
  if (category === 'root') return layerColorConfig.root
  // 层节点使用较深的颜色
  if (category === 'layer' && layer) {
    const layerKey = `${layer}_layer`
    if (layerColorConfig[layerKey]) {
      return layerColorConfig[layerKey]
    }
  }
  // 边缘节点使用较浅的颜色
  if (layer && layerColorConfig[layer]) {
    return layerColorConfig[layer]
  }
  return layerColorConfig.default
}

function getCategoryLabel(category) {
  const labels = {
    root: '顶层',
    layer: '层次',
    protocol: '协议',
    device: '设备',
    concept: '概念'
  }
  return labels[category] || category
}

function getNodeLayer(node) {
  if (node.category === 'root') return '顶层'
  if (node.category === 'layer') return node.layer || '无'
  return node.layer || '无'
}

// ==================== 干净的三层 Mock 数据（无重复）====================
const mockGraphData = {
  nodes: [
    { id: 0, name: '计算机网络', category: 'root', layer: null, desc: '计算机网络是将地理位置不同的多台计算机及其外部设备通过通信线路连接，实现资源共享和信息传递的系统。', url: 'https://zh.wikipedia.org/wiki/%E8%AE%A1%E7%AE%97%E6%9C%BA%E7%BD%91%E7%BB%9C' },
    { id: 1, name: '物理层', category: 'layer', layer: '物理层', desc: '负责处理物理介质上的信号传输，定义电气、机械、过程等功能。', url: null },
    { id: 2, name: '数据链路层', category: 'layer', layer: '数据链路层', desc: '负责将物理层接收到的信号组成帧，进行差错检测和纠正。', url: null },
    { id: 3, name: '网络层', category: 'layer', layer: '网络层', desc: '负责对分组进行路由选择，使分组通过通信子网到达目的主机。', url: null },
    { id: 4, name: '传输层', category: 'layer', layer: '传输层', desc: '负责在源和目的主机的应用程序之间提供端到端的通信服务。', url: null },
    { id: 5, name: '应用层', category: 'layer', layer: '应用层', desc: '为应用程序提供网络服务，如文件传输、电子邮件等。', url: null },
    // 物理层知识点
    { id: 6, name: '双绞线', category: 'device', layer: '物理层', desc: '由两根绝缘铜导线相互绞合而成，成本低，广泛用于局域网。', url: null },
    { id: 7, name: '光纤', category: 'device', layer: '物理层', desc: '利用光信号传输数据，传输速率高，抗干扰能力强。', url: null },
    { id: 8, name: '同轴电缆', category: 'device', layer: '物理层', desc: '由内导体、绝缘层、外导体和护套组成，曾用于早期以太网。', url: null },
    // 数据链路层知识点
    { id: 9, name: '以太网', category: 'protocol', layer: '数据链路层', desc: '局域网中最常用的协议标准，采用CSMA/CD介质访问控制。', url: null },
    { id: 10, name: '交换机', category: 'device', layer: '数据链路层', desc: '工作在数据链路层，根据MAC地址转发帧。', url: null },
    { id: 11, name: 'MAC地址', category: 'concept', layer: '数据链路层', desc: '介质访问控制地址，唯一标识网络接口卡。', url: null },
    // 网络层知识点
    { id: 12, name: 'IP协议', category: 'protocol', layer: '网络层', desc: '网际协议，负责在互联网中路由数据包。', url: null },
    { id: 13, name: '路由器', category: 'device', layer: '网络层', desc: '工作在网络层，根据IP地址转发数据包。', url: null },
    { id: 14, name: '子网掩码', category: 'concept', layer: '网络层', desc: '用于划分网络地址和主机地址的32位二进制数。', url: null },
    // 传输层知识点
    { id: 15, name: 'TCP', category: 'protocol', layer: '传输层', desc: '传输控制协议，提供可靠、面向连接的数据传输服务。', url: null },
    { id: 16, name: 'UDP', category: 'protocol', layer: '传输层', desc: '用户数据报协议，提供无连接、不可靠的数据传输服务。', url: null },
    { id: 17, name: '端口号', category: 'concept', layer: '传输层', desc: '用于标识应用程序的16位整数，范围0-65535。', url: null },
    // 应用层知识点
    { id: 18, name: 'HTTP', category: 'protocol', layer: '应用层', desc: '超文本传输协议，用于Web浏览器和服务器之间传输超文本。', url: null },
    { id: 19, name: 'DNS', category: 'protocol', layer: '应用层', desc: '域名系统，将域名解析为IP地址。', url: null },
    { id: 20, name: 'FTP', category: 'protocol', layer: '应用层', desc: '文件传输协议，用于在网络上传输文件。', url: null }
  ],
  links: [
    { source: 0, target: 1 }, { source: 0, target: 2 }, { source: 0, target: 3 }, { source: 0, target: 4 }, { source: 0, target: 5 },
    { source: 6, target: 1 }, { source: 7, target: 1 }, { source: 8, target: 1 },
    { source: 9, target: 2 }, { source: 10, target: 2 }, { source: 11, target: 2 },
    { source: 12, target: 3 }, { source: 13, target: 3 }, { source: 14, target: 3 },
    { source: 15, target: 4 }, { source: 16, target: 4 }, { source: 17, target: 4 },
    { source: 18, target: 5 }, { source: 19, target: 5 }, { source: 20, target: 5 }
  ]
}

// 去重辅助函数（防止后端返回重复节点）
function deduplicateData(data) {
  const uniqueNodes = new Map()
  for (const node of data.nodes) {
    if (!uniqueNodes.has(node.id)) {
      uniqueNodes.set(node.id, node)
    }
  }
  const nodes = Array.from(uniqueNodes.values())
  const validIds = new Set(nodes.map(n => n.id))
  const links = data.links.filter(link => validIds.has(link.source) && validIds.has(link.target))
  return { nodes, links }
}

// 获取图谱数据（后端优先，失败则 Mock）
async function fetchGraphData() {
  loading.value = true
  try {
    const response = await getKnowledgeGraph()
    let rawData = response.data
    if (rawData && rawData.nodes && rawData.links) {
      graphData.value = deduplicateData(rawData)
    } else {
      graphData.value = mockGraphData
    }
  } catch (error) {
    console.error('后端接口失败，使用 Mock 数据', error)
    graphData.value = mockGraphData
  } finally {
    loading.value = false
    if (!chart) initChart()
    else updateChart()
  }
}

// 初始化 ECharts
function initChart() {
  if (!chartRef.value) return
  if (chart) chart.dispose()
  chart = echarts.init(chartRef.value)
  updateChart()
  chart.on('click', params => {
    if (params.dataType === 'node') {
      selectedNode.value = params.data
      drawerVisible.value = true
    }
  })
  window.addEventListener('resize', () => chart?.resize())
}

// 更新图表（力导向参数已调紧）
function updateChart() {
  if (!chart) return
  const nodes = graphData.value.nodes.map(node => {
    const config = getNodeConfig(node.category, node.layer)
    const isMatch = searchKeyword.value && node.name.includes(searchKeyword.value)
    return {
      id: node.id,
      name: node.name,
      category: node.category,
      layer: node.layer,
      desc: node.desc,
      url: node.url,
      symbolSize: config.size,
      symbol: 'circle',
      itemStyle: {
        color: config.color,
        borderWidth: isMatch ? 3 : 1,
        borderColor: isMatch ? '#e74c3c' : 'rgba(0,0,0,0.1)'
      },
      label: { show: true, fontSize: 12, color: '#000', position: 'inside' }
    }
  })
  const links = graphData.value.links.map(link => ({
    source: link.source,
    target: link.target,
    lineStyle: { color: '#000000', width: 2, curveness: 0 }  // 直线
  }))
  chart.setOption({
    backgroundColor: '#fafafa',
    tooltip: {
      trigger: 'item',
      formatter: params => `<b>${params.name}</b><br/>类型：${getCategoryLabel(params.data.category)}<br/>所属层：${getNodeLayer(params.data)}`
    },
    series: [{
      type: 'graph',
      layout: 'force',
      data: nodes,
      links: links,
      roam: true,
      draggable: true,
      edgeSymbol: ['none', 'none'],
      force: {
        repulsion: 150,        // 减小排斥力，让节点可以更靠近
        edgeLength: 35,        // 缩短期望边长，形成紧凑布局
        gravity: 0.5,          // 增大向心力，将节点拉向中心区域
        friction: 0.4,         // 增大摩擦系数，让布局更快稳定
        initIterations: 500,   // 增加初始迭代次数，确保布局收敛
        nodeDistance: 50,      // 节点间的理想距离，更紧凑
        layoutAnimation: true  // 开启布局动画，拖拽后平滑重新平衡
      },
      lineStyle: { color: '#FFFFFF', width: 1.2, curveness: 0 },  // 直线
      emphasis: {
        focus: 'adjacency',    // 高亮相邻节点和连线
        lineStyle: {
          color: '#00FFFF',    // 高亮连线颜色：荧光蓝色
          width: 3             // 高亮连线宽度
        },
        itemStyle: {
          opacity: 1           // 高亮节点不透明
        }
      },
      blur: {
        itemStyle: {
          opacity: 0.2         // 非高亮节点透明度降低
        },
        lineStyle: {
          opacity: 0         // 非高亮连线透明度降低
        }
      }
    }]
  })
}

// 搜索高亮
function handleSearch() {
  updateChart()
  if (chart && searchKeyword.value) {
    chart.dispatchAction({ type: 'highlight', seriesIndex: 0, name: searchKeyword.value })
    chart.dispatchAction({ type: 'focusNodeAdjacency', seriesIndex: 0, name: searchKeyword.value })
  } else if (chart) {
    chart.dispatchAction({ type: 'downplay', seriesIndex: 0 })
  }
}

// 重置布局
function resetLayout() {
  if (chart) {
    chart.dispose()
    setTimeout(() => initChart(), 50)
  }
}

// 导出图片
function exportImage() {
  if (chart) {
    const url = chart.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: '#fff' })
    const link = document.createElement('a')
    link.download = 'knowledge-graph.png'
    link.href = url
    link.click()
  }
}

function handleResize() {
  chart?.resize()
}

function handleTabChange(tabName) {
  if (tabName === 'graph' && !chart) {
    setTimeout(() => initChart(), 100)
  }
}

// 生命周期
onMounted(async () => {
  // 先使用 Mock 数据立即显示，保证图谱不空
  graphData.value = mockGraphData
  await nextTick()
  setTimeout(() => initChart(), 100)
  // 同时尝试加载真实数据
  fetchGraphData()
})

onUnmounted(() => {
  if (chart) chart.dispose()
  window.removeEventListener('resize', handleResize)
})

// 监听数据变化
watch(graphData, () => {
  if (!loading.value) updateChart()
}, { deep: true })
</script>

<style scoped>
.knowledge-base {
  height: calc(100vh - 120px);
  display: flex;
  flex-direction: column;
}

.tabs-header {
  display: flex;
  align-items: flex-start;
  gap: 0;
  padding: 0 16px 12px;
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

.tabs-header :deep(.el-tabs__nav-wrap) {
  margin-left: 0 !important;
}

.tabs-header :deep(.el-tabs__nav) {
  border-radius: 0 4px 4px 0;
}

.tabs-header :deep(.el-tabs__item:first-child) {
  border-left: none;
}

.el-tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.el-tabs__content {
  flex: 1;
  overflow: hidden;
}

/* 图谱容器 */
.graph-container {
  height: calc(100vh - 200px);
  display: flex;
  flex-direction: column;
  padding: 16px;
  box-sizing: border-box;
}

.graph-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.toolbar-left {
  display: flex;
  align-items: center;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.search-input {
  width: 280px;
}

.btn-reset, .btn-export {
  display: flex;
  align-items: center;
  gap: 6px;
}

/* 图例 */
.legend {
  display: flex;
  gap: 24px;
  margin-bottom: 12px;
  padding-left: 8px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #666;
}

.legend-dot {
  width: 14px;
  height: 14px;
  border-radius: 50%;
}

/* 图谱区域 */
.graph-wrapper {
  flex: 1;
  background: #fafafa;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #e8e8e8;
  min-height: 500px;
  position: relative;
}

.chart-container {
  width: 100%;
  height: 100%;
  min-height: 500px;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(255, 255, 255, 0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10;
}

.loading-text {
  font-size: 16px;
  color: #666;
}

/* 详情抽屉 */
.node-detail {
  padding: 8px;
}

.detail-name {
  font-size: 18px;
  font-weight: bold;
  color: #333;
}

.detail-desc {
  line-height: 1.6;
  color: #666;
  margin: 0;
}

.detail-url a {
  color: #409EFF;
  text-decoration: none;
  word-break: break-all;
}

.detail-url a:hover {
  text-decoration: underline;
}

.no-info {
  color: #999;
}

.el-descriptions__label {
  font-weight: 600 !important;
  color: #666 !important;
}

.el-descriptions__content {
  color: #333 !important;
}
</style>