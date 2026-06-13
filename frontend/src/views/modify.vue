<template>
  <div class="knowledge-base">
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
                <component :is="Refresh" />
                重置布局
              </el-button>
              <el-button @click="exportImage" class="btn-export">
                <component :is="Download" />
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
    
    <!-- 详情抽屉 -->
    <el-drawer
      v-model="drawerVisible"
      title="知识点详情"
      :direction="'rtl'"
      size="450px"
    >
      <div v-if="selectedNode" class="node-detail">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="名称" label-align="right">
            <span class="detail-name">{{ selectedNode.name }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="所属层" label-align="right">
            {{ getNodeLayer(selectedNode) }}
          </el-descriptions-item>
          <el-descriptions-item label="类型" label-align="right">
            {{ getCategoryLabel(selectedNode.category) }}
          </el-descriptions-item>
          <el-descriptions-item label="详细描述" label-align="right">
            <p class="detail-desc">{{ selectedNode.desc }}</p>
          </el-descriptions-item>
          <el-descriptions-item label="参考资料" label-align="right">
            <div v-if="selectedNode.url" class="detail-url">
              <a :href="selectedNode.url" target="_blank" rel="noopener noreferrer">
                {{ selectedNode.url }}
              </a>
            </div>
            <span v-else class="no-info">暂无信息</span>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getKnowledgeGraph } from '../api/knowledge'
import { Refresh, Download } from '@element-plus/icons-vue'
import LayerView from './LayerView.vue'

const activeTab = ref('graph')
const chartRef = ref(null)
let chart = null
const loading = ref(true)
const drawerVisible = ref(false)
const selectedNode = ref(null)
const searchKeyword = ref('')
const graphData = ref({ nodes: [], links: [] })

// 节点样式配置
const nodeConfig = {
  root: { color: '#E16B8C', size: 100 }, // 中心节点
  layer: { color: '#FFB347', size: 75 }, // 五层节点
  default: { color: '#6DB36C', size: 50 } // 知识点节点
}

// 获取节点层级配置
function getNodeConfig(category) {
  if (category === 'root') return nodeConfig.root
  if (category === 'layer') return nodeConfig.layer
  return nodeConfig.default
}

// 获取分类标签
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

// 获取节点所属层显示
function getNodeLayer(node) {
  if (node.category === 'root') return '顶层'
  if (node.category === 'layer') return node.layer || '无'
  return node.layer || '无'
}

// 初始化图表
function initChart() {
  console.log('=== initChart START ===')
  console.log('chartRef.value:', chartRef.value)
  console.log('chartRef.value type:', typeof chartRef.value)
  
  if (!chartRef.value) {
    console.log('ERROR: chartRef is null, cannot initialize chart')
    return
  }
  
  // 检查容器尺寸
  const rect = chartRef.value.getBoundingClientRect()
  console.log('Container rect:', rect)
  
  // 如果尺寸为0，尝试强制刷新
  if (rect.width === 0 || rect.height === 0) {
    console.log('WARNING: Container has zero size, trying to force layout')
    chartRef.value.style.width = '100%'
    chartRef.value.style.height = '500px'
    // 重新获取尺寸
    const newRect = chartRef.value.getBoundingClientRect()
    console.log('New container rect:', newRect)
  }
  
  // 如果已有实例，先销毁
  if (chart) {
    console.log('Disposing existing chart instance')
    chart.dispose()
    chart = null
  }
  
  chart = echarts.init(chartRef.value)
  console.log('Chart initialized successfully, chart instance:', chart)
  
  updateChart()
  
  // 点击事件
  chart.on('click', function (params) {
    if (params.dataType === 'node') {
      selectedNode.value = params.data
      drawerVisible.value = true
    }
  })
  
  // 窗口大小变化
  window.addEventListener('resize', handleResize)
}

