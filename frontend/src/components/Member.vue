<template>
  <!-- 成员页：查看项目经费、新建/提交/删除自己的申请 -->
  <div class="role-page">
    <header class="role-header">
      <div>
        <h1 class="role-title">项目成员</h1>
        <p class="role-sub">查看项目经费，提交并跟踪自己的申请</p>
      </div>
      <button class="btn btn-ghost" type="button" @click="goLogin">退出登录</button>
    </header>

    <!-- 经费卡片：一个项目一张，数字来自 /projects/{id}/summary -->
    <section class="cards">
      <div class="card" v-for="p in projects" :key="p.id">
        <p class="card-label">{{ p.name }}</p>

        <!-- summaries 按项目 id 存放，数据没回来前先显示占位 -->
        <template v-if="summaries[p.id]">
          <p class="card-value">¥ {{ money(summaries[p.id].available) }}</p>
          <p class="card-hint">可用</p>

          <dl class="card-rows">
            <div><dt>总预算</dt><dd>¥ {{ money(summaries[p.id].budget) }}</dd></div>
            <div><dt>冻结</dt><dd>¥ {{ money(summaries[p.id].frozen) }}</dd></div>
            <div><dt>已使用</dt><dd>¥ {{ money(summaries[p.id].used) }}</dd></div>
          </dl>
        </template>

        <p v-else class="card-hint">经费加载中…</p>
      </div>
    </section>

    <!-- 申请列表：状态通过 statusMap 翻译成中文和颜色 -->
    <section>
      <h2 class="section-title">我的申请</h2>
      <table class="table">
        <thead>
          <tr>
            <th>申请内容</th>
            <th>申请金额</th>
            <th>批准金额</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in applications" :key="item.id">
            <td>{{ item.title }}</td>
            <td>¥ {{ (item.amount_cents / 100).toFixed(2) }}</td>
            <td>
              <template v-if="item.approved_cents !== null">
                ¥ {{ (item.approved_cents / 100).toFixed(2) }}
              </template>
              <template v-else>—</template>
            </td>
            <td><span class="tag" :class="statusMap[item.status].cls">{{ statusMap[item.status].text }}</span></td>
            <td>
              <div class="row-actions">
                <button class="btn btn-sm" type="button" @click="openDetail(item)">查看</button>

                <!-- 只有草稿能修改、提交或删除 -->
                <button
                  v-if="item.status === 'DRAFT'"
                  class="btn btn-sm btn-ghost"
                  type="button"
                  @click="openEdit(item)"
                >修改</button>
                <button
                  v-if="item.status === 'DRAFT'"
                  class="btn btn-sm btn-ghost"
                  type="button"
                  @click="submitApplication(item.id)"
                >提交</button>
                <button
                  v-if="item.status === 'DRAFT'"
                  class="btn btn-sm btn-danger"
                  type="button"
                  @click="deleteApplication(item.id)"
                >删除</button>

                <!-- 待审批、已批准可以取消（保留记录） -->
                <button
                  v-if="item.status === 'PENDING_L1' || item.status === 'APPROVED'"
                  class="btn btn-sm btn-ghost"
                  type="button"
                  @click="cancelApplication(item.id)"
                >取消</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </section>
    <!-- 申请弹窗 -->
    <div class="modal-mask" v-if="showForm">
      <div class="modal">
        <h2 class="section-title">{{ editingId ? '修改申请' : '新建申请' }}</h2>

        <label class="field">
          项目
          <select v-model.number="form.project_id" :disabled="!!editingId">
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </label>

        <label class="field">
          申请内容
          <input v-model="form.title" type="text" placeholder="例如：实验用内存条" />
        </label>

        <label class="field">
          金额（元）
          <input v-model.number="form.amount" type="number" min="1" step="0.01" />
        </label>

        <div class="modal-actions">
          <button class="btn btn-ghost" type="button" @click="showForm = false">取消</button>
          <button class="btn" type="button" @click="submitForm">确认保存</button>
        </div>
      </div>
    </div>
  </div>
  <!-- 查看详情弹窗 -->
  <div class="modal-mask" v-if="selected">
    <div class="modal">
      <h2 class="section-title">申请详情</h2>

      <dl class="detail">
        <dt>申请内容</dt>
        <dd>{{ selected.title }}</dd>

        <dt>项目</dt>
        <dd>{{ projectName(selected.project_id) }}</dd>

        <dt>申请金额</dt>
        <dd>¥ {{ money(selected.amount_cents) }}</dd>

        <dt>批准金额</dt>
        <dd>{{ selected.approved_cents === null ? '—' : '¥ ' + money(selected.approved_cents) }}</dd>

        <dt>实际花费</dt>
        <dd>{{ selected.actual_cents === null ? '尚未结算' : '¥ ' + money(selected.actual_cents) }}</dd>

        <dt>状态</dt>
        <dd>{{ statusMap[selected.status].text }}</dd>

        <dt>创建时间</dt>
        <dd>{{ selected.created_at }}</dd>
      </dl>

      <div class="modal-actions">
        <button class="btn" type="button" @click="selected = null">关闭</button>
      </div>
    </div>
  </div>

  <button id="application" type="button" @click="openForm">申请经费</button>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { ref, onMounted } from 'vue'
