"""
后端入口：只负责"接口层"

职责分工：
- main.py   接收请求、校验身份与状态、把结果翻译成 HTTP 状态码
- myDb.py   只写 SQL，不判断业务规则
- database.db  SQLite 数据文件

注意：目前还没有登录凭证（token），所以部分接口里的用户是写死的，
      后续加权限时只需要改这些"取当前用户"的地方。
"""

from fastapi import FastAPI, Header, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from myDb import *

# 启动时建表（已存在则跳过），所以别人拿到仓库后不用手动执行 SQL
init_db()

app = FastAPI()

# 允许跨域：前端 5173 访问后端 8000 需要它，否则浏览器会拦下响应
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- 请求体模型：定义"前端必须传什么" ----------

class LoginBody(BaseModel):
    username: str
    password: str


class ApplicationBody(BaseModel):
    project_id: int
    title: str
    amount: float        # 单位是元，后端会转成分再存


class ApproveBody(BaseModel):
    approved_amount: float   # 老师批准多少元（可以小于申请金额）


# ---------- 登录 ----------

@app.post("/login")
def login(body: LoginBody):
    user = dbfind(body.username)

    # 用户不存在或密码不对，都返回同一句提示，避免暴露"这个账号存在"
    if user is None or body.password != user["password"]:
        return {
            "code": 400,
            "msg": "账号或密码错误"
        }

    # 返回角色，前端据此跳转不同页面
    return {
        "code": 200,
        "msg": "登录成功",
        "role": user["role"]
    }


# ---------- 项目 ----------

@app.get("/projects")
def list_projects():
    rows = db_list_projects()
    # sqlite3.Row 不能直接序列化成 JSON，要先转 dict
    return [dict(row) for row in rows]


@app.get("/projects/{project_id}/summary")
def project_summary(project_id: int):
    """项目经费概况：总预算 / 冻结 / 已使用 / 可用。"""
    data = db_project_summary(project_id)
    if data is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return data


# ---------- 管理员：基础配置 ----------

@app.get("/users")
def list_users():
    """账号与角色列表；不返回密码。"""
    rows = db_list_users()
    return [dict(row) for row in rows]


# ---------- 申请：成员侧 ----------

@app.get("/applications")
def list_my_applications(applicant: str = "member", status: str = None):
    """
    查询申请列表，两个参数都可省略：
    - applicant：按申请人过滤（临时，等凭证做好改成登录用户）
    - status：按状态过滤，如 PENDING_L1
    """
    rows = db_list_applications(applicant=applicant, status=status)
    return [dict(row) for row in rows]


@app.post("/applications")
def create_application(body: ApplicationBody):
    """新建申请，先存成草稿（DRAFT），提交是另一个动作。"""

    # 元 -> 分：数据库里统一用整数分，避免浮点误差
    amount_cents = int(round(body.amount * 100))

    if amount_cents <= 0:
        return {"code": 400, "msg": "金额必须大于 0"}
    if not body.title.strip():
        return {"code": 400, "msg": "申请内容不能为空"}

    app_id = db_add_application(
        project_id=body.project_id,
        applicant="member",          # 临时，等凭证做好改成登录用户
        title=body.title.strip(),
        amount_cents=amount_cents,
        status="DRAFT"
    )
    return {"code": 200, "id": app_id}


@app.post("/applications/{app_id}/submit")
def submit_application(app_id: int):
    """草稿 -> 待审批。提交后这笔钱开始被冻结。"""
    app = db_get_application(app_id)

    if app is None:
        raise HTTPException(404)
    if app["status"] != "DRAFT":
        raise HTTPException(400, "只有草稿可以提交")

    db_update_application(app_id, status="PENDING_L1")
    return {"code": 200, "msg": "已提交"}


@app.delete("/applications/{app_id}")
def delete_application(app_id):
    """
    删除申请。

    注意：目前只判断"删没删到"，没有校验状态和归属，
          严格来说只应该允许删除自己的草稿，等加凭证时一起补。
    """
    if not db_delete_application(app_id):
        raise HTTPException(status_code=404, detail="申请不存在")
    return {"code": 200, "msg": "已删除"}


# ---------- 老师审批 ----------

@app.post("/applications/{app_id}/approve")
def approve_application(app_id: int, body: ApproveBody):
    """批准或减额批准：待审批 -> 已批准，同时记下批准金额。"""
    app = db_get_application(app_id)

    if app is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app["status"] != "PENDING_L1":
        raise HTTPException(status_code=400, detail="只有待审批的申请可以批准")

    approved_cents = int(round(body.approved_amount * 100))

    # 0 元应该走"拒绝"，不是"批准"
    if approved_cents <= 0:
        raise HTTPException(status_code=400, detail="批准金额必须大于 0")
    # 批准金额不能超过申请金额（减额可以，增额不行）
    if approved_cents > app["amount_cents"]:
        raise HTTPException(status_code=400, detail="批准金额不能超过申请金额")

    db_update_application(app_id, status="APPROVED", approved_cents=approved_cents)
    return {"code": 200, "msg": "已批准"}


@app.post("/applications/{app_id}/reject")
def reject_application(app_id: int):
    """拒绝：待审批 -> 已拒绝，冻结的钱会自动释放（按状态算，不单独记）。"""
    app = db_get_application(app_id)

    if app is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app["status"] != "PENDING_L1":
        raise HTTPException(status_code=400, detail="只有待审批的申请可以拒绝")

    db_update_application(app_id, status="REJECTED")
    return {"code": 200, "msg": "已拒绝"}


# ---------- 财务结算 ----------

class SettleBody(BaseModel):
    actual_amount: float   # 实际花费，单位元


@app.post("/applications/{app_id}/settle")
def settle_application(app_id: int, body: SettleBody):
    """
    结算：已批准 -> 已结算，记录实际花费。
    结算后冻结释放，实际金额计入已使用，差额回到可用。
    """
    app = db_get_application(app_id)

    if app is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app["status"] != "APPROVED":
        raise HTTPException(status_code=400, detail="只有已批准的申请可以结算")

    actual_cents = int(round(body.actual_amount * 100))

    # 0 元允许（表示最终没花钱）
    if actual_cents < 0:
        raise HTTPException(status_code=400, detail="实际花费不能为负数")
    if actual_cents > app["approved_cents"]:
        raise HTTPException(status_code=400, detail="实际花费不能超过批准金额")

    db_update_application(app_id, status="SETTLED", actual_cents=actual_cents)
    return {"code": 200, "msg": "已结算"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
