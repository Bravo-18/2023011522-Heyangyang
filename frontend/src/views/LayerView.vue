<template>
  <div class="layer-view">
    <!-- 返回按钮 -->
    <div class="back-button-wrapper">
      <el-button @click="goBack" class="back-btn">
        <el-icon><ArrowLeft /></el-icon>
        返回知识图谱
      </el-button>
    </div>

    <!-- 层信息卡片 -->
    <div class="layer-info-card">
      <h2 class="layer-title">{{ layerName }}</h2>
      
      <div class="info-grid">
        <div class="info-card">
          <h3>主要功能</h3>
          <p>{{ layerInfo.function }}</p>
        </div>
        
        <div class="info-card">
          <h3>常见协议</h3>
          <div class="tag-list">
            <el-tag v-for="proto in layerInfo.protocols" :key="proto" type="primary">
              {{ proto }}
            </el-tag>
          </div>
        </div>
        
        <div class="info-card">
          <h3>相关设备</h3>
          <div class="tag-list">
            <el-tag v-for="device in layerInfo.devices" :key="device" type="success">
              {{ device }}
            </el-tag>
          </div>
        </div>
        
        <div class="info-card">
          <h3>数据单位</h3>
          <span class="data-unit">{{ layerInfo.data_unit }}</span>
        </div>
      </div>
    </div>
    
    <!-- 知识点列表 -->
    <div class="knowledge-list">
      <div class="list-header">
        <h3>知识点列表</h3>
        <div class="list-actions">
          <el-input
            v-model="searchText"
            placeholder="搜索知识点..."
            class="search-input"
            @input="handleSearch"
          />
          <el-button type="primary" @click="showAddDialog = true">
            <component :is="Plus" />
            新增
          </el-button>
        </div>
      </div>
      
      <el-table
        :data="filteredItems"
        border
        style="width: 100%"
        :loading="loading"
      >
        <el-table-column prop="name" label="名称" />
        <el-table-column prop="category" label="类型">
          <template #default="scope">
            <el-tag :type="getCategoryType(scope.row.category)">
              {{ getCategoryLabel(scope.row.category) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" show-overflow-tooltip />
        <el-table-column label="操作" width="150">
          <template #default="scope">
            <el-button size="small" @click="editItem(scope.row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteItem(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 分页 -->
      <el-pagination
        v-if="filteredItems.length > 0"
        :current-page="currentPage"
        :page-size="pageSize"
        :total="filteredItems.length"
        layout="prev, pager, next"
        @current-change="handlePageChange"
      />
    </div>
    
    <!-- 新增/编辑对话框 -->
    <el-dialog
      :title="editMode ? '编辑知识点' : '新增知识点'"
      v-model="showAddDialog"
    >
      <el-form :model="formData" label-width="100px">
        <el-form-item label="名称">
          <el-input v-model="formData.name" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="formData.category">
            <el-option label="协议" value="protocol" />
            <el-option label="设备" value="device" />
            <el-option label="概念" value="concept" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-textarea v-model="formData.description" rows="4" />
        </el-form-item>
        <el-form-item label="参考资料">
          <el-input v-model="formData.references" placeholder="多个链接用逗号分隔" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="saveItem">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue';
import { useRouter } from 'vue-router';
import { Plus, ArrowLeft } from '@element-plus/icons-vue';
import { getLayerItems, createKnowledgeItem, updateKnowledgeItem, deleteKnowledgeItem } from '../api/knowledge';

const router = useRouter();

// 返回知识图谱页面
function goBack() {
  router.push('/knowledge');
}
const props = defineProps({
 layerName: {
 type: String,
 required: true
 }
});
const loading = ref(true);
const items = ref([]);
const searchText = ref('');
const showAddDialog = ref(false);
const editMode = ref(false);
const currentPage = ref(1);
const pageSize = ref(10);
const formData = ref({
 name: '',
 category: 'concept',
 description: '',
 references: ''
});
const editItemId = ref(null);
// 层信息
const layerInfo = computed(() => {
 const info = {
 '应用层': {
 function: '为应用程序提供网络服务，处理应用层协议和用户交互。包括文件传输、电子邮件、远程登录、Web浏览等应用。',
 protocols: ['HTTP', 'HTTPS', 'FTP', 'SMTP', 'DNS'],
 devices: ['服务器', '客户端'],
 data_unit: '报文(message)'
 },
 '传输层': {
 function: '提供端到端的通信服务，确保数据可靠、有序地传输。负责分段、重组、流量控制和拥塞控制。',
 protocols: ['TCP', 'UDP'],
 devices: ['主机'],
 data_unit: '段(segment)'
 },
 '网络层': {
 function: '负责分组路由和转发，实现跨网络通信。处理IP地址、路由选择和拥塞控制。',
 protocols: ['IP', 'ICMP', 'ARP'],
 devices: ['路由器'],
 data_unit: '分组(packet)'
 },
 '数据链路层': {
 function: '处理相邻节点间的帧传输，进行差错检测和纠正。负责封装成帧、介质访问控制。',
 protocols: ['以太网', 'PPP', 'HDLC'],
 devices: ['交换机', '网桥'],
 data_unit: '帧(frame)'
 },
 '物理层': {
 function: '处理物理介质上的比特传输。定义传输介质的物理特性、信号编码和接口标准。',
 protocols: ['RS-232', 'USB', '光纤传输'],
 devices: ['网卡', '集线器', '中继器'],
 data_unit: '比特(bit)'
 }
 };
 return info[props.layerName] || {};
});
// 过滤后的项目
const filteredItems = computed(() => {
 let result = items.value;
 if (searchText.value) {
 const keyword = searchText.value.toLowerCase();
 result = result.filter(item => item.name.toLowerCase().includes(keyword) ||
 (item.description && item.description.toLowerCase().includes(keyword)));
 }
 return result;
});
// 获取分类标签
function getCategoryLabel(category) {
 const labels = {
 protocol: '协议',
 device: '设备',
 concept: '概念',
 layer: '层次',
 root: '根节点'
 };
 return labels[category] || category;
}
// 获取分类对应的标签类型
function getCategoryType(category) {
 const types = {
 protocol: 'primary',
 device: 'success',
 concept: 'warning',
 layer: 'info',
 root: 'danger'
 };
 return types[category] || 'default';
}
// 获取层数据
async function fetchLayerData() {
 loading.value = true;
 try {
 const response = await getLayerItems(props.layerName);
 items.value = response.data.items || [];
 }
 catch (error) {
 console.error('获取层数据失败:', error);
 }
 finally {
 loading.value = false;
 }
}
// 搜索
function handleSearch() {
 currentPage.value = 1;
}
// 分页
function handlePageChange(page) {
 currentPage.value = page;
}
// 编辑项目
function editItem(item) {
 editMode.value = true;
 editItemId.value = item.id;
 formData.value = {
 name: item.name,
 category: item.category,
 description: item.description || '',
 references: item.references ? JSON.parse(item.references).join(', ') : ''
 };
 showAddDialog.value = true;
}
// 删除项目
async function deleteItem(item) {
 try {
 await deleteKnowledgeItem(item.id);
 await fetchLayerData();
 }
 catch (error) {
 console.error('删除失败:', error);
 }
}
// 保存项目
async function saveItem() {
 try {
 const data = {
 name: formData.value.name,
 category: formData.value.category,
 layer: props.layerName,
 description: formData.value.description,
 references: formData.value.references ?
 JSON.stringify(formData.value.references.split(',').map(s => s.trim()).filter(s => s)) : '[]'
 };
 if (editMode.value) {
 await updateKnowledgeItem(editItemId.value, data);
 }
 else {
 await createKnowledgeItem(data);
 }
 showAddDialog.value = false;
 formData.value = {
 name: '',
 category: 'concept',
 description: '',
 references: ''
 };
 editMode.value = false;
 editItemId.value = null;
 await fetchLayerData();
 }
 catch (error) {
 console.error('保存失败:', error);
 }
}
onMounted(() => {
 fetchLayerData();
});
watch(() => props.layerName, () => {
 fetchLayerData();
});
</script>

<style scoped>
.layer-view {
  padding: 20px;
  height: 100%;
  overflow-y: auto;
}

.back-button-wrapper {
  margin-bottom: 16px;
}

.back-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #fff;
  border: 1px solid #dcdfe6;
  color: #606266;
  transition: all 0.3s;
}

.back-btn:hover {
  background: #f5f7fa;
  border-color: #409eff;
  color: #409eff;
}

.layer-info-card {
  margin-bottom: 24px;
}

.layer-title {
  font-size: 24px;
  font-weight: bold;
  color: #333;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 2px solid #409EFF;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 16px;
}

.info-card {
  background: #fff;
  border-radius: 8px;
  padding: 16px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.info-card h3 {
  font-size: 14px;
  font-weight: bold;
  color: #666;
  margin-bottom: 12px;
}

.info-card p {
  color: #333;
  line-height: 1.6;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.data-unit {
  display: inline-block;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 6px 12px;
  border-radius: 20px;
  font-weight: bold;
}

/* 知识点列表 */
.knowledge-list {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.list-header h3 {
  font-size: 16px;
  font-weight: bold;
  color: #333;
}

.list-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.search-input {
  width: 200px;
}

.el-table {
  margin-bottom: 16px;
}

.el-pagination {
  text-align: right;
}
</style>
