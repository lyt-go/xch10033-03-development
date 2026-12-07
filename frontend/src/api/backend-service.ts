import { request } from './client'
import { moduleMeta } from '@/data/modules'
import type {
  ActionResult,
  EntryRow,
  FeedbackOpinion,
  OpinionTrace,
  OverviewResult,
  PageResult,
  VerifyTask,
} from '@/data/types'

export { moduleMeta }

export async function listEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<PageResult> {
  const query = new URLSearchParams(filters)
  query.set('size', '200')
  const items: EntryRow[] = []
  for (let page = 1; ; page++) {
    query.set('page', String(page))
    const response = await request(`/api/${key}?${query}`)
    if (!response.ok) throw new Error('业务数据读取失败')
    const result: PageResult = await response.json()
    items.push(...result.items)
    if (!result.items.length || items.length >= result.total) {
      return { ...result, items, total: items.length }
    }
  }
}

export async function createEntry(
  key: string,
  values: Record<string, string>,
): Promise<ActionResult> {
  const response = await request(`/api/${key}`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return await response.json()
}

export async function runAction(
  key: string,
  id: number,
  action: string,
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action }),
  })
  return await response.json()
}

export async function downloadEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<void> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}/export?${query}`)
  if (!response.ok) throw new Error('业务数据导出失败')
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${key}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export async function loadOverview(): Promise<OverviewResult> {
  const response = await request('/api/overview')
  if (!response.ok) throw new Error('运营概览读取失败')
  return await response.json()
}

// ---------- 意见办理板 ----------

export async function listOpinions(location = ''): Promise<FeedbackOpinion[]> {
  const query = new URLSearchParams()
  if (location.trim()) query.set('涉事地点', location.trim())
  query.set('size', '200')
  const response = await request(`/api/feedback_opinion?${query}`)
  if (!response.ok) throw new Error('涉事意见列表读取失败')
  const result: PageResult = await response.json()
  return result.items as unknown as FeedbackOpinion[]
}

export async function listVerifyTasks(): Promise<VerifyTask[]> {
  const query = new URLSearchParams({ size: '200' })
  const response = await request(`/api/verify_task?${query}`)
  if (!response.ok) throw new Error('核实任务单列表读取失败')
  const result: PageResult = await response.json()
  return result.items as unknown as VerifyTask[]
}

export async function boardAction(path: string, body: unknown): Promise<ActionResult> {
  const response = await request(`/api/feedback-board${path}`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
  return await response.json()
}

export async function fetchOpinionTrace(acceptance: string): Promise<OpinionTrace> {
  const response = await request(
    `/api/feedback-board/trace/${encodeURIComponent(acceptance)}`,
  )
  const result = await response.json()
  if (!result.ok) throw new Error(result.message || '受理号追踪查询失败')
  return result.trace as OpinionTrace
}