// 更新图表
function updateChart() {
  console.log('updateChart called, chart:', !!chart, 'nodes count:', graphData.value.nodes.length, 'links count:', graphData.value.links.length)
  if (!chart) {
    console.log('chart is null, cannot update')
    return
  }
  if (graphData.value.nodes.length === 0) {
    console.log('No data to display')
    return
  }
  
  const nodes = graphData.value.nodes.map(node => {
    const config = getNodeConfig(node.category)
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
        borderWidth: isMatch ? 4 : 2,
        borderColor: isMatch ? '#e74c3c' : 'rgba(0,0,0,0.15)'
      },
      label: {
        show: true,
        fontSize: 11,
        color: '#fff',
        position: 'inside',
        align: 'center',
        verticalAlign: 'middle',
        formatter: function (params) {
          return params.name
        }
      },
      emphasis: {
        itemStyle: {
          shadowBlur: 15,
          shadowColor: 'rgba(0,0,0,0.3)'
        }
      }
    }
  })
  
  const links = graphData.value.links.map(link => ({
    source: link.source,
    target: link.target,
    lineStyle: {
      color: '#aaa',
      width: 1.5,
      curveness: 0.2,
      type: 'solid'
    }
  }))
  
  const option = {
    backgroundColor: '#fafafa',
    tooltip: {
      trigger: 'item',
      formatter: function (params) {
        if (params.dataType === 'node') {
          return `<div style="font-weight:bold;margin-bottom:8px;">${params.name}</div>` +
                 `<div>类型：${getCategoryLabel(params.data.category)}</div>` +
                 `<div>所属层：${getNodeLayer(params.data)}</div>`
        }
        return ''
      }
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
        repulsion: 800,
        edgeLength: 80,
        gravity: 0.1,
        friction: 0.2,
        initIterations: 300,
        nodeDistance: 120
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: {
          width: 3
        }
      },
      lineStyle: {
        color: '#aaa',
        width: 1.5,
        curveness: 0.2
      }
    }]
  }
  
  chart.setOption(option, true)
}

// 搜索处理
function handleSearch() {
  updateChart()
  
  // 高亮匹配的节点
  if (chart && searchKeyword.value) {
    chart.dispatchAction({
      type: 'highlight',
      seriesIndex: 0,
      name: searchKeyword.value
    })
    
    // 聚焦到匹配的节点
    chart.dispatchAction({
      type: 'focusNodeAdjacency',
      seriesIndex: 0,
      name: searchKeyword.value
    })
  } else if (chart) {
    // 清除高亮
    chart.dispatchAction({
      type: 'downplay',
      seriesIndex: 0
    })
  }
}

// 重置布局
function resetLayout() {
  if (chart) {
    chart.dispose()
    setTimeout(() => {
      initChart()
    }, 100)
  }
}

// 导出图片
function exportImage() {
  if (chart) {
    const url = chart.getDataURL({
      type: 'png',
      pixelRatio: 2,
      backgroundColor: '#fff'
    })
    const link = document.createElement('a')
    link.download = 'knowledge-graph.png'
    link.href = url
    link.click()
  }
}

// 处理窗口大小变化
function handleResize() {
  if (chart) {
    chart.resize()
  }
}

// 切换标签页
function handleTabChange(tabName) {
  if (tabName === 'graph' && !chart) {
    setTimeout(() => {
      initChart()
    }, 100)
  }
}