import request from '../api/request'
import { clearToken } from '../auth'

const router = useRouter()

// ---------- 页面状态 ----------
const projects = ref([])        // 项目列表（决定卡片和下拉框）
const applications = ref([])    // 我的申请列表（决定表格）
const summaries = ref({})       // 每个项目的经费概况，按 project_id 存
const showForm = ref(false)     // 是否显示"新建申请"弹窗
const editingId = ref(null)     // 非空表示正在修改某条草稿
const form = ref({ project_id: null, title: '', amount: null })
const selected = ref(null)      // 查看详情时选中的那条申请

// 后端返回的是英文状态码，这里映射成中文和标签样式
const statusMap = {
  DRAFT:      { text: '草稿',   cls: 'tag-done' },
  PENDING_L1: { text: '待审批', cls: 'tag-pending' },
  APPROVED:   { text: '已批准', cls: 'tag-approved' },
  REJECTED:   { text: '已拒绝', cls: 'tag-done' },
  CANCELED:   { text: '已取消', cls: 'tag-done' },
  SETTLED:    { text: '已结算', cls: 'tag-done' }
}

// ---------- 数据加载 ----------
async function loadData() {
  // 项目和申请互不依赖，用 Promise.all 并行请求
  const [pRes, aRes] = await Promise.all([
    request.get('/projects'),
    request.get('/applications')
  ])
  projects.value = pRes.data
  applications.value = aRes.data

  // 再为每个项目单独取一次经费概况（可用/冻结/已使用）
  const sRes = await Promise.all(
    pRes.data.map(p => request.get('/projects/' + p.id + '/summary'))
  )
  // 转成 { 项目id: 概况 } 的形式，模板里好取值
  summaries.value = Object.fromEntries(sRes.map(r => [r.data.project_id, r.data]))
}

// 进入页面时加载一次；提交/删除后也会再次调用
onMounted(async () => {
  try { await loadData() }
  catch (e) {
    console.error(e)
    if (e.response?.status === 401) return   // 凭证失效，拦截器会跳登录页
    alert('项目加载失败，请确认后端已启动')
  }
})

// ---------- 新建 / 修改申请 ----------
function openForm() {
  // 打开弹窗，默认选中第一个项目
  editingId.value = null
  form.value = { project_id: projects.value[0]?.id ?? null, title: '', amount: null }
  showForm.value = true
}

function openEdit(item) {
  // 修改草稿：把现有内容填进表单，项目不允许改
  editingId.value = item.id
  form.value = {
    project_id: item.project_id,
    title: item.title,
    amount: item.amount_cents / 100
  }
  showForm.value = true
}

async function submitForm() {
  // 前端先做基础校验，后端还会再校验一次
  if (!form.value.project_id) return alert('请选择项目')
  if (!form.value.title.trim()) return alert('请填写申请内容')
  if (!form.value.amount || form.value.amount <= 0) return alert('金额必须大于 0')

  try {
    let resp
    if (editingId.value) {
      // 修改草稿：项目不变，只提交用途和金额
      resp = await request.put('/applications/' + editingId.value, {
        title: form.value.title,
        amount: form.value.amount
      })
    } else {
      resp = await request.post('/applications', form.value)
    }

    if (resp.data.code !== 200) return alert(resp.data.msg || '保存失败')

    showForm.value = false
    editingId.value = null
    await loadData()          // 刷新列表
  } catch (e) {
    console.error(e)
    if (e.response?.status === 401) return
    alert(e.response?.data?.detail || '请求失败，请确认后端已启动')
  }
}

// ---------- 查看详情 ----------
function openDetail(item) {
  selected.value = item        // 直接复用列表里的数据，不用再请求
}

// ---------- 小工具 ----------
function money(cents) {
  // 数据库存"分"，显示时转"元"并保留两位
  return (cents / 100).toFixed(2)
}

function projectName(id) {
  // 用 project_id 找项目名；找不到就给个兜底文字
  return projects.value.find(p => p.id === id)?.name ?? '未知项目'
}

// 退出登录：通知后端作废凭证，再清本地并回登录页
async function goLogin() {
  try { await request.post('/logout') } catch (e) { /* 已失效也无所谓 */ }
  clearToken()
  router.push('/login')
}

// ---------- 删除 / 提交 / 取消 ----------
async function deleteApplication(id) {
  try {
    await request.delete('/applications/' + id)
    await loadData()
  } catch (e) {
    alert(e.response?.data?.detail || '删除失败')
  }
}

async function submitApplication(id) {
  try {
    // 提交是 POST，路径后面加 /submit；成功后状态会变成待审批
    await request.post('/applications/' + id + '/submit')
    await loadData()
  } catch (e) {
    alert(e.response?.data?.detail || '提交失败')
  }
}

// 取消申请：必须填原因，状态会变成 CANCELED，记录保留
async function cancelApplication(id) {
  const reason = prompt('取消原因：')
  if (reason === null) return
  if (!reason.trim()) return alert('请填写取消原因')

  try {
    await request.post(
      '/applications/' + id + '/cancel',
      { reason: reason.trim() }
    )
    await loadData()
  } catch (e) {
    alert(e.response?.data?.detail || '取消失败')
  }
}
</script>
