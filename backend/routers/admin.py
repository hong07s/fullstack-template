"""管理员：基础配置（项目、账号、项目成员与财务分配）"""
import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from deps import current_user, require_role
from schemas import CreateProjectBody, CreateUserBody, AddMemberBody
from services import yuan_to_cents
from myDb import (
    db_list_users, dbadd, dbfind,
    db_add_project, db_get_project,
    db_add_project_member, db_add_project_finance,
)

router = APIRouter()

ALLOWED_ROLES = ("Admin", "Member", "Teacher", "Finance")


@router.get("/users")
def list_users(user=Depends(current_user)):
    require_role(user, "Admin")
    rows = db_list_users()
    return [dict(row) for row in rows]


@router.post("/users")
def create_user(body: CreateUserBody, user=Depends(current_user)):
    """新建账号并指定角色。"""
    require_role(user, "Admin")

    username = body.username.strip()
    if not username:
        raise HTTPException(status_code=400, detail="用户名不能为空")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="密码至少 6 位")
    if body.role not in ALLOWED_ROLES:
        raise HTTPException(status_code=400, detail="角色不合法")
    if dbfind(username) is not None:
        raise HTTPException(status_code=400, detail="用户名已存在")

    try:
        dbadd(username, body.password, body.role)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="用户名已存在")

    return {"code": 200, "msg": "已创建"}


@router.post("/projects")
def create_project(body: CreateProjectBody, user=Depends(current_user)):
    """新建项目：名称、初始预算、负责老师。"""
    require_role(user, "Admin")

    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="项目名称不能为空")

    budget_cents = yuan_to_cents(body.budget)
    if budget_cents <= 0:
        raise HTTPException(status_code=400, detail="预算必须大于 0")

    owner = dbfind(body.owner)
    if owner is None or owner["role"] != "Teacher":
        raise HTTPException(status_code=400, detail="负责老师账号不存在或不是老师")

    try:
        project_id = db_add_project(name, budget_cents, owner["username"])
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="项目名称已存在")

    return {"code": 200, "id": project_id}


@router.post("/projects/{project_id}/members")
def add_project_member(project_id: int, body: AddMemberBody, user=Depends(current_user)):
    """把成员加入项目；只有 Member 角色可以加入。"""
    require_role(user, "Admin")

    if db_get_project(project_id) is None:
        raise HTTPException(status_code=404, detail="项目不存在")

    member = dbfind(body.username.strip())
    if member is None or member["role"] != "Member":
        raise HTTPException(status_code=400, detail="成员账号不存在或不是成员")

    db_add_project_member(project_id, member["username"])
    return {"code": 200, "msg": "已加入"}


@router.post("/projects/{project_id}/finances")
def add_project_finance(project_id: int, body: AddMemberBody, user=Depends(current_user)):
    """把财务分配到项目；只有 Finance 角色可以分配。"""
    require_role(user, "Admin")

    if db_get_project(project_id) is None:
        raise HTTPException(status_code=404, detail="项目不存在")

    finance = dbfind(body.username.strip())
    if finance is None or finance["role"] != "Finance":
        raise HTTPException(status_code=400, detail="财务账号不存在或不是财务")

    db_add_project_finance(project_id, finance["username"])
    return {"code": 200, "msg": "已分配"}
