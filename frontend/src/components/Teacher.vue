<template>
  <!-- 老师页：查看待审批申请，执行批准 / 减额 / 拒绝 -->
  <div class="role-page">
    <header class="role-header">
      <div>
        <h1 class="role-title">项目老师</h1>
        <p class="role-sub">审批自己负责项目的申请</p>
      </div>
      <button class="btn btn-ghost" type="button" @click="goLogin">退出登录</button>
    </header>

    <!-- 统计卡片：目前是写死的占位数字，后续可改成真实统计 -->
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

    <!-- 待审批列表：只显示状态为 PENDING_L1 的申请 -->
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
              <button class="btn btn-sm" type="button" @click="approveFull(item)">批准</button>
              <button class="btn btn-sm btn-ghost" type="button" @click="approveReduce(item)">减额</button>
              <button class="btn btn-sm btn-ghost" type="button" @click="reject(item)">拒绝</button>
            </td>
          </tr>
        </tbody>
      </table>
    </section>
    <!-- 项目成员：老师可查看自己项目的成员与财务 -->
    <section style="margin-top: 28px">
      <h2 class="section-title">项目成员</h2>
      <table class="table">
        <thead>
          <tr>
            <th>项目</th>
            <th>成员</th>
            <th>财务</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in memberRows" :key="row.project.id">
            <td>{{ row.project.name }}</td>
            <td>{{ row.members.join('、') || '—' }}</td>
            <td>{{ row.finances.join('、') || '—' }}</td>
          </tr>
          <tr v-if="!memberRows.length">
            <td colspan="3" style="color: #9ca3af">暂无项目</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import request from '../api/request'
import { ref, onMounted } from 'vue'
import { clearToken } from '../auth'
const router = useRouter()

// 表格数据（待审批）和项目列表（用来把 project_id 显示成项目名）
const items = ref([])
const projects = ref([])
const memberRows = ref([])   // 每个项目的成员与财务

// 进入页面就加载一次
onMounted(loadData)

// 拉取待审批申请 + 项目列表；审批成功后也会再调用它来刷新
async function loadData() {
  try {
    const [pRes, aRes] = await Promise.all([
      request.get('/projects'),
      request.get('/applications?status=PENDING_L1')
    ])
    projects.value = pRes.data
    items.value = aRes.data

    // 逐个取项目的成员与财务（后端会校验是否属于自己负责的项目）
    const mRes = await Promise.all(
      pRes.data.map(p => request.get('/projects/' + p.id + '/members'))
    )
    memberRows.value = mRes.map((r, i) => ({
      project: pRes.data[i],
      members: r.data.members,
      finances: r.data.finances
    }))
  } catch (e) {
    console.error(e)
    if (e.response?.status === 401) return
    alert('加载失败，请确认后端已启动')
  }
}

// 退出登录：通知后端作废凭证，再清本地并回登录页
async function goLogin() {
  try { await request.post('/logout') } catch (e) { /* 已失效也无所谓 */ }
  clearToken()
  router.push('/login')
}

function projectName(id) {
  return projects.value.find(p => p.id === id)?.name ?? '未知项目'
}

// 批准：amount 单位是元，后端会转成分并写入 approved_cents
async function approve(item, amount) {
  try {
    await request.post(
      '/applications/' + item.id + '/approve',
      { approved_amount: amount }
    )
    await loadData()        // 批准后这条会从待审批列表消失
  } catch (e) {
    console.error(e)
    // 后端用 HTTPException 返回的错误信息在 e.response.data.detail
    alert(e.response?.data?.detail || '批准失败')
  }
}

// "批准"按钮：按申请金额全额批准
function approveFull(item) {
  approve(item, item.amount_cents / 100)
}

// "减额"按钮：弹窗输入金额，默认填全额，老师可以改小
function approveReduce(item) {
  const input = prompt(
    '批准金额（元），不超过 ' + (item.amount_cents / 100),
    item.amount_cents / 100
  )
  if (input === null) return       // 点了取消

  const amount = Number(input)
  if (!amount || amount <= 0) return alert('金额必须大于 0')

  approve(item, amount)
}

// 拒绝：必须填原因，状态改成 REJECTED
async function reject(item) {
  const reason = prompt('拒绝原因：')
  if (reason === null) return
  if (!reason.trim()) return alert('请填写拒绝原因')

  try {
    await request.post(
      '/applications/' + item.id + '/reject',
      { reason: reason.trim() }
    )
    await loadData()
  } catch (e) {
    console.error(e)
    alert(e.response?.data?.detail || '拒绝失败')
  }
}
</script>
