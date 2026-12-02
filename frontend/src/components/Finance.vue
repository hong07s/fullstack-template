<template>
  <!-- 财务页：查看已批准申请，登记实际花费；下方是已结算记录 -->
  <div class="role-page">
    <header class="role-header">
      <div>
        <h1 class="role-title">财务</h1>
        <p class="role-sub">对已批准的申请登记实际花费</p>
      </div>
      <button class="btn btn-ghost" type="button" @click="goLogin">退出登录</button>
    </header>

    <!-- 统计卡片：数字由表格数据实时计算 -->
    <section class="cards">
      <div class="card">
        <p class="card-label">待结算</p>
        <p class="card-value">{{ items.length }}</p>
      </div>
      <div class="card">
        <p class="card-label">已结算合计</p>
        <p class="card-value">¥ {{ (settledTotal / 100).toFixed(2) }}</p>
      </div>
    </section>

    <section>
      <h2 class="section-title">待结算申请</h2>
      <table class="table">
        <thead>
          <tr>
            <th>申请人</th>
            <th>申请内容</th>
            <th>项目</th>
            <th>批准金额</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td>{{ item.applicant }}</td>
            <td>{{ item.title }}</td>
            <td>{{ projectName(item.project_id) }}</td>
            <td>¥ {{ (item.approved_cents / 100).toFixed(2) }}</td>
            <td>
              <button class="btn btn-sm" type="button" @click="settle(item)">登记结算</button>
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- 已结算记录：状态为 SETTLED 的申请，显示实际花费 -->
    <section style="margin-top: 28px">
      <h2 class="section-title">已结算申请</h2>
      <table class="table">
        <thead>
          <tr>
            <th>申请人</th>
            <th>申请内容</th>
            <th>项目</th>
            <th>申请金额</th>
            <th>批准金额</th>
            <th>实际花费</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in settled" :key="item.id">
            <td>{{ item.applicant }}</td>
            <td>{{ item.title }}</td>
            <td>{{ projectName(item.project_id) }}</td>
            <td>¥ {{ (item.amount_cents / 100).toFixed(2) }}</td>
            <td>¥ {{ (item.approved_cents / 100).toFixed(2) }}</td>
            <td>¥ {{ (item.actual_cents / 100).toFixed(2) }}</td>
          </tr>
          <tr v-if="!settled.length">
            <td colspan="6" style="color: #9ca3af">暂无已结算申请</td>
          </tr>
        </tbody>
      </table>
    </section>
    <!-- 项目成员：财务可查看分配给自己的项目的成员 -->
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
import { ref, computed, onMounted } from 'vue'
import request from '../api/request'
import { clearToken } from '../auth'

const router = useRouter()

// items = 待结算（已批准），settled = 已结算记录
const items = ref([])
const settled = ref([])
const projects = ref([])
const memberRows = ref([])   // 每个项目的成员与财务

// 已结算总金额（单位：分），由列表自动算出来，不用再请求接口
const settledTotal = computed(() =>
  settled.value.reduce((sum, item) => sum + (item.actual_cents || 0), 0)
)

async function loadData() {
    const [pRes, aRes, sRes] = await Promise.all([
      request.get('/projects'),
      request.get('/applications?status=APPROVED'),
      request.get('/applications?status=SETTLED')
    ])
    projects.value = pRes.data
    items.value = aRes.data
    settled.value = sRes.data

    // 逐个取项目的成员与财务（后端会校验是否分配给当前财务）
    const mRes = await Promise.all(
      pRes.data.map(p => request.get('/projects/' + p.id + '/members'))
    )
    memberRows.value = mRes.map((r, i) => ({
      project: pRes.data[i],
      members: r.data.members,
      finances: r.data.finances
    }))
}
onMounted(async () => {
  try { await loadData() }
  catch (e) {
    console.error(e)
    if (e.response?.status === 401) return
    alert('项目加载失败，请确认后端已启动')
  }
})

// 退出登录：通知后端作废凭证，再清本地并回登录页
async function goLogin() {
  try { await request.post('/logout') } catch (e) { /* 已失效也无所谓 */ }
  clearToken()
  router.push('/login')
}

// 用 project_id 找项目名；找不到给兜底文字
function projectName(id) {
  return projects.value.find(p => p.id === id)?.name ?? '未知项目'
}

// 登记结算：输入实际花费，成功后刷新列表
async function settle(item) {
  const max = item.approved_cents / 100
  const input = prompt('实际花费（元），不超过 ' + max, max)
  if (input === null) return          // 点了取消

  const amount = Number(input)
  if (Number.isNaN(amount) || amount < 0) return alert('金额不能为负数')

  try {
    await request.post(
      '/applications/' + item.id + '/settle',
      { actual_amount: amount }
    )
    await loadData()                  // 结算后这条从待结算列表移到已结算表格
  } catch (e) {
    console.error(e)
    alert(e.response?.data?.detail || '结算失败')
  }
}
</script>
