"""
请求体模型（Pydantic）
定义"前端必须传什么"，FastAPI 据此做类型校验
"""
from pydantic import BaseModel


class LoginBody(BaseModel):
    username: str
    password: str


class ApplicationBody(BaseModel):
    project_id: int
    title: str
    amount: float


class UpdateApplicationBody(BaseModel):
    title: str
    amount: float


class ApproveBody(BaseModel):
    approved_amount: float


class ReasonBody(BaseModel):
    reason: str


class SettleBody(BaseModel):
    actual_amount: float


class CreateProjectBody(BaseModel):
    name: str
    budget: float
    owner: str


class CreateUserBody(BaseModel):
    username: str
    password: str
    role: str


class AddMemberBody(BaseModel):
    username: str
