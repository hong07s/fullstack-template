<template>
  <div class="role-page">
    <header class="role-header">
      <div>
        <h1 class="role-title">项目老师</h1>
        <p class="role-sub">审批自己负责项目的申请</p>
      </div>
      <button class="btn btn-ghost" type="button" @click="goLogin">退出登录</button>
    </header>

    <section class="cards">
      <div class="card">
        <p class="card-label">待审批</p>
        <p class="card-value">2</p>
      </div>
      <div class="card">
        <p class="card-label">本月已批准</p>
        <p class="card-value">¥ 1,260.00</p>
      </div>
    </section>

    <section>
      <h2 class="section-title">待审批申请</h2>
      <table class="table">
        <thead>
          <tr>
            <th>申请人</th>
            <th>申请内容</th>
            <th>项目</th>
            <th>金额</th>
            <th>提交时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td>{{ item.applicant }}</td>
            <td>{{ item.title }}</td>
            <td>{{ projectName(item.project_id) }}</td>
            <td>{{ '¥ ' + (item.amount_cents / 100).toFixed(2) }}</td>
            <td>{{ item.created_at }}</td>
            <td>
              <button class="btn btn-sm" type="button" @click="demo">批准</button>
              <button class="btn btn-sm btn-ghost" type="button" @click="demo">减额</button>
              <button class="btn btn-sm btn-ghost" type="button" @click="demo">拒绝</button>
            </td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import axios from 'axios'
import { ref, onMounted } from 'vue'

const router = useRouter()

const items = ref([])
const projects = ref([])

onMounted(async () => {
  try{
    const [pRes, aRes] = await Promise.all([
      axios.get('http://127.0.0.1:8000/projects'),
      axios.get('http://127.0.0.1:8000/applications?status=PENDING_L1')
    ])
    projects.value = pRes.data
    items.value = aRes.data
  } catch (e) {
    alert('出现错误')
    console.error(e)
  }
})

function goLogin() {
  router.push('/login')
}

function demo() {
  alert('演示版本，功能待实现')
}

function projectName(id) {
  return projects.value.find(p => p.id === id)?.name ?? '未知项目'
}
</script>
