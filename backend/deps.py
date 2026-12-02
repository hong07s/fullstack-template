"""
鉴权与权限依赖
被各路由通过 Depends 使用
"""
from fastapi import Header, HTTPException

from myDb import db_find_by_token, db_list_projects_by_owner, db_list_finance_projects


def current_user(authorization: str = Header(default="")):
    """从 Authorization: Bearer <token> 解析当前用户；失败返回 401。"""
    token = authorization.replace("Bearer ", "").strip()
    user = db_find_by_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="未登录或登录已过期")
    return user


def require_role(user, *roles):
    """限制接口只允许特定角色调用；不匹配返回 403。"""
    if user["role"] not in roles:
        raise HTTPException(status_code=403, detail="没有权限执行该操作")


def owned_project_ids(user):
    """老师负责的项目 id 列表。"""
    return [p["id"] for p in db_list_projects_by_owner(user["username"])]


def finance_project_ids(user):
    """财务被分配的项目 id 列表。"""
    return [p["id"] for p in db_list_finance_projects(user["username"])]
