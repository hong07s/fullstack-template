# 后端工程

FastAPI + SQLite 实现的后端，位于 `backend/`。项目流程与 Git 规范见[根 README](../README.md)。

> **与模板要求的差异**：模板说明写的是"固定使用 Spring Boot"。本项目在学习阶段采用 FastAPI 实现同一套业务，
> 分层思路与 Spring Boot 对应：`main.py` ≈ Controller，`myDb.py` ≈ Repository，业务规则写在接口层。
> 如需改为 Spring Boot，需要按 `docs/02` 重新实现接口。

## 技术栈与版本

| 项 | 版本 |
|---|---|
| Python | 3.14.8（`D:\aaa_code\.venv`） |
| FastAPI | 0.163.2 |
| uvicorn | 0.54.0 |
| 数据库 | SQLite（`backend/database.db`，不提交） |

## 目录结构

```
backend/
├─ main.py           入口：创建 app、配置 CORS、挂载路由
├─ deps.py           鉴权与权限依赖（current_user / require_role）
├─ schemas.py        请求体模型（Pydantic）
├─ services.py       通用校验（元转分、预算检查）
├─ routers/
│  ├─ auth.py        登录与退出
│  ├─ projects.py    项目与经费概况
│  ├─ applications.py 申请、提交、取消、审批、结算
│  └─ admin.py       账号列表
├─ myDb.py           数据访问层：建表、查询、更新，只写 SQL
├─ requirements.txt  依赖清单
├─ database.db       本地数据库（.gitignore 已忽略）
└─ README.md
```

## 启动

在本目录（`backend/`）执行：

```powershell
# 依赖（已安装可跳过）
D:\aaa_code\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 启动
D:\aaa_code\.venv\Scripts\python.exe main.py
```

启动后：

- 接口文档：`http://127.0.0.1:8000/docs`
- 数据库表在启动时自动创建（`init_db()`），旧库会自动补 `role`、`token`、`reason` 列。

## 账号（初始化数据）

| 用户名 | 密码 | 角色 |
|---|---|---|
| admin | 123456 | Admin |
| member | 123456 | Member |
| teacher | 123456 | Teacher |
| finance | 123456 | Finance |

## 接口

除 `/login` 外都需要请求头 `Authorization: Bearer <token>`。

| 方法 | 路径 | 角色 | 说明 |
|---|---|---|---|
| POST | `/login` | — | 登录，返回 `role` 与 `token` |
| POST | `/logout` | 已登录 | 作废当前凭证 |
| GET | `/projects` | 已登录 | 项目列表 |
| GET | `/projects/{id}/summary` | 已登录 | 总预算 / 冻结 / 已使用 / 可用 |
| GET | `/applications?status=` | Member / Teacher / Finance | 按角色范围查询 |
| POST | `/applications` | Member | 新建草稿 |
| POST | `/applications/{id}/submit` | Member | 提交（校验预算） |
| POST | `/applications/{id}/cancel` | Member | 取消（需原因） |
| DELETE | `/applications/{id}` | Member | 删除草稿 |
| POST | `/applications/{id}/approve` | Teacher | 批准 / 减额 |
| POST | `/applications/{id}/reject` | Teacher | 拒绝（需原因） |
| POST | `/applications/{id}/settle` | Finance | 结算 |
| GET | `/users` | Admin | 账号与角色（不含密码） |
| POST | `/users` | Admin | 新建账号并指定角色 |
| POST | `/projects` | Admin | 新建项目（名称、预算、负责老师） |
| GET | `/projects/{id}/members` | Admin / Teacher / Finance | 项目成员与分配的财务 |
| POST | `/projects/{id}/members` | Admin | 把成员加入项目 |
| POST | `/projects/{id}/finances` | Admin | 把财务分配到项目 |

## 业务规则

- 金额一律用整数"分"存储，接口传"元"，最多两位小数；
- 状态流转：`DRAFT → PENDING_L1 → APPROVED/REJECTED → SETTLED`，`PENDING_L1`/`APPROVED` 可 `CANCELED`；
- 冻结 = 待审批的申请金额 + 已批准的批准金额；已使用 = 已结算的实际金额；
- 提交时校验项目可用金额，不足则拒绝；
- 老师只能审批自己负责项目的申请，且不能审批自己的申请；
- 成员只能看到并申请自己参加的项目（`project_member` 表维护关联）；
- 财务只能处理分配给自己的项目（`project_finance` 表维护关联）；老师 / 财务可查看各自范围内项目的成员与财务。

## 验证示例

```powershell
# 登录拿 token
curl -X POST http://127.0.0.1:8000/login -H "Content-Type: application/json" -d "{\"username\":\"member\",\"password\":\"123456\"}"

# 用 token 查项目
curl http://127.0.0.1:8000/projects -H "Authorization: Bearer <token>"
```

或直接用 `/docs` 页面逐个接口测试。

## 未完成 / 已知限制

- 密码明文存储，未做哈希；
- 单 token 模型，同一账号重新登录会让旧 token 失效；
- 财务暂无"分配项目"逻辑，可查看全部项目；
- 管理员只读，不支持新建项目/账号；
- 未使用数据库迁移工具，靠 `init_db()` 兼容旧库。
