"""
后端入口：接口层

职责：
- 校验身份（凭证）、角色、状态、金额
- 把数据库结果翻译成 HTTP 状态码
数据库操作全部在 myDb.py，本文件不写 SQL。
"""

import secrets

from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from myDb import *

init_db()

app = FastAPI()

# 允许跨域：前端 5173 访问后端 8000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- 身份与权限 ----------

def current_user(authorization: str = Header(default="")):
    """从请求头 Authorization: Bearer <token> 解析当前用户。"""
    token = authorization.replace("Bearer ", "").strip()
    user = db_find_by_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="未登录或登录已过期")
    return user


def require_role(user, *roles):
    if user["role"] not in roles:
        raise HTTPException(status_code=403, detail="没有权限执行该操作")


def owned_project_ids(user):
    """老师负责的项目 id 列表。"""
    return [p["id"] for p in db_list_projects_by_owner(user["username"])]


# ---------- 通用校验 ----------

def yuan_to_cents(amount: float) -> int:
    """元转分；超过两位小数直接报错，不做静默舍入。"""
    raw = amount * 100
    cents = round(raw)
    if abs(raw - cents) > 1e-6:
        raise HTTPException(status_code=400, detail="金额最多保留两位小数")
    return int(cents)


def ensure_budget(project_id, amount_cents):
    """提交/批准前检查项目可用金额是否足够。"""
    summary = db_project_summary(project_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    if amount_cents > summary["available"]:
        raise HTTPException(status_code=400, detail="项目可用金额不足")


# ---------- 请求体模型 ----------

class LoginBody(BaseModel):
    username: str
    password: str


class ApplicationBody(BaseModel):
    project_id: int
    title: str
    amount: float


class ApproveBody(BaseModel):
    approved_amount: float


class ReasonBody(BaseModel):
    reason: str


class SettleBody(BaseModel):
    actual_amount: float


# ---------- 登录 ----------

@app.post("/login")
def login(body: LoginBody):
    user = dbfind(body.username)

    if user is None or body.password != user["password"]:
        return {"code": 400, "msg": "账号或密码错误"}

    # 生成凭证并保存；同一账号重新登录会让旧凭证失效
    token = secrets.token_hex(16)
    db_set_token(user["username"], token)

    return {
        "code": 200,
        "msg": "登录成功",
        "role": user["role"],
        "token": token
    }


@app.post("/logout")
def logout(user=Depends(current_user)):
    db_clear_token(user["username"])
    return {"code": 200, "msg": "已退出"}


# ---------- 项目 ----------

@app.get("/projects")
def list_projects(user=Depends(current_user)):
    rows = db_list_projects()
    return [dict(row) for row in rows]


@app.get("/projects/{project_id}/summary")
def project_summary(project_id: int, user=Depends(current_user)):
    data = db_project_summary(project_id)
    if data is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return data


# ---------- 申请：查询 ----------

@app.get("/applications")
def list_applications(status: str = None, user=Depends(current_user)):
    """
    按角色返回可见范围：
    - 成员：只看自己的
    - 老师：只看自己负责项目里的
    - 财务：全部（暂未做项目分配）
    - 管理员：不可查看业务数据
    """
    require_role(user, "Member", "Teacher", "Finance")

    if user["role"] == "Member":
        rows = db_list_applications(applicant=user["username"], status=status)
    elif user["role"] == "Teacher":
        rows = db_list_applications(status=status, project_ids=owned_project_ids(user))
    else:
        rows = db_list_applications(status=status)

    return [dict(row) for row in rows]


# ---------- 申请：成员侧 ----------

@app.post("/applications")
def create_application(body: ApplicationBody, user=Depends(current_user)):
    require_role(user, "Member")

    amount_cents = yuan_to_cents(body.amount)
    if amount_cents <= 0:
        raise HTTPException(status_code=400, detail="金额必须大于 0")
    if not body.title.strip():
        raise HTTPException(status_code=400, detail="申请内容不能为空")
    if db_get_project(body.project_id) is None:
        raise HTTPException(status_code=404, detail="项目不存在")

    app_id = db_add_application(
        project_id=body.project_id,
        applicant=user["username"],
        title=body.title.strip(),
        amount_cents=amount_cents,
        status="DRAFT"
    )
    return {"code": 200, "id": app_id}


@app.post("/applications/{app_id}/submit")
def submit_application(app_id: int, user=Depends(current_user)):
    require_role(user, "Member")

    app_row = db_get_application(app_id)
    if app_row is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app_row["applicant"] != user["username"]:
        raise HTTPException(status_code=403, detail="只能提交自己的申请")
    if app_row["status"] != "DRAFT":
        raise HTTPException(status_code=400, detail="只有草稿可以提交")

    # 提交即冻结，必须先确认预算够
    ensure_budget(app_row["project_id"], app_row["amount_cents"])

    db_update_application(app_id, status="PENDING_L1")
    return {"code": 200, "msg": "已提交"}


@app.post("/applications/{app_id}/cancel")
def cancel_application(app_id: int, body: ReasonBody, user=Depends(current_user)):
    require_role(user, "Member")

    app_row = db_get_application(app_id)
    if app_row is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app_row["applicant"] != user["username"]:
        raise HTTPException(status_code=403, detail="只能取消自己的申请")
    if app_row["status"] not in ("PENDING_L1", "APPROVED"):
        raise HTTPException(status_code=400, detail="当前状态不能取消")
    if not body.reason.strip():
        raise HTTPException(status_code=400, detail="请填写取消原因")

    db_update_application(app_id, status="CANCELED", reason=body.reason.strip())
    return {"code": 200, "msg": "已取消"}


@app.delete("/applications/{app_id}")
def delete_application(app_id: int, user=Depends(current_user)):
    require_role(user, "Member")

    app_row = db_get_application(app_id)
    if app_row is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app_row["applicant"] != user["username"]:
        raise HTTPException(status_code=403, detail="只能删除自己的申请")
    if app_row["status"] != "DRAFT":
        raise HTTPException(status_code=400, detail="只有草稿可以删除")

    db_delete_application(app_id)
    return {"code": 200, "msg": "已删除"}


# ---------- 老师审批 ----------

@app.post("/applications/{app_id}/approve")
def approve_application(app_id: int, body: ApproveBody, user=Depends(current_user)):
    require_role(user, "Teacher")

    app_row = db_get_application(app_id)
    if app_row is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app_row["project_id"] not in owned_project_ids(user):
        raise HTTPException(status_code=403, detail="只能审批自己负责项目的申请")
    if app_row["applicant"] == user["username"]:
        raise HTTPException(status_code=400, detail="不能审批自己的申请")
    if app_row["status"] != "PENDING_L1":
        raise HTTPException(status_code=400, detail="只有待审批的申请可以批准")

    approved_cents = yuan_to_cents(body.approved_amount)
    if approved_cents <= 0:
        raise HTTPException(status_code=400, detail="批准金额必须大于 0")
    if approved_cents > app_row["amount_cents"]:
        raise HTTPException(status_code=400, detail="批准金额不能超过申请金额")

    db_update_application(app_id, status="APPROVED", approved_cents=approved_cents)
    return {"code": 200, "msg": "已批准"}


@app.post("/applications/{app_id}/reject")
def reject_application(app_id: int, body: ReasonBody, user=Depends(current_user)):
    require_role(user, "Teacher")

    app_row = db_get_application(app_id)
    if app_row is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app_row["project_id"] not in owned_project_ids(user):
        raise HTTPException(status_code=403, detail="只能审批自己负责项目的申请")
    if app_row["applicant"] == user["username"]:
        raise HTTPException(status_code=400, detail="不能审批自己的申请")
    if app_row["status"] != "PENDING_L1":
        raise HTTPException(status_code=400, detail="只有待审批的申请可以拒绝")
    if not body.reason.strip():
        raise HTTPException(status_code=400, detail="请填写拒绝原因")

    db_update_application(app_id, status="REJECTED", reason=body.reason.strip())
    return {"code": 200, "msg": "已拒绝"}


# ---------- 财务结算 ----------

@app.post("/applications/{app_id}/settle")
def settle_application(app_id: int, body: SettleBody, user=Depends(current_user)):
    require_role(user, "Finance")

    app_row = db_get_application(app_id)
    if app_row is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app_row["status"] != "APPROVED":
        raise HTTPException(status_code=400, detail="只有已批准的申请可以结算")

    actual_cents = yuan_to_cents(body.actual_amount)
    if actual_cents < 0:
        raise HTTPException(status_code=400, detail="实际花费不能为负数")
    if actual_cents > app_row["approved_cents"]:
        raise HTTPException(status_code=400, detail="实际花费不能超过批准金额")

    db_update_application(app_id, status="SETTLED", actual_cents=actual_cents)
    return {"code": 200, "msg": "已结算"}


# ---------- 管理员 ----------

@app.get("/users")
def list_users(user=Depends(current_user)):
    require_role(user, "Admin")
    rows = db_list_users()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
