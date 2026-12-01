# 前端工程

Vue 3 + Vite 实现的前端，位于 `frontend/`。项目流程与 Git 规范见[根 README](../README.md)。

## 技术栈与版本

| 项 | 版本 |
|---|---|
| Vue | 3.5.44 |
| Vite | 8.3.8 |
| vue-router | 4.6.5 |
| axios | 1.21.1 |
| 语言 | JavaScript |
| 包管理器 | npm 11.x |
| Node.js | 24.x |

## 目录结构

```
frontend/
├─ index.html            入口 HTML
├─ src/
│  ├─ main.js            创建应用并挂载
│  ├─ App.vue            只放 <RouterView />
│  ├─ auth.js            token 的存取
│  ├─ api/request.js     统一 axios 实例（baseURL、token、401 处理）
│  ├─ router/index.js    路由表 + 登录守卫
│  ├─ assets/role.css    角色页共用样式（卡片、表格、按钮、弹窗）
│  ├─ style.css          Vite 模板自带全局样式
│  └─ components/        Login / Register / Member / Teacher / Finance / Admin
└─ vite.config.js
```

## 命令

在本目录（`frontend/`）执行：

```powershell
npm install      # 安装依赖（首次或依赖变更后）
npm run dev      # 开发启动，默认 http://localhost:5173/
npm run build    # 构建到 dist/
npm run preview  # 预览构建结果
```

## 页面

| 路径 | 角色 | 说明 |
|---|---|---|
| `/login` | 所有人 | 登录，成功后按角色跳转 |
| `/register` | 所有人 | 注册页（界面占位，后端未实现） |
| `/member` | 成员 | 经费卡片、我的申请、新建/提交/取消/删除 |
| `/teacher` | 老师 | 待审批列表、批准/减额/拒绝 |
| `/finance` | 财务 | 待结算、登记结算、已结算记录 |
| `/admin` | 管理员 | 项目与账号列表（只读） |

除 `/login`、`/register` 外，路由都要求已登录（`meta.auth`），未登录会被重定向到登录页。

## 与后端通信

- 后端地址只在 `src/api/request.js` 里配置一次，各页面使用相对路径，如 `request.get('/projects')`；
- 登录成功后 token 存入 `localStorage`，请求拦截器自动加 `Authorization: Bearer <token>`；
- 任何接口返回 401，会自动清除凭证并跳回 `/login`。

## 验证步骤

1. 启动后端（见 `backend/README.md`）；
2. `npm run dev`，浏览器打开 `http://localhost:5173/`；
3. 用 `member / 123456` 登录，应进入 `/member`，能看到项目经费与申请列表；
4. F12 → Network 查看 `/projects`、`/applications` 请求，应返回 200；
5. 依次用 `teacher / finance / admin` 登录，确认跳转到对应页面。

## 未完成 / 已知限制

- 注册页只是界面，后端没有注册接口；
- 成员只能看到全部项目，尚未实现"只属于自己项目"；
- 管理员页只读，不能新建项目或账号；
- 后端地址硬编码，没有用环境变量（`import.meta.env`）。

## 官方入口

- [Vue 文档](https://cn.vuejs.org/guide/quick-start.html)
- [Vite 文档](https://vite.dev/guide/)
- [Vue Router 文档](https://router.vuejs.org/zh/)
