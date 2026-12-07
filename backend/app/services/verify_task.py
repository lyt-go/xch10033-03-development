"""核实任务单领域服务：企业监管侧签领专项检查、提交现场检查结论。

任务单由意见办理板发出，只携带涉事排口、监管地块和签发时的材料快照；
反馈人联络信息与同名企业其他厂区不出现在任务单中。
签领和结案都在同一事务里联动企业监管档案与意见办理板，
同一排口的同一条意见不会同时存在两份生效检查任务。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.store import store

OPINION_MODULE = "feedback_opinion"
SUPER_MODULE = "enterprise_super"
CONCLUSION_CATEGORIES = ("属实", "不属实", "需补查")
CATEGORY_TO_DISCHARGE = {"属实": "不达标", "不属实": "达标", "需补查": "待补查"}


class VerifyTaskService(BaseModuleService):
    MODULE = "verify_task"
    ENTITY = "核实任务单"
    OPERATION_TERM = "签领专项检查"
    ACTION_HOLD = None
    LIST_FIELDS = ["任务单号", "来源受理号", "企业名称", "涉事排口", "监管地块", "核实要求", "承办人", "检查结论"]
    REQUIRED_FIELDS = ["任务单号", "来源受理号", "涉事排口", "监管地块"]
    STATUS_ORDER = ["待签领", "已签领", "已结案"]
    ACTION_RULES: dict[str, str] = {}
    NEGATIVE_ACTIONS: list[str] = []

    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        return None, ["核实任务单只能由意见办理板发出，不能直接登记"]

    # ---------- 签领专项检查 ----------

    def claim(self, task_id: int, inspector: str) -> tuple[dict[str, Any] | None, str]:
        inspector = inspector.strip()
        if not inspector:
            return None, "缺少承办人，无法签领"
        with store.edit_many([self.MODULE, SUPER_MODULE, OPINION_MODULE]):
            task = store.find(self.MODULE, task_id)
            if task is None:
                return None, f"{self.ENTITY} {task_id} 不存在或已归档"
            if task.get("status") != "待签领":
                return None, f"任务单当前状态 {task.get('status')}，不能重复签领"
            supers = store.rows(SUPER_MODULE)
            sup_id = max((int(row.get("id", 0)) for row in supers), default=0) + 1
            industry = next(
                (str(row.get("所属行业")) for row in supers
                 if row.get("企业名称") == task.get("企业名称") and row.get("所属行业")),
                "未登记行业",
            )
            supers.append({
                "id": sup_id,
                "status": "待检查",
                "pending": True,
                "abnormal": False,
                "企业名称": task.get("企业名称", ""),
                "所属行业": industry,
                "监管地块": task.get("监管地块", ""),
                "排污类型": "夜间排放（群众举报）",
                "排放达标": "待检查",
                "监管人": inspector,
                "检查日期": "",
                "备注说明": f"专项检查·核实任务单{task['任务单号']}·受理号{task['来源受理号']}",
            })
            task["status"] = "已签领"
            task["承办人"] = inspector
            task["专项检查id"] = sup_id
            opinion = self._find_opinion(task.get("来源受理号", ""))
            if opinion is not None:
                opinion["办理归属"] = f"专项检查（监管档案#{sup_id}）·承办人 {inspector}"
                opinion["接续方式"] = "由专项检查接续"
            return task, f"核实任务单已签领，专项检查已建档（监管档案#{sup_id}）"

    # ---------- 提交现场检查结论 ----------

    def conclude(
        self, task_id: int, conclusion: str, category: str, check_date: str
    ) -> tuple[dict[str, Any] | None, str]:
        conclusion = conclusion.strip()
        category = category.strip()
        check_date = check_date.strip()
        if not conclusion:
            return None, "缺少现场检查结论，无法结案"
        if category not in CONCLUSION_CATEGORIES:
            return None, f"结论类别须为：{'、'.join(CONCLUSION_CATEGORIES)}"
        if not check_date:
            return None, "缺少检查日期，无法结案"
        with store.edit_many([self.MODULE, SUPER_MODULE, OPINION_MODULE]):
            task = store.find(self.MODULE, task_id)
            if task is None:
                return None, f"{self.ENTITY} {task_id} 不存在或已归档"
            if task.get("status") != "已签领":
                return None, f"任务单当前状态 {task.get('status')}，须先签领再提交结论"
            task["status"] = "已结案"
            task["pending"] = False
            task["检查结论"] = conclusion
            task["结论类别"] = category
            task["检查日期"] = check_date
            inspection = store.find(SUPER_MODULE, int(task.get("专项检查id") or 0))
            if inspection is not None:
                inspection["status"] = "已检查"
                inspection["检查日期"] = check_date
                inspection["排放达标"] = CATEGORY_TO_DISCHARGE[category]
                inspection["备注说明"] = (
                    f"{inspection.get('备注说明', '')}·结论：{conclusion}"
                ).strip("·")
            opinion = self._find_opinion(task.get("来源受理号", ""))
            if opinion is not None:
                if category == "需补查":
                    opinion["status"] = "办理中"
                    opinion["接续方式"] = "仍需补查"
                    opinion["办理归属"] = f"核实任务单 {task['任务单号']} 已结案（需补查）"
                else:
                    opinion["status"] = "待答复"
                    opinion["接续方式"] = "由专项检查接续"
                    opinion["办理归属"] = f"核实任务单 {task['任务单号']} 已结案"
            return task, "现场检查结论已提交，意见办理板已同步更新"

    @staticmethod
    def _find_opinion(acceptance: str) -> dict[str, Any] | None:
        return next(
            (row for row in store.rows(OPINION_MODULE)
             if str(row.get("受理号", "")).casefold() == acceptance.casefold()),
            None,
        )
