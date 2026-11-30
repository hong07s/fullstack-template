/**
 * 前端路由表
 * 地址 -> 显示哪个组件
 */
import { createRouter, createWebHistory } from 'vue-router'
import Login from '../components/Login.vue'
import Register from '../components/Register.vue'
import Member from '../components/Member.vue'
import Teacher from '../components/Teacher.vue'
import Finance from '../components/Finance.vue'
import Admin from '../components/Admin.vue'

export default createRouter({
  // history 模式：地址是 /member 这种干净形式（部署时需要服务器回退到 index.html）
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/login' },              // 根路径默认去登录页
    { path: '/login', component: Login },
    { path: '/register', component: Register },
    { path: '/member', component: Member },         // 成员首页
    { path: '/teacher', component: Teacher },       // 老师审批页
    { path: '/finance', component: Finance },       // 财务结算页
    { path: '/admin', component: Admin },           // 管理员页
    { path: '/:pathMatch(.*)*', redirect: '/login' } // 乱输地址时兜底回登录页
  ]
})
