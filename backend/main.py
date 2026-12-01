"""
后端入口：只负责装配

- 创建 app、配置 CORS
- 启动时建表
- 挂载各资源路由

具体接口见 routers/，鉴权见 deps.py，请求模型见 schemas.py，通用校验见 services.py。
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from myDb import init_db
from routers import auth, projects, applications, admin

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

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(applications.router)
app.include_router(admin.router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
