"""
通用业务校验
与具体路由无关，供多个 router 复用
"""
from fastapi import HTTPException

from myDb import db_project_summary


def yuan_to_cents(amount: float) -> int:
    """元转分；超过两位小数直接报错，不做静默舍入。"""
    raw = amount * 100
    cents = round(raw)
    if abs(raw - cents) > 1e-6:
        raise HTTPException(status_code=400, detail="金额最多保留两位小数")
    return int(cents)


def ensure_budget(project_id, amount_cents):
    """提交前检查项目可用金额是否足够。"""
    summary = db_project_summary(project_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    if amount_cents > summary["available"]:
        raise HTTPException(status_code=400, detail="项目可用金额不足")
