<template>
  <!-- 管理员页：查看项目与账号配置，不参与申请/审批/结算 -->
  <div class="role-page">
    <header class="role-header">
      <div>
        <h1 class="role-title">管理员</h1>
        <p class="role-sub">维护项目、账号与角色，不参与审批和结算</p>
      </div>
      <button class="btn btn-ghost" type="button" @click="goLogin">退出登录</button>
    </header>

    <!-- 统计卡片：直接由列表长度得出 -->
    <section class="cards">
      <div class="card">
        <p class="card-label">项目数量</p>
        <p class="card-value">{{ projects.length }}</p>
      </div>
      <div class="card">
        <p class="card-label">账号数量</p>
        <p class="card-value">{{ users.length }}</p>
      </div>
    </section>

    <!-- 项目列表：数据来自 GET /projects -->
    <section>
      <h2 class="section-title">项目</h2>
      <table class="table">
        <thead>
          <tr>
            <th>项目名称</th>
            <th>负责人账号</th>
            <th>初始预算</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in projects" :key="item.id">
            <td>{{ item.name }}</td>
            <td>{{ item.owner }}</td>
            <td>¥ {{ money(item.budget_cents) }}</td>
          </tr>
          <tr v-if="!projects.length">
            <td colspan="3" style="color: #9ca3af">暂无项目</td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- 账号列表：数据来自 GET /users（后端不返回密码） -->
    <section style="margin-top: 28px">
      <h2 class="section-title">账号与角色</h2>
      <table class="table">
        <thead>
          <tr>
            <th>账号</th>
            <th>角色</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in users" :key="item.id">
            <td>{{ item.username }}</td>
            <td>{{ roleMap[item.role] || item.role }}</td>
          </tr>
          <tr v-if="!users.length">
            <td colspan="2" style="color: #9ca3af">暂无账号</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { clearToken } from '../auth'

const router = useRouter()

const projects = ref([])
const users = ref([])

// 后端存英文角色名，页面显示中文
const roleMap = {
  Admin: '管理员',
  Member: '成员',
  Teacher: '老师',
  Finance: '财务'
}

// 两个请求互不依赖，并行发
async function loadData() {
  const [pRes, uRes] = await Promise.all([
    axios.get('http://127.0.0.1:8000/projects'),
    axios.get('http://127.0.0.1:8000/users')
  ])
  projects.value = pRes.data
  users.value = uRes.data
}

onMounted(async () => {
  try {
    await loadData()
  } catch (e) {
    console.error(e)
    if (e.response?.status === 401) return
    alert('加载失败，请确认后端已启动')
  }
})

// 金额：数据库存分，显示转元
function money(cents) {
  return (cents / 100).toFixed(2)
}

// 退出登录：通知后端作废凭证，再清本地并回登录页
async function goLogin() {
  try { await axios.post('http://127.0.0.1:8000/logout') } catch (e) { /* 已失效也无所谓 */ }
  clearToken()
  router.push('/login')
}
</script>
