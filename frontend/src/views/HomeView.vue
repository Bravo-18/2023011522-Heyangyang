<template>
  <div class="home-page">
    <div class="hero-section">
      <div class="hero-badge">交互式可视化展示系统</div>
      <h1 class="main-title">计算机网络知识体系</h1>
      <p class="description">
        基于计算机网络五层协议栈，将物理层、数据链路层、网络层、传输层和应用层的核心概念、协议和设备进行可视化呈现。
        通过知识图谱直观理解各层关系，也可以点击下方模块深入了解各个知识点。
      </p>
    </div>

    <div class="modules-grid">

      <div class="module-card tcp" @click="goTo('/tcp')">
        <div class="card-bg"></div>
        <div class="card-content">
          <div class="card-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="2" y="6" width="20" height="12" rx="2" />
              <path d="M6 10h.01M6 14h.01M10 10h4M10 14h4M18 10h.01M18 14h.01" />
            </svg>
          </div>
          <h3 class="card-title">TCP 协议</h3>
          <p class="card-desc">深入理解三次握手与四次挥手过程，观察连接建立与释放的完整状态机。</p>
          <div class="card-arrow">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M5 12h14M12 5l7 7-7 7" />
            </svg>
          </div>
        </div>
      </div>

      <div class="module-card ftp" @click="goTo('/ftp')">
        <div class="card-bg"></div>
        <div class="card-content">
          <div class="card-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <path d="M12 18v-6M9 15l3-3 3 3" />
            </svg>
          </div>
          <h3 class="card-title">FTP 传输</h3>
          <p class="card-desc">模拟文件传输协议的工作流程，体验控制连接与数据连接的协同机制。</p>
          <div class="card-arrow">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M5 12h14M12 5l7 7-7 7" />
            </svg>
          </div>
        </div>
      </div>

      <div class="module-card network" @click="goTo('/network')">
        <div class="card-bg"></div>
        <div class="card-content">
          <div class="card-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="3" />
              <path d="M5.05 6.46a9 9 0 0 1 13.9 0M18.95 17.54a9 9 0 0 1-13.9 0" />
              <path d="M2 12h3M19 12h3M12 2v3M12 19v3" />
            </svg>
          </div>
          <h3 class="card-title">综合场景</h3>
          <p class="card-desc">网络拓扑场景模拟，综合观察多设备、多协议协同工作的完整过程。</p>
          <div class="card-arrow">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M5 12h14M12 5l7 7-7 7" />
            </svg>
          </div>
        </div>
      </div>
      
      <div class="module-card knowledge" @click="goTo('/knowledge')">
        <div class="card-bg"></div>
        <div class="card-content">
          <div class="card-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="3" />
              <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 16c-3.31 0-6-2.69-6-6s2.69-6 6-6 6 2.69 6 6-2.69 6-6 6z" opacity="0" />
              <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
            </svg>
          </div>
          <h3 class="card-title">知识图谱</h3>
          <p class="card-desc">可视化网络体系结构，直观理解各层协议之间的关系与数据流转。</p>
          <div class="card-arrow">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M5 12h14M12 5l7 7-7 7" />
            </svg>
          </div>
        </div>
      </div>
      
    </div>

    <div class="footer-hint">
      选择一个模块开始探索 →
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

onMounted(() => {
  document.title = '计算机网络知识体系 - 交互式可视化展示系统'
})

function goTo(path) {
  router.push(path)
}
</script>

<style scoped>
.home-page {
  min-height: 100vh;
  background: linear-gradient(160deg, #0f172a 0%, #1e293b 40%, #334155 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48px 24px 32px;
  box-sizing: border-box;
}

.hero-section {
  text-align: center;
  max-width: 720px;
  margin-bottom: 48px;
}

.hero-badge {
  display: inline-block;
  padding: 6px 16px;
  border-radius: 20px;
  background: rgba(99, 102, 241, 0.15);
  color: #818cf8;
  font-size: 13px;
  font-weight: 500;
  letter-spacing: 1px;
  margin-bottom: 20px;
  border: 1px solid rgba(99, 102, 241, 0.25);
}

.main-title {
  font-size: 40px;
  font-weight: 700;
  color: #f1f5f9;
  margin: 0 0 16px;
  letter-spacing: 1px;
}

.description {
  font-size: 15px;
  line-height: 1.8;
  color: #94a3b8;
  margin: 0;
}

.modules-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 24px;
  width: 100%;
  max-width: 800px;
}

.module-card {
  position: relative;
  border-radius: 20px;
  padding: 32px;
  cursor: pointer;
  overflow: hidden;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.module-card:hover {
  transform: translateY(-6px);
  box-shadow: 0 24px 48px rgba(0, 0, 0, 0.35);
}

.card-bg {
  position: absolute;
  inset: 0;
  opacity: 0.12;
  transition: opacity 0.3s ease;
}

.module-card:hover .card-bg {
  opacity: 0.18;
}

.module-card.knowledge .card-bg {
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
}

.module-card.tcp .card-bg {
  background: linear-gradient(135deg, #10b981, #06b6d4);
}

.module-card.ftp .card-bg {
  background: linear-gradient(135deg, #f59e0b, #ef4444);
}

.module-card.network .card-bg {
  background: linear-gradient(135deg, #3b82f6, #6366f1);
}

.card-content {
  position: relative;
  z-index: 1;
}

.card-icon {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 20px;
  background: rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(4px);
}

.card-icon svg {
  width: 24px;
  height: 24px;
  color: #e2e8f0;
}

.card-title {
  font-size: 20px;
  font-weight: 600;
  color: #f8fafc;
  margin: 0 0 10px;
}

.card-desc {
  font-size: 14px;
  line-height: 1.7;
  color: #94a3b8;
  margin: 0 0 20px;
}

.card-arrow {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.08);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.3s ease, transform 0.3s ease;
}

.card-arrow svg {
  width: 18px;
  height: 18px;
  color: #e2e8f0;
}

.module-card:hover .card-arrow {
  background: rgba(255, 255, 255, 0.18);
  transform: translateX(4px);
}

.footer-hint {
  margin-top: 36px;
  font-size: 13px;
  color: #64748b;
  letter-spacing: 0.5px;
}

@media (max-width: 640px) {
  .main-title {
    font-size: 28px;
  }

  .modules-grid {
    grid-template-columns: 1fr;
    gap: 16px;
  }

  .module-card {
    padding: 24px;
  }
}
</style>
