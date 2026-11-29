<template>
  <div class="role-page">
    <header class="role-header">
      <div>
        <h1 class="role-title">项目成员</h1>
        <p class="role-sub">查看项目经费，提交并跟踪自己的申请</p>
      </div>
      <button class="btn btn-ghost" type="button" @click="goLogin">退出登录</button>
    </header>

    <section class="cards">
      <div class="card" v-for="p in projects" :key="p.id">
        <p class="card-label">{{ p.name }}</p>
        <p class="card-value">¥ {{ (p.budget_cents / 100).toFixed(2) }}</p>
      </div>
    </section>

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
                <button class="btn btn-sm btn-ghost" type="button" @click="submitApplication(item.id)">提交</button>
                <button class="btn btn-sm btn-danger" type="button" @click="deleteApplocation(item.id)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </section>
    <!-- 申请弹窗 -->
    <div class="modal-mask" v-if="showForm">
      <div class="modal">
        <h2 class="section-title">新建申请</h2>

        <label class="field">
          项目
          <select v-model.number="form.project_id">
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
import axios from 'axios'

const router = useRouter()
const projects = ref([])
const applications = ref([])
const showForm = ref(false)
const form = ref({ project_id: null, title: '', amount: null })

const statusMap = {
  DRAFT:      { text: '草稿',   cls: 'tag-done' },
  PENDING_L1: { text: '待审批', cls: 'tag-pending' },
  APPROVED:   { text: '已批准', cls: 'tag-approved' },
  REJECTED:   { text: '已拒绝', cls: 'tag-done' },
  CANCELED:   { text: '已取消', cls: 'tag-done' },
  SETTLED:    { text: '已结算', cls: 'tag-done' }
}

async function loadData() {
  const [pRes, aRes] = await Promise.all([
    axios.get('http://127.0.0.1:8000/projects'),
    axios.get('http://127.0.0.1:8000/applications')
  ])
  projects.value = pRes.data
  applications.value = aRes.data
}

onMounted(async () => {
  try { await loadData() } 
  catch (e) {
    console.error(e)
    alert('项目加载失败，请确认后端已启动')
  }
})

function openForm() {
  form.value = { project_id: projects.value[0]?.id ?? null, title: '', amount: null }
  showForm.value = true
}

async function submitForm() {
  if (!form.value.project_id) return alert('请选择项目')
  if (!form.value.title.trim()) return alert('请填写申请内容')
  if (!form.value.amount || form.value.amount <= 0) return alert('金额必须大于 0')

  try {
    const resp = await axios.post('http://127.0.0.1:8000/applications', form.value)
    if (resp.data.code !== 200) return alert(resp.data.msg || '保存失败')

    showForm.value = false
    await loadData()
  } catch (e) {
    console.error(e)
    alert('请求失败，请确认后端已启动')
  }
}

function goLogin() {
  router.push('/login')
}

function demo() {
  alert('演示版本，功能待实现')
}

const selected = ref(null)

function openDetail(item) {
  selected.value = item
}

function money(cents) {
  return (cents / 100).toFixed(2)
}

function projectName(id) {
  return projects.value.find(p => p.id === id)?.name ?? '未知项目'
}

async function deleteApplocation(id) {
  try {
    await axios.delete('http://127.0.0.1:8000/applications/' + id)
    await loadData()
  } catch (e) {
    alert('删除失败')
  }
}

async function submitApplication(id) {
  try {
    await axios.post('http://127.0.0.1:8000/applications/' + id + '/submit')
    await loadData()
  } catch (e) {
    alert('提交失败')
  }
}


</script>
