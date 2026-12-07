"""意见办理板接口：涉事意见的领取、补件、发核实任务单、签领、结案与受理号追踪。

挂在 /api/feedback-board 下，必须在 resource 通配路由之前注册，
否则 /api/{module} 会抢先匹配。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.schemas import ActionResult
from app.services import service_for
from app.services.feedback_opinion import FeedbackOpinionService
from app.services.verify_task import VerifyTaskService

router = APIRouter(prefix="/api/feedback-board", tags=["意见办理板"])


class OpinionPayload(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)


class ClaimOpinionPayload(BaseModel):
    办理人: str = ""


class SupplementRequestPayload(BaseModel):
    补件要求: str = ""


class SupplementMaterial(BaseModel):
    证据日期: str = ""
    内容: str = ""


class SupplementPayload(BaseModel):
    材料: list[SupplementMaterial] = Field(default_factory=list)


class IssueTaskPayload(BaseModel):
    核实要求: str = ""


class ReplyPayload(BaseModel):
    答复内容: str = ""


class ClaimTaskPayload(BaseModel):
    承办人: str = ""


class ConcludePayload(BaseModel):
    检查结论: str = ""
    结论类别: str = ""
    检查日期: str = ""


def _opinion_service() -> FeedbackOpinionService:
    service = service_for("feedback_opinion")
    assert isinstance(service, FeedbackOpinionService)
    return service


def _task_service() -> VerifyTaskService:
    service = service_for("verify_task")
    assert isinstance(service, VerifyTaskService)
    return service


@router.post("/opinions", response_model=ActionResult)
def create_opinion(payload: OpinionPayload) -> ActionResult:
    entry, message = _opinion_service().create_opinion(payload.values)
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/opinions/{opinion_id}/claim", response_model=ActionResult)
def claim_opinion(opinion_id: int, payload: ClaimOpinionPayload) -> ActionResult:
    entry, message = _opinion_service().claim(opinion_id, payload.办理人)
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/opinions/{opinion_id}/request-supplement", response_model=ActionResult)
def request_supplement(opinion_id: int, payload: SupplementRequestPayload) -> ActionResult:
    entry, message = _opinion_service().request_supplement(opinion_id, payload.补件要求)
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/opinions/{opinion_id}/supplement", response_model=ActionResult)
def submit_supplement(opinion_id: int, payload: SupplementPayload) -> ActionResult:
    entry, message = _opinion_service().submit_supplement(
        opinion_id, [item.model_dump() for item in payload.材料]
    )
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/opinions/{opinion_id}/issue-task", response_model=ActionResult)
def issue_task(opinion_id: int, payload: IssueTaskPayload) -> ActionResult:
    entry, message = _opinion_service().issue_task(opinion_id, payload.核实要求)
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/opinions/{opinion_id}/reply", response_model=ActionResult)
def reply_opinion(opinion_id: int, payload: ReplyPayload) -> ActionResult:
    entry, message = _opinion_service().reply(opinion_id, payload.答复内容)
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.get("/trace/{acceptance}", response_model=dict)
def trace_opinion(acceptance: str) -> dict[str, Any]:
    result = _opinion_service().trace(acceptance)
    if result is None:
        return {"ok": False, "message": f"受理号 {acceptance} 无对应涉事意见"}
    return {"ok": True, "trace": result}


@router.post("/tasks/{task_id}/claim", response_model=ActionResult)
def claim_task(task_id: int, payload: ClaimTaskPayload) -> ActionResult:
    entry, message = _task_service().claim(task_id, payload.承办人)
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/tasks/{task_id}/conclude", response_model=ActionResult)
def conclude_task(task_id: int, payload: ConcludePayload) -> ActionResult:
    entry, message = _task_service().conclude(
        task_id, payload.检查结论, payload.结论类别, payload.检查日期
    )
    return ActionResult(ok=entry is not None, message=message, entry=entry)
