"""意见办理板领域服务：涉事意见的领取、补件、发核实任务单与公开答复。

与通用模块的差异：
- 补件是主状态之外的并行子状态（补件状态），同一排口上“意见补件”和
  “专项检查签领”可以同时推进，互不覆盖。
- 核实材料只追加不改写：补件前已核实的材料保持原编号和证据日期，
  任务单签发时快照“第一次核实的范围”，之后追加附件不影响该范围。
- 发任务单在同一事务里写意见与任务单两个模块，同一受理号只要还有
  生效（待签领/已签领）任务单，就不允许再发出第二份。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.store import store

TASK_MODULE = "verify_task"
ACTIVE_TASK_STATUS = ("待签领", "已签领")


class FeedbackOpinionService(BaseModuleService):
    MODULE = "feedback_opinion"
    ENTITY = "涉事意见"
    OPERATION_TERM = "领取意见"
    ACTION_HOLD = None
    LIST_FIELDS = ["受理号", "涉事地点", "企业名称", "涉事排口", "监管地块", "反映问题", "反馈人联络", "备注说明"]
    REQUIRED_FIELDS = ["受理号", "涉事地点", "涉事排口", "反映问题"]
    STATUS_ORDER = ["待领取", "办理中", "核实中", "待答复", "已答复"]
    ACTION_RULES: dict[str, str] = {}
    NEGATIVE_ACTIONS: list[str] = []

    # ---------- 登记 ----------

    def create_opinion(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
        acceptance = str(values.get("受理号") or "").strip()
        if acceptance and any(
            str(row.get("受理号", "")).casefold() == acceptance.casefold()
            for row in store.rows(self.MODULE)
        ):
            return None, f"受理号 {acceptance} 已登记，涉事意见须一号一件"
        entry, missing = self.create_entry(values)
        if missing:
            return None, f"缺少必填字段：{'、'.join(missing)}"
        return entry, f"{self.ENTITY}已登记，受理号 {entry['受理号']}"

    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        entry, missing = super()._create_entry(values)
        if entry is not None:
            entry["核实材料"] = []
            entry["材料批次"] = 0
            entry["补件状态"] = "无"
            entry["补件要求"] = ""
            entry["核实任务单号"] = ""
            entry["办理归属"] = ""
            entry["接续方式"] = ""
            entry["领取人"] = ""
            entry["公开答复"] = ""
        return entry, missing

    # ---------- 领取与补件 ----------

    def claim(self, entry_id: int, handler: str) -> tuple[dict[str, Any] | None, str]:
        handler = handler.strip()
        if not handler:
            return None, "缺少办理人，无法领取"
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if entry.get("status") != "待领取":
                return None, f"仅待领取意见可领取，当前状态：{entry.get('status')}"
            entry["status"] = "办理中"
            entry["领取人"] = handler
            entry["pending"] = True
            return entry, f"{self.ENTITY}已领取，办理人：{handler}"

    def request_supplement(self, entry_id: int, requirement: str) -> tuple[dict[str, Any] | None, str]:
        requirement = requirement.strip()
        if not requirement:
            return None, "缺少补件要求，无法通知反馈人"
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if entry.get("status") not in ("办理中", "核实中"):
                return None, f"当前状态 {entry.get('status')} 不能请求补件"
            entry["补件状态"] = "待补件"
            entry["补件要求"] = requirement
            return entry, f"已向反馈人发出补件要求：{requirement}"

    def submit_supplement(
        self, entry_id: int, materials: list[dict[str, str]]
    ) -> tuple[dict[str, Any] | None, str]:
        materials = [
            {"证据日期": str(m.get("证据日期") or "").strip(), "内容": str(m.get("内容") or "").strip()}
            for m in materials
        ]
        materials = [m for m in materials if m["证据日期"] and m["内容"]]
        if not materials:
            return None, "补件材料为空，须至少一条含证据日期和内容"
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if entry.get("补件状态") != "待补件":
                return None, "该意见当前没有待补件要求，补件不予接收"
            entry["材料批次"] = int(entry.get("材料批次") or 0) + 1
            batch = entry["材料批次"]
            bucket = entry.setdefault("核实材料", [])
            for material in materials:
                seq = len(bucket) + 1
                bucket.append({
                    "编号": f"MAT-{entry['受理号']}-{seq:02d}",
                    "证据日期": material["证据日期"],
                    "内容": material["内容"],
                    "批次": batch,
                })
            entry["补件状态"] = "补件到达"
            return entry, (
                f"已追加 {len(materials)} 份补件材料（第 {batch} 批），"
                "已核实材料保持原编号和证据日期"
            )

    # ---------- 发核实任务单 ----------

    def issue_task(self, entry_id: int, requirement: str) -> tuple[dict[str, Any] | None, str]:
        requirement = requirement.strip()
        if not requirement:
            return None, "缺少核实要求，无法发出核实任务单"
        with store.edit_many([self.MODULE, TASK_MODULE]):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            active = [
                task for task in store.rows(TASK_MODULE)
                if task.get("来源受理号") == entry["受理号"]
                and task.get("status") in ACTIVE_TASK_STATUS
            ]
            if active:
                return None, (
                    f"同一排口的这条意见已生成生效检查任务 {active[0]['任务单号']}，"
                    "不能重复发出"
                )
            if entry.get("status") != "办理中":
                return None, f"当前状态 {entry.get('status')} 不能发出核实任务单"
            tasks = store.rows(TASK_MODULE)
            task_id = max((int(task.get("id", 0)) for task in tasks), default=0) + 1
            task_no = f"VER-2026-{task_id:04d}"
            materials = [dict(item) for item in entry.get("核实材料", [])]
            # 任务单只带该排口、监管地块和材料快照；
            # 反馈人联络信息与同名企业其他厂区不进入核实任务。
            tasks.append({
                "id": task_id,
                "status": "待签领",
                "pending": True,
                "abnormal": False,
                "任务单号": task_no,
                "来源受理号": entry["受理号"],
                "企业名称": entry.get("企业名称", ""),
                "涉事排口": entry.get("涉事排口", ""),
                "监管地块": entry.get("监管地块", ""),
                "核实要求": requirement,
                "承办人": "",
                "检查结论": "",
                "结论类别": "",
                "检查日期": "",
                "材料范围": [item["编号"] for item in materials],
                "材料明细": materials,
                "专项检查id": None,
            })
            entry["status"] = "核实中"
            entry["核实任务单号"] = task_no
            entry["办理归属"] = f"核实任务单 {task_no}（待签领）"
            entry["接续方式"] = "待专项检查签领"
            return entry, f"核实任务单 {task_no} 已发出，等待企业监管签领"

    # ---------- 公开答复 ----------

    def reply(self, entry_id: int, content: str) -> tuple[dict[str, Any] | None, str]:
        content = content.strip()
        if not content:
            return None, "缺少答复内容，无法公开答复"
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if entry.get("status") != "待答复":
                return None, (
                    f"当前状态 {entry.get('status')} 不能公开答复，"
                    "须等关联的现场检查结论到达"
                )
            entry["status"] = "已答复"
            entry["公开答复"] = content
            entry["pending"] = False
            return entry, f"{self.ENTITY}已公开答复"

    # ---------- 受理号追踪 ----------

    def trace(self, acceptance: str) -> dict[str, Any] | None:
        """沿受理号还原办理链：任务单、专项检查、采用的核实材料。

        结案到达前也能查到办理归属；反馈人联络信息不进入该视图。
        """
        opinion = next(
            (row for row in store.rows(self.MODULE)
             if str(row.get("受理号", "")).casefold() == acceptance.casefold()),
            None,
        )
        if opinion is None:
            return None
        tasks = [
            task for task in store.rows(TASK_MODULE)
            if task.get("来源受理号") == opinion["受理号"]
        ]
        super_ids = {task.get("专项检查id") for task in tasks if task.get("专项检查id")}
        inspections = [
            row for row in store.rows("enterprise_super") if row.get("id") in super_ids
        ]
        # 采用的核实材料＝意见全批次材料（原编号、原证据日期）；
        # 每张任务单的材料范围快照仍保留“第一次核实的范围”。
        adopted = [dict(item) for item in opinion.get("核实材料", [])]
        return {
            "受理号": opinion["受理号"],
            "涉事地点": opinion.get("涉事地点", ""),
            "企业名称": opinion.get("企业名称", ""),
            "涉事排口": opinion.get("涉事排口", ""),
            "监管地块": opinion.get("监管地块", ""),
            "反映问题": opinion.get("反映问题", ""),
            "status": opinion.get("status", ""),
            "补件状态": opinion.get("补件状态", ""),
            "补件要求": opinion.get("补件要求", ""),
            "接续方式": opinion.get("接续方式", ""),
            "办理归属": opinion.get("办理归属", ""),
            "领取人": opinion.get("领取人", ""),
            "公开答复": opinion.get("公开答复", ""),
            "核实材料": [dict(item) for item in opinion.get("核实材料", [])],
            "核实任务单": [
                {
                    "任务单号": task.get("任务单号", ""),
                    "status": task.get("status", ""),
                    "承办人": task.get("承办人", ""),
                    "核实要求": task.get("核实要求", ""),
                    "检查结论": task.get("检查结论", ""),
                    "结论类别": task.get("结论类别", ""),
                    "检查日期": task.get("检查日期", ""),
                    "材料范围": list(task.get("材料范围", [])),
                    "材料明细": [dict(item) for item in task.get("材料明细", [])],
                }
                for task in tasks
            ],
            "专项检查": inspections,
            "采用的核实材料": adopted,
        }
