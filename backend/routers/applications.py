"""申请：成员提交/取消/删除，老师审批，财务结算"""
from fastapi import APIRouter, Depends, HTTPException

from deps import current_user, require_role, owned_project_ids, finance_project_ids
from schemas import (
    ApplicationBody, UpdateApplicationBody, ApproveBody, ReasonBody, SettleBody
)
from services import yuan_to_cents, ensure_budget
from myDb import (
    db_list_applications, db_add_application, db_get_application,
    db_update_application, db_delete_application, db_get_project,
    db_is_project_member
)

router = APIRouter()


# ---------- 查询 ----------

@router.get("/applications")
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
        rows = db_list_applications(status=status, project_ids=finance_project_ids(user))

    return [dict(row) for row in rows]


# ---------- 成员侧 ----------

@router.post("/applications")
def create_application(body: ApplicationBody, user=Depends(current_user)):
    require_role(user, "Member")

    amount_cents = yuan_to_cents(body.amount)
    if amount_cents <= 0:
        raise HTTPException(status_code=400, detail="金额必须大于 0")
    if not body.title.strip():
        raise HTTPException(status_code=400, detail="申请内容不能为空")
    if db_get_project(body.project_id) is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    if not db_is_project_member(body.project_id, user["username"]):
        raise HTTPException(status_code=403, detail="你不在该项目中，不能申请")

    app_id = db_add_application(
        project_id=body.project_id,
        applicant=user["username"],
        title=body.title.strip(),
        amount_cents=amount_cents,
        status="DRAFT"
    )
    return {"code": 200, "id": app_id}


@router.put("/applications/{app_id}")
def update_application(app_id: int, body: UpdateApplicationBody, user=Depends(current_user)):
    """修改草稿的用途和金额；项目不可改，提交后也不能改。"""
    require_role(user, "Member")

    app_row = db_get_application(app_id)
    if app_row is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app_row["applicant"] != user["username"]:
        raise HTTPException(status_code=403, detail="只能修改自己的申请")
    if app_row["status"] != "DRAFT":
        raise HTTPException(status_code=400, detail="只有草稿可以修改")

    amount_cents = yuan_to_cents(body.amount)
    if amount_cents <= 0:
        raise HTTPException(status_code=400, detail="金额必须大于 0")
    if not body.title.strip():
        raise HTTPException(status_code=400, detail="申请内容不能为空")

    db_update_application(app_id, title=body.title.strip(), amount_cents=amount_cents)
    return {"code": 200, "msg": "已保存"}


@router.post("/applications/{app_id}/submit")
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


@router.post("/applications/{app_id}/cancel")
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


@router.delete("/applications/{app_id}")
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

@router.post("/applications/{app_id}/approve")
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


@router.post("/applications/{app_id}/reject")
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

@router.post("/applications/{app_id}/settle")
def settle_application(app_id: int, body: SettleBody, user=Depends(current_user)):
    require_role(user, "Finance")

    app_row = db_get_application(app_id)
    if app_row is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app_row["project_id"] not in finance_project_ids(user):
        raise HTTPException(status_code=403, detail="该项目未分配给你")
    if app_row["status"] != "APPROVED":
        raise HTTPException(status_code=400, detail="只有已批准的申请可以结算")

    actual_cents = yuan_to_cents(body.actual_amount)
    if actual_cents < 0:
        raise HTTPException(status_code=400, detail="实际花费不能为负数")
    if actual_cents > app_row["approved_cents"]:
        raise HTTPException(status_code=400, detail="实际花费不能超过批准金额")

    db_update_application(app_id, status="SETTLED", actual_cents=actual_cents)
    return {"code": 200, "msg": "已结算"}
