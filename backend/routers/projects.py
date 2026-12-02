"""项目查询、经费概况与成员查看"""
from fastapi import APIRouter, Depends, HTTPException

from deps import current_user, owned_project_ids, finance_project_ids
from myDb import (
    db_list_projects,
    db_list_projects_by_owner,
    db_list_member_projects,
    db_list_finance_projects,
    db_project_summary,
    db_is_project_member,
    db_list_project_members,
    db_list_project_finances,
    db_get_project,
)

router = APIRouter()


@router.get("/projects")
def list_projects(user=Depends(current_user)):
    """
    按角色返回可见项目：
    - 成员：只返回自己参加的项目
    - 老师：只返回自己负责的项目
    - 财务：只返回分配给自己的项目
    - 管理员：全部
    """
    if user["role"] == "Member":
        rows = db_list_member_projects(user["username"])
    elif user["role"] == "Teacher":
        rows = db_list_projects_by_owner(user["username"])
    elif user["role"] == "Finance":
        rows = db_list_finance_projects(user["username"])
    else:
        rows = db_list_projects()

    return [dict(row) for row in rows]


@router.get("/projects/{project_id}/summary")
def project_summary(project_id: int, user=Depends(current_user)):
    """项目经费概况；按角色限制可见范围。"""

    if user["role"] == "Member" and not db_is_project_member(project_id, user["username"]):
        raise HTTPException(status_code=403, detail="你不在该项目中")
    if user["role"] == "Teacher" and project_id not in owned_project_ids(user):
        raise HTTPException(status_code=403, detail="只能查看自己负责的项目")
    if user["role"] == "Finance" and project_id not in finance_project_ids(user):
        raise HTTPException(status_code=403, detail="该项目未分配给你")

    data = db_project_summary(project_id)
    if data is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return data


@router.get("/projects/{project_id}/members")
def project_members(project_id: int, user=Depends(current_user)):
    """
    查看项目成员与分配的财务。
    - 管理员：全部项目
    - 老师：自己负责的项目
    - 财务：分配给自己的项目
    """
    if db_get_project(project_id) is None:
        raise HTTPException(status_code=404, detail="项目不存在")

    if user["role"] == "Admin":
        pass
    elif user["role"] == "Teacher" and project_id in owned_project_ids(user):
        pass
    elif user["role"] == "Finance" and project_id in finance_project_ids(user):
        pass
    else:
        raise HTTPException(status_code=403, detail="没有权限查看该项目成员")

    return {
        "members": [row["username"] for row in db_list_project_members(project_id)],
        "finances": [row["username"] for row in db_list_project_finances(project_id)]
    }
