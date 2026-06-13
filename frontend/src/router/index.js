import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '@/views/HomeView.vue'
import TcpView from '@/views/TcpView.vue'
import FtpView from '@/views/FtpView.vue'
import NetworkView from '@/views/NetworkView.vue'
import KnowledgeBase from '@/views/KnowledgeBase.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      redirect: '/home',
    },
    {
      path: '/home',
      name: 'home',
      component: HomeView,
      meta: { title: '计算机网络知识体系' },
    },
    {
      path: '/tcp',
      name: 'tcp',
      component: TcpView,
      meta: { title: 'TCP 握手与挥手' },
    },
    {
      path: '/ftp',
      name: 'ftp',
      component: FtpView,
      meta: { title: 'FTP 文件传输' },
    },
    {
      path: '/network',
      name: 'network',
      component: NetworkView,
      meta: { title: '综合网络场景模拟' },
    },
    {
      path: '/knowledge',
      name: 'knowledge',
      component: KnowledgeBase,
      meta: { title: '知识图谱' },
    },
  ],
})

export default router
