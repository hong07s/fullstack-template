"""管理员：基础配置"""
from fastapi import APIRouter, Depends

from deps import current_user, require_role
from myDb import db_list_users

router = APIRouter()


@router.get("/users")
def list_users(user=Depends(current_user)):
    require_role(user, "Admin")
    rows = db_list_users()
    return [dict(row) for row in rows]
