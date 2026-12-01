/**
 * 前端入口
 * index.html 通过 <script type="module" src="/src/main.js"> 加载本文件
 */
import { createApp } from 'vue'
import axios from 'axios'
import './style.css'          // 全局样式
import './assets/role.css'    // 角色页共用样式（卡片、表格、按钮、弹窗）
import App from './App.vue'
import router from './router'
import { restoreToken, clearToken } from './auth'

// 刷新页面后恢复登录凭证
restoreToken()

// 任何接口返回 401（未登录/凭证失效）时，清掉本地凭证并回登录页
axios.interceptors.response.use(
  response => response,
  error => {
    if (error.response?.status === 401) {
      clearToken()
      if (router.currentRoute.value.path !== '/login') {
        router.push('/login')
      }
    }
    return Promise.reject(error)
  }
)

// 创建应用 -> 安装路由 -> 挂载到 index.html 里的 #app
createApp(App).use(router).mount('#app')
