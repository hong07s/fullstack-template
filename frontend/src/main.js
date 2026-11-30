/**
 * 前端入口
 * index.html 通过 <script type="module" src="/src/main.js"> 加载本文件
 */
import { createApp } from 'vue'
import './style.css'          // 全局样式
import './assets/role.css'    // 角色页共用样式（卡片、表格、按钮、弹窗）
import App from './App.vue'
import router from './router'

// 创建应用 -> 安装路由 -> 挂载到 index.html 里的 #app
createApp(App).use(router).mount('#app')
