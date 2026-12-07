/** 工作台的记录、分页结果与操作回执。 */

export type EntryRow = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  [field: string]: string | number | boolean
}

export type ModuleMeta = {
  key: string
  name: string
  entity: string
  desc: string
  fields: string[]
  statuses: string[]
  actions: string[]
  actionTargets: Record<string, string>
  hold?: { action: string; source: string; match_field: string; source_status: string; message: string } | null
  metrics: string[]
}

export type PageResult = {
  items: EntryRow[]
  total: number
  page: number
  size: number
}

export type ActionResult = {
  ok: boolean
  message: string
}

export type OverviewResult = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}

/** 意见办理板：核实材料只追加不改写，编号与证据日期保持首次核实时原样。 */
export type MaterialItem = {
  编号: string
  证据日期: string
  内容: string
  批次: number
}

export type FeedbackOpinion = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  受理号: string
  涉事地点: string
  企业名称: string
  涉事排口: string
  监管地块: string
  反映问题: string
  反馈人联络: string
  备注说明: string
  核实材料: MaterialItem[]
  材料批次: number
  补件状态: string
  补件要求: string
  核实任务单号: string
  办理归属: string
  接续方式: string
  领取人: string
  公开答复: string
}

export type VerifyTask = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  任务单号: string
  来源受理号: string
  企业名称: string
  涉事排口: string
  监管地块: string
  核实要求: string
  承办人: string
  检查结论: string
  结论类别: string
  检查日期: string
  材料范围: string[]
  材料明细: MaterialItem[]
  专项检查id: number | null
}

export type OpinionTrace = {
  受理号: string
  涉事地点: string
  企业名称: string
  涉事排口: string
  监管地块: string
  反映问题: string
  status: string
  补件状态: string
  补件要求: string
  接续方式: string
  办理归属: string
  领取人: string
  公开答复: string
  核实材料: MaterialItem[]
  核实任务单: {
    任务单号: string
    status: string
    承办人: string
    核实要求: string
    检查结论: string
    结论类别: string
    检查日期: string
    材料范围: string[]
    材料明细: MaterialItem[]
  }[]
  专项检查: EntryRow[]
  采用的核实材料: MaterialItem[]
}
