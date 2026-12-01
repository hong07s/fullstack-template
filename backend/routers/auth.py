"""登录与退出"""
import secrets

from fastapi import APIRouter, Depends

from deps import current_user
from schemas import LoginBody
from myDb import dbfind, db_set_token, db_clear_token

router = APIRouter()


@router.post("/login")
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


@router.post("/logout")
def logout(user=Depends(current_user)):
    db_clear_token(user["username"])
    return {"code": 200, "msg": "已退出"}
