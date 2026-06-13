<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="brand">计算机网络协议可视化系统</div>
      <nav class="nav-links">
        <RouterLink to="/home" class="nav-link">首页</RouterLink>
        <RouterLink to="/tcp" class="nav-link">TCP 握手 / 挥手</RouterLink>
        <RouterLink to="/ftp" class="nav-link">FTP 文件传输</RouterLink>
        <RouterLink to="/network" class="nav-link">综合网络场景</RouterLink>
        <RouterLink to="/knowledge" class="nav-link">知识图谱</RouterLink>
      </nav>
    </header>
    <main class="app-main">
      <RouterView />
    </main>
  </div>
</template>

<style>
* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family:
    'Segoe UI',
    system-ui,
    -apple-system,
    sans-serif;
  background: #f5f7fa;
  color: #303133;
}

a {
  color: inherit;
  text-decoration: none;
}
</style>

<style scoped>
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  height: 56px;
  background: #1d2b4f;
  color: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12);
}

.brand {
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.5px;
}

.nav-links {
  display: flex;
  gap: 16px;
}

.nav-link {
  padding: 6px 14px;
  border-radius: 6px;
  font-size: 14px;
  transition: background 0.2s;
}

.nav-link:hover,
.nav-link.router-link-active {
  background: rgba(255, 255, 255, 0.15);
}

.app-main {
  flex: 1;
}
</style>
