from fastapi import FastAPI, Header, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from myDb import *

init_db()

app = FastAPI()

# 允许跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginBody(BaseModel):
    username: str
    password: str

class ApplicationBody(BaseModel):
    project_id: int
    title: str
    amount: float


@app.post("/login")
def login(body: LoginBody):

    user = dbfind(body.username)

    if user is None or body.password != user["password"]:
        return {
            "code": 400,
            "msg": "账号或密码错误"
        }

    return {
        "code": 200,
        "msg": "登录成功",
        "role": user["role"]
    }

@app.get("/projects")
def list_projects():
    rows = db_list_projects()
    return [dict(row) for row in rows]

@app.get("/applications")
def list_my_applications(applicant: str = "member", status: str = None):
    rows = db_list_applications(applicant=applicant, status=status)
    return [dict(row) for row in rows]

@app.post("/applications")
def create_application(body: ApplicationBody):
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
    app = db_get_application(app_id)
    if app is None: raise HTTPException(404)
    if app["status"] != "DRAFT": raise HTTPException(400, "只有草稿可以提交")
    db_update_application(app_id, status="PENDING_L1")

@app.get("/projects/{project_id}/summary")
def project_summary(project_id: int):
    data = db_project_summary(project_id)
    if data is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return data

@app.delete("/applications/{app_id}")
def delete_application(app_id):
    if not db_delete_application(app_id): 
        raise HTTPException(status_code=404, detail="申请不存在")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

