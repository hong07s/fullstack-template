<template>
  <!-- 管理员页：维护项目、账号与角色，不参与申请/审批/结算 -->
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

    <!-- 项目列表 -->
    <section>
      <div class="section-head">
        <h2 class="section-title">项目</h2>
        <button class="btn btn-sm" type="button" @click="openProjectForm">新建项目</button>
      </div>

      <table class="table">
        <thead>
          <tr>
            <th>项目名称</th>
            <th>负责人账号</th>
            <th>初始预算</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in projects" :key="item.id">
            <td>{{ item.name }}</td>
            <td>{{ item.owner }}</td>
            <td>¥ {{ money(item.budget_cents) }}</td>
            <td>
              <button class="btn btn-sm btn-ghost" type="button" @click="openMembers(item)">成员</button>
            </td>
          </tr>
          <tr v-if="!projects.length">
            <td colspan="4" style="color: #9ca3af">暂无项目</td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- 账号列表 -->
    <section style="margin-top: 28px">
      <div class="section-head">
        <h2 class="section-title">账号与角色</h2>
        <button class="btn btn-sm" type="button" @click="openUserForm">新建账号</button>
      </div>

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

    <!-- 弹窗：新建项目 -->
    <div class="modal-mask" v-if="showProjectForm">
      <div class="modal">
        <h2 class="section-title">新建项目</h2>

        <label class="field">
          项目名称
          <input v-model="projectForm.name" type="text" placeholder="例如：人工智能实验室" />
        </label>

        <label class="field">
          初始预算（元）
          <input v-model.number="projectForm.budget" type="number" min="1" step="0.01" />
        </label>

        <label class="field">
          负责老师
          <select v-model="projectForm.owner">
            <option v-for="t in teachers" :key="t.id" :value="t.username">{{ t.username }}</option>
          </select>
        </label>

        <div class="modal-actions">
          <button class="btn btn-ghost" type="button" @click="showProjectForm = false">取消</button>
          <button class="btn" type="button" @click="submitProject">创建</button>
        </div>
      </div>
    </div>

    <!-- 弹窗：新建账号 -->
    <div class="modal-mask" v-if="showUserForm">
      <div class="modal">
        <h2 class="section-title">新建账号</h2>

        <label class="field">
          用户名
          <input v-model="userForm.username" type="text" />
        </label>

        <label class="field">
          初始密码
          <input v-model="userForm.password" type="text" placeholder="至少 6 位" />
        </label>

        <label class="field">
          角色
          <select v-model="userForm.role">
            <option value="Member">成员</option>
            <option value="Teacher">老师</option>
            <option value="Finance">财务</option>
            <option value="Admin">管理员</option>
          </select>
        </label>

        <div class="modal-actions">
          <button class="btn btn-ghost" type="button" @click="showUserForm = false">取消</button>
          <button class="btn" type="button" @click="submitUser">创建</button>
        </div>
      </div>
    </div>

    <!-- 弹窗：项目成员 -->
    <div class="modal-mask" v-if="memberPanel">
      <div class="modal">
        <h2 class="section-title">项目：{{ memberPanel.project.name }}</h2>

        <p class="card-label">成员</p>
        <p v-if="!memberPanel.members.length" style="color: #9ca3af; font-size: 14px">暂无成员</p>
        <ul v-else class="member-list">
          <li v-for="name in memberPanel.members" :key="name">{{ name }}</li>
        </ul>

        <label class="field">
          添加成员
          <select v-model="selectedMember">
            <option value="" disabled>选择成员账号</option>
            <option v-for="u in members" :key="u.id" :value="u.username">{{ u.username }}</option>
          </select>
        </label>

        <p class="card-label">财务</p>
        <p v-if="!memberPanel.finances.length" style="color: #9ca3af; font-size: 14px">未分配财务</p>
        <ul v-else class="member-list">
          <li v-for="name in memberPanel.finances" :key="name">{{ name }}</li>
        </ul>

        <label class="field">
          分配财务
          <select v-model="selectedFinance">
            <option value="" disabled>选择财务账号</option>
            <option v-for="u in finances" :key="u.id" :value="u.username">{{ u.username }}</option>
          </select>
        </label>

        <div class="modal-actions">
          <button class="btn btn-ghost" type="button" @click="memberPanel = null">关闭</button>
          <button class="btn btn-ghost" type="button" @click="addMember">加入成员</button>
          <button class="btn" type="button" @click="addFinance">分配财务</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { ref, computed, onMounted } from 'vue'
