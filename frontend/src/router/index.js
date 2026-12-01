/**
 * 前端路由表
 * 地址 -> 显示哪个组件
 * meta.auth = true 表示需要登录后才能访问
 */
import { createRouter, createWebHistory } from 'vue-router'
import Login from '../components/Login.vue'
import Register from '../components/Register.vue'
import Member from '../components/Member.vue'
import Teacher from '../components/Teacher.vue'
import Finance from '../components/Finance.vue'
import Admin from '../components/Admin.vue'
import { isLoggedIn } from '../auth'

const router = createRouter({
  // history 模式：地址是 /member 这种干净形式（部署时需要服务器回退到 index.html）
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/login' },              // 根路径默认去登录页
    { path: '/login', component: Login },
    { path: '/register', component: Register },
    { path: '/member', component: Member, meta: { auth: true } },    // 成员首页
    { path: '/teacher', component: Teacher, meta: { auth: true } },  // 老师审批页
    { path: '/finance', component: Finance, meta: { auth: true } },  // 财务结算页
    { path: '/admin', component: Admin, meta: { auth: true } },      // 管理员页
    { path: '/:pathMatch(.*)*', redirect: '/login' } // 乱输地址时兜底回登录页
  ]
})

// 没有凭证时，不允许直接输入地址进入角色页
router.beforeEach((to) => {
  if (to.meta.auth && !isLoggedIn()) {
    return '/login'
  }
})

export default router
