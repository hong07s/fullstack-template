"""项目查询与经费概况"""
from fastapi import APIRouter, Depends, HTTPException

from deps import current_user
from myDb import (
    db_list_projects,
    db_list_projects_by_owner,
    db_list_member_projects,
    db_project_summary,
)

router = APIRouter()


@router.get("/projects")
def list_projects(user=Depends(current_user)):
    """
    按角色返回可见项目：
    - 成员：只返回自己参加的项目
    - 老师：只返回自己负责的项目
    - 财务 / 管理员：全部
    """
    if user["role"] == "Member":
        rows = db_list_member_projects(user["username"])
    elif user["role"] == "Teacher":
        rows = db_list_projects_by_owner(user["username"])
    else:
        rows = db_list_projects()

    return [dict(row) for row in rows]


@router.get("/projects/{project_id}/summary")
def project_summary(project_id: int, user=Depends(current_user)):
    data = db_project_summary(project_id)
    if data is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return data