import request from '../api/request'
import { clearToken } from '../auth'

const router = useRouter()

const projects = ref([])
const users = ref([])

// 弹窗状态
const showProjectForm = ref(false)
const showUserForm = ref(false)
const memberPanel = ref(null)      // { project, members: [], finances: [] }
const selectedMember = ref('')
const selectedFinance = ref('')

const projectForm = ref({ name: '', budget: null, owner: '' })
const userForm = ref({ username: '', password: '', role: 'Member' })

// 后端存英文角色名，页面显示中文
const roleMap = {
  Admin: '管理员',
  Member: '成员',
  Teacher: '老师',
  Finance: '财务'
}

// 新建项目时只能选老师账号
const teachers = computed(() => users.value.filter(u => u.role === 'Teacher'))
// 只能把成员加入项目
const members = computed(() => users.value.filter(u => u.role === 'Member'))
// 财务账号，用于分配到项目
const finances = computed(() => users.value.filter(u => u.role === 'Finance'))

async function loadData() {
  const [pRes, uRes] = await Promise.all([
    request.get('/projects'),
    request.get('/users')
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

// ---------- 新建项目 ----------
function openProjectForm() {
  projectForm.value = {
    name: '',
    budget: null,
    owner: teachers.value[0]?.username ?? ''
  }
  showProjectForm.value = true
}

async function submitProject() {
  if (!projectForm.value.name.trim()) return alert('请填写项目名称')
  if (!projectForm.value.budget || projectForm.value.budget <= 0) return alert('预算必须大于 0')
  if (!projectForm.value.owner) return alert('请选择负责老师')

  try {
    await request.post('/projects', projectForm.value)
    showProjectForm.value = false
    await loadData()
  } catch (e) {
    alert(e.response?.data?.detail || '创建失败')
  }
}

// ---------- 新建账号 ----------
function openUserForm() {
  userForm.value = { username: '', password: '', role: 'Member' }
  showUserForm.value = true
}

async function submitUser() {
  if (!userForm.value.username.trim()) return alert('请填写用户名')
  if (userForm.value.password.length < 6) return alert('密码至少 6 位')

  try {
    await request.post('/users', userForm.value)
    showUserForm.value = false
    await loadData()
  } catch (e) {
    alert(e.response?.data?.detail || '创建失败')
  }
}

// ---------- 项目成员与财务 ----------
async function openMembers(project) {
  try {
    const resp = await request.get('/projects/' + project.id + '/members')
    memberPanel.value = {
      project,
      members: resp.data.members,
      finances: resp.data.finances
    }
    selectedMember.value = ''
    selectedFinance.value = ''
  } catch (e) {
    alert(e.response?.data?.detail || '加载成员失败')
  }
}

async function addMember() {
  if (!selectedMember.value) return alert('请选择成员')

  try {
    await request.post(
      '/projects/' + memberPanel.value.project.id + '/members',
      { username: selectedMember.value }
    )
    memberPanel.value.members.push(selectedMember.value)
    selectedMember.value = ''
  } catch (e) {
    alert(e.response?.data?.detail || '添加失败')
  }
}

async function addFinance() {
  if (!selectedFinance.value) return alert('请选择财务')

  try {
    await request.post(
      '/projects/' + memberPanel.value.project.id + '/finances',
      { username: selectedFinance.value }
    )
    memberPanel.value.finances.push(selectedFinance.value)
    selectedFinance.value = ''
  } catch (e) {
    alert(e.response?.data?.detail || '分配失败')
  }
}

// 金额：数据库存分，显示转元
function money(cents) {
  return (cents / 100).toFixed(2)
}

// 退出登录：通知后端作废凭证，再清本地并回登录页
async function goLogin() {
  try { await request.post('/logout') } catch (e) { /* 已失效也无所谓 */ }
  clearToken()
  router.push('/login')
}
</script>