// Mock数据 - 三层辐射式结构：中心+五层+知识点
const mockGraphData = {
  nodes: [
    // 中心节点
    { id: 0, name: '计算机网络', category: 'root', layer: null, desc: '计算机网络是指将地理位置不同的具有独立功能的多台计算机及其外部设备，通过通信线路连接起来，在网络操作系统、网络管理软件及网络通信协议的管理和协调下，实现资源共享和信息传递的计算机系统。', url: 'https://zh.wikipedia.org/wiki/%E8%AE%A1%E7%AE%97%E6%9C%BA%E7%BD%91%E7%BB%9C' },
    // 五层节点
    { id: 1, name: '物理层', category: 'layer', layer: '物理层', desc: '负责处理物理介质上的信号传输，定义了电缆、光纤、无线传输等物理特性。', url: null },
    { id: 2, name: '数据链路层', category: 'layer', layer: '数据链路层', desc: '负责将物理层接收到的信号组成帧，并进行差错检测和纠正。', url: null },
    { id: 3, name: '网络层', category: 'layer', layer: '网络层', desc: '负责对分组进行路由选择，使分组能够通过通信子网到达目的主机。', url: null },
    { id: 4, name: '传输层', category: 'layer', layer: '传输层', desc: '负责在源主机和目的主机的应用程序之间提供端到端的通信服务。', url: null },
    { id: 5, name: '应用层', category: 'layer', layer: '应用层', desc: '为应用程序提供网络服务，包括文件传输、电子邮件、远程登录等。', url: null },
    // 物理层知识点
    { id: 6, name: '双绞线', category: 'device', layer: '物理层', desc: '由两根绝缘铜导线相互绞合而成，成本低，广泛用于局域网。', url: null },
    { id: 7, name: '光纤', category: 'device', layer: '物理层', desc: '利用光信号传输数据，传输速率高，抗干扰能力强。', url: null },
    { id: 8, name: '同轴电缆', category: 'device', layer: '物理层', desc: '由内导体、绝缘层、外导体和护套组成，曾用于早期以太网。', url: null },
    // 数据链路层知识点
    { id: 9, name: '以太网', category: 'protocol', layer: '数据链路层', desc: '局域网中最常用的协议标准，采用CSMA/CD介质访问控制方法。', url: null },
    { id: 10, name: '交换机', category: 'device', layer: '数据链路层', desc: '工作在数据链路层，根据MAC地址转发帧，支持多端口同时通信。', url: null },
    { id: 11, name: 'MAC地址', category: 'concept', layer: '数据链路层', desc: '介质访问控制地址，用于标识网络接口卡的物理地址。', url: null },
    // 网络层知识点
    { id: 12, name: 'IP协议', category: 'protocol', layer: '网络层', desc: '网际协议，负责在互联网中路由数据包。', url: null },
    { id: 13, name: '路由器', category: 'device', layer: '网络层', desc: '工作在网络层，根据IP地址进行数据包转发。', url: null },
    { id: 14, name: '子网掩码', category: 'concept', layer: '网络层', desc: '用于划分网络地址和主机地址的32位二进制数。', url: null },
    // 传输层知识点
    { id: 15, name: 'TCP', category: 'protocol', layer: '传输层', desc: '传输控制协议，提供可靠、面向连接的数据传输服务。', url: null },
    { id: 16, name: 'UDP', category: 'protocol', layer: '传输层', desc: '用户数据报协议，提供无连接、不可靠的数据传输服务。', url: null },
    { id: 17, name: '端口号', category: 'concept', layer: '传输层', desc: '用于标识应用程序的16位整数，范围0-65535。', url: null },
    // 应用层知识点
    { id: 18, name: 'HTTP', category: 'protocol', layer: '应用层', desc: '超文本传输协议，用于在Web浏览器和服务器之间传输超文本。', url: null },
    { id: 19, name: 'DNS', category: 'protocol', layer: '应用层', desc: '域名系统，将域名解析为IP地址。', url: null },
    { id: 20, name: 'FTP', category: 'protocol', layer: '应用层', desc: '文件传输协议，用于在网络上传输文件。', url: null },
  ],
  links: [
    // 中心节点连接到五层节点
    { source: 0, target: 1 },
    { source: 0, target: 2 },
    { source: 0, target: 3 },
    { source: 0, target: 4 },
    { source: 0, target: 5 },
    // 物理层知识点连接到物理层
    { source: 6, target: 1 },
    { source: 7, target: 1 },
    { source: 8, target: 1 },
    // 数据链路层知识点连接到数据链路层
    { source: 9, target: 2 },
    { source: 10, target: 2 },
    { source: 11, target: 2 },
    // 网络层知识点连接到网络层
    { source: 12, target: 3 },
    { source: 13, target: 3 },
    { source: 14, target: 3 },
    // 传输层知识点连接到传输层
    { source: 15, target: 4 },
    { source: 16, target: 4 },
    { source: 17, target: 4 },
    // 应用层知识点连接到应用层
    { source: 18, target: 5 },
    { source: 19, target: 5 },
    { source: 20, target: 5 },
  ]
}

// 获取图谱数据
async function fetchGraphData() {
  loading.value = true
  console.log('开始获取图谱数据...')
  try {
    console.log('调用getKnowledgeGraph API...')
    const response = await getKnowledgeGraph()
    console.log('API响应状态:', response.status)
    console.log('API响应数据:', response.data)
    graphData.value = response.data
    console.log('图谱数据加载成功:', graphData.value.nodes.length, '个节点')
  } catch (error) {
    console.error('获取图谱数据失败，使用Mock数据:', error)
    graphData.value = mockGraphData
    console.log('使用Mock数据，节点数:', graphData.value.nodes.length)
  } finally {
    loading.value = false
    
    // 数据加载完成后初始化或更新图表
    if (!chart) {
      setTimeout(() => {
        initChart()
      }, 100)
    } else {
      updateChart()
    }
  }
}

onMounted(async () => {
  console.log('=== KnowledgeBase mounted ===')
  // 直接使用mock数据初始化图表
  graphData.value = mockGraphData
  console.log('Graph data set, nodes:', graphData.value.nodes.length)
  
  // 等待DOM渲染完成
  await nextTick()
  console.log('After nextTick, chartRef:', chartRef.value)
  
  setTimeout(() => {
    initChart()
  }, 100)
  
  // 同时尝试加载真实数据
  fetchGraphData()
})

onUnmounted(() => {
  if (chart) {
    chart.dispose()
  }
  window.removeEventListener('resize', handleResize)
})

// 监听数据变化更新图表
watch(graphData, () => {
  if (!loading.value) {
    if (!chart) {
      initChart()
    } else {
      updateChart()
    }
  }
}, { deep: true })
</script>

<style scoped>
.knowledge-base {
  height: calc(100vh - 120px);
  display: flex;
  flex-direction: column;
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
