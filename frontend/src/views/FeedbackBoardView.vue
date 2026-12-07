<template>
  <section class="page" data-module="feedback_opinion">
    <header class="page-head">
      <div>
        <h2>意见办理板</h2>
        <p class="page-desc">
          按涉事地点领取群众反映的夜间排放问题，补件核实后向企业监管发出核实任务单，检查结论到达后公开答复。
        </p>
      </div>
      <div class="page-actions">
        <button class="btn primary" data-testid="board-open-create" type="button" @click="openCreate">
          登记涉事意见
        </button>
      </div>
    </header>

    <div class="stat-row">
      <article class="stat-card">
        <span class="stat-label">意见总数</span>
        <strong class="stat-value">{{ rows.length }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">待领取</span>
        <strong class="stat-value">{{ countBy('待领取') }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">核实中</span>
        <strong class="stat-value">{{ countBy('核实中') }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">待答复</span>
        <strong class="stat-value">{{ countBy('待答复') }}</strong>
      </article>
    </div>

    <form class="filter-bar" @submit.prevent="reload">
      <label class="filter-item">
        <span>涉事地点</span>
        <input v-model="locationFilter" data-testid="board-filter-location" placeholder="按涉事地点检索并领取" />
      </label>
      <button class="btn" data-testid="board-query" type="submit">查询</button>
      <button class="btn ghost" data-testid="board-reset" type="button" @click="resetFilter">重置条件</button>
    </form>

    <div class="table-scroll"><table class="data-table">
      <thead>
        <tr>
          <th>受理号</th>
          <th>涉事地点</th>
          <th>企业名称</th>
          <th>涉事排口</th>
          <th>监管地块</th>
          <th>反映问题</th>
          <th>补件状态</th>
          <th>接续方式</th>
          <th>办理归属</th>
          <th>当前状态</th>
          <th>办理操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.id" :data-testid="`board-row-${row.id}`" :data-status="row.status">
          <td>{{ row.受理号 }}</td>
          <td>{{ row.涉事地点 }}</td>
          <td>{{ row.企业名称 }}</td>
          <td>{{ row.涉事排口 }}</td>
          <td>{{ row.监管地块 }}</td>
          <td>{{ row.反映问题 }}</td>
          <td>{{ row.补件状态 }}</td>
          <td>{{ row.接续方式 || '—' }}</td>
          <td>{{ row.办理归属 || '—' }}</td>
          <td>{{ row.status }}</td>
          <td class="row-actions">
            <button
              v-if="row.status === '待领取'"
              class="link" type="button"
              :data-testid="`board-claim-${row.id}`"
              @click="openModal('claim', row)"
            >领取意见</button>
            <button
              v-if="(row.status === '办理中' || row.status === '核实中') && row.补件状态 !== '待补件'"
              class="link" type="button"
              :data-testid="`board-request-supplement-${row.id}`"
              @click="openModal('requestSupplement', row)"
            >请求补件</button>
            <button
              v-if="row.补件状态 === '待补件'"
              class="link" type="button"
              :data-testid="`board-submit-supplement-${row.id}`"
              @click="openModal('submitSupplement', row)"
            >提交补件</button>
            <button
              v-if="row.status === '办理中'"
              class="link" type="button"
              :data-testid="`board-issue-task-${row.id}`"
              @click="openModal('issueTask', row)"
            >发出核实任务单</button>
            <button
              v-if="row.status === '待答复'"
              class="link" type="button"
              :data-testid="`board-reply-${row.id}`"
              @click="openModal('reply', row)"
            >公开答复</button>
            <button
              class="link" type="button"
              :data-testid="`board-trace-${row.id}`"
              @click="openTrace(row)"
            >追踪办理</button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td colspan="11" class="empty-state">暂无涉事意见，可先登记涉事意见</td>
        </tr>
      </tbody>
    </table></div>

    <!-- 登记涉事意见 -->
    <div v-if="modal === 'create'" class="modal-backdrop" data-testid="board-create-modal">
      <form class="modal" @submit.prevent="submitCreate">
        <h3>登记涉事意见</h3>
        <label v-for="field in createFields" :key="field" class="create-field">
          <span>{{ field }}</span>
          <input
            v-model="createValues[field]"
            :data-testid="`board-create-${field}`"
            :required="['受理号', '涉事地点', '涉事排口', '反映问题'].includes(field)"
          />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="closeModal">取消</button>
          <button class="btn primary" data-testid="board-submit-create" type="submit" :disabled="busy">
            {{ busy ? '提交中…' : '确认登记' }}
          </button>
        </div>
      </form>
    </div>

    <!-- 领取意见 -->
    <div v-if="modal === 'claim' && active" class="modal-backdrop" data-testid="board-claim-modal">
      <form class="modal" @submit.prevent="submitClaim">
        <h3>领取意见 {{ active.受理号 }}</h3>
        <p class="page-desc">{{ active.涉事地点 }} · {{ active.涉事排口 }}</p>
        <label class="create-field">
          <span>办理人</span>
          <input v-model="handler" data-testid="board-claim-handler" required placeholder="领取该意见的办理人" />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="closeModal">取消</button>
          <button class="btn primary" data-testid="board-claim-submit" type="submit" :disabled="busy">确认领取</button>
        </div>
      </form>
    </div>

    <!-- 请求补件 -->
    <div v-if="modal === 'requestSupplement' && active" class="modal-backdrop" data-testid="board-request-modal">
      <form class="modal" @submit.prevent="submitRequestSupplement">
        <h3>请求补件 {{ active.受理号 }}</h3>
        <p class="page-desc">向反馈人（{{ active.反馈人联络 }}）说明需要补充的材料。</p>
        <label class="create-field">
          <span>补件要求</span>
          <input v-model="supplementRequest" data-testid="board-request-text" required placeholder="如：请补充一段夜间排放视频" />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="closeModal">取消</button>
          <button class="btn primary" data-testid="board-request-submit" type="submit" :disabled="busy">发出补件要求</button>
        </div>
      </form>
    </div>

    <!-- 提交补件 -->
    <div v-if="modal === 'submitSupplement' && active" class="modal-backdrop" data-testid="board-supplement-modal">
      <form class="modal" @submit.prevent="submitSupplement">
        <h3>提交补件 {{ active.受理号 }}</h3>
        <p class="page-desc">补件要求：{{ active.补件要求 }}。已核实材料保持原编号和证据日期，新补件按批次追加。</p>
        <div v-if="active.核实材料.length" class="material-list" data-testid="board-existing-materials">
          <p class="material-title">已核实材料（{{ active.核实材料.length }} 份）</p>
          <p v-for="item in active.核实材料" :key="item.编号" class="material-line">
            {{ item.编号 }} · {{ item.证据日期 }} · {{ item.内容 }}（第 {{ item.批次 }} 批）
          </p>
        </div>
        <div v-for="(item, index) in supplementDrafts" :key="index" class="supplement-row">
          <label class="create-field">
            <span>证据日期</span>
            <input v-model="item.证据日期" type="date" :data-testid="`board-supplement-date-${index}`" required />
          </label>
          <label class="create-field">
            <span>材料内容</span>
            <input v-model="item.内容" :data-testid="`board-supplement-text-${index}`" required placeholder="如：夜间排放视频一段" />
          </label>
        </div>
        <div class="page-actions">
          <button class="btn ghost" type="button" data-testid="board-supplement-add" @click="addSupplementDraft">
            再加一条
          </button>
        </div>
        <div class="page-actions">
          <button class="btn" type="button" @click="closeModal">取消</button>
          <button class="btn primary" data-testid="board-supplement-submit" type="submit" :disabled="busy">提交补件</button>
        </div>
      </form>
    </div>

    <!-- 发出核实任务单 -->
    <div v-if="modal === 'issueTask' && active" class="modal-backdrop" data-testid="board-issue-modal">
      <form class="modal" @submit.prevent="submitIssueTask">
        <h3>发出核实任务单 {{ active.受理号 }}</h3>
        <p class="page-desc">
          任务单只随 {{ active.涉事排口 }} 与 {{ active.监管地块 }} 交给核实人员；
          反馈人联络信息与同名企业其他厂区不进入该核实任务。
        </p>
        <p class="material-title" data-testid="board-issue-scope">
          随单材料：{{ active.核实材料.length ? active.核实材料.map((m) => m.编号).join('、') : '（暂无核实材料）' }}
        </p>
        <label class="create-field">
          <span>核实要求</span>
          <input v-model="issueRequirement" data-testid="board-issue-requirement" required placeholder="如：夜间排放现场核实" />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="closeModal">取消</button>
          <button class="btn primary" data-testid="board-issue-submit" type="submit" :disabled="busy">发出任务单</button>
        </div>
      </form>
    </div>

    <!-- 公开答复 -->
    <div v-if="modal === 'reply' && active" class="modal-backdrop" data-testid="board-reply-modal">
      <form class="modal" @submit.prevent="submitReply">
        <h3>公开答复 {{ active.受理号 }}</h3>
        <p class="page-desc" data-testid="board-reply-mode">
          该意见{{ active.接续方式 || '仍在办理' }}，现场检查结论已到达，可以公开答复。
        </p>
        <label class="create-field">
          <span>答复内容</span>
          <input v-model="replyContent" data-testid="board-reply-content" required placeholder="向社会公开的办理结果" />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="closeModal">取消</button>
          <button class="btn primary" data-testid="board-reply-submit" type="submit" :disabled="busy">确认答复</button>
        </div>
      </form>
    </div>

    <!-- 受理号追踪 -->
    <div v-if="modal === 'trace' && trace" class="modal-backdrop" data-testid="board-trace-modal">
      <div class="modal">
        <h3>受理号 {{ trace.受理号 }} 办理追踪</h3>
        <p class="page-desc">
          {{ trace.涉事地点 }} · {{ trace.企业名称 }} · {{ trace.涉事排口 }} · {{ trace.监管地块 }}
        </p>
        <p class="material-line" data-testid="board-trace-attribution">
          状态：{{ trace.status }} ｜ 接续方式：{{ trace.接续方式 || '—' }} ｜ 办理归属：{{ trace.办理归属 || '—' }}
        </p>
        <div class="material-list">
          <p class="material-title">核实材料（全批次，共 {{ trace.核实材料.length }} 份）</p>
          <p v-for="item in trace.核实材料" :key="item.编号" class="material-line">
            {{ item.编号 }} · {{ item.证据日期 }} · {{ item.内容 }}（第 {{ item.批次 }} 批）
          </p>
          <p v-if="!trace.核实材料.length" class="material-line">暂无核实材料</p>
        </div>
        <div v-for="task in trace.核实任务单" :key="task.任务单号" class="material-list" :data-testid="`board-trace-task-${task.任务单号}`">
          <p class="material-title">
            核实任务单 {{ task.任务单号 }} · {{ task.status }}
            <template v-if="task.承办人"> · 承办人 {{ task.承办人 }}</template>
          </p>
          <p class="material-line">核实要求：{{ task.核实要求 }}</p>
          <p class="material-line" data-testid="board-trace-first-scope">
            第一次核实的范围：{{ task.材料范围.length ? task.材料范围.join('、') : '（无）' }}
          </p>
          <p v-if="task.检查结论" class="material-line" data-testid="board-trace-conclusion">
            检查结论（{{ task.结论类别 }} · {{ task.检查日期 }}）：{{ task.检查结论 }}
          </p>
        </div>
        <div class="material-list">
          <p class="material-title">采用的核实材料</p>
          <p v-for="item in trace.采用的核实材料" :key="item.编号" class="material-line" data-testid="board-trace-adopted">
            {{ item.编号 }} · {{ item.证据日期 }} · {{ item.内容 }}
          </p>
          <p v-if="!trace.采用的核实材料.length" class="material-line">尚未采用核实材料</p>
        </div>
        <div v-if="trace.专项检查.length" class="material-list">
          <p class="material-title">专项检查档案</p>
          <p v-for="sup in trace.专项检查" :key="sup.id" class="material-line">
            监管档案#{{ sup.id }} · {{ sup['企业名称'] }} · {{ sup['监管地块'] }} · {{ sup.status }} · 检查日期 {{ sup['检查日期'] || '—' }}
          </p>
        </div>
        <p v-if="trace.公开答复" class="material-line" data-testid="board-trace-reply">公开答复：{{ trace.公开答复 }}</p>
        <div class="page-actions">
          <button class="btn" type="button" data-testid="board-trace-close" @click="closeModal">关闭</button>
        </div>
      </div>
    </div>

    <footer class="page-foot">
      <span>共 {{ rows.length }} 条涉事意见</span>
      <span v-if="notice" class="notice-text" data-testid="board-notice">{{ notice }}</span>
      <span v-if="errorMessage" class="error-text" data-testid="board-error">{{ errorMessage }}</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { boardAction, fetchOpinionTrace, listOpinions } from '@/api/backend-service'
import type { FeedbackOpinion, OpinionTrace } from '@/data/types'

type ModalKind =
  | ''
  | 'create'
  | 'claim'
  | 'requestSupplement'
  | 'submitSupplement'
  | 'issueTask'
  | 'reply'
  | 'trace'

const createFields = ['受理号', '涉事地点', '企业名称', '涉事排口', '监管地块', '反映问题', '反馈人联络', '备注说明']

const rows = ref<FeedbackOpinion[]>([])
const locationFilter = ref('')
const errorMessage = ref('')
const notice = ref('')
const busy = ref(false)
const modal = ref<ModalKind>('')
const active = ref<FeedbackOpinion | null>(null)
const trace = ref<OpinionTrace | null>(null)

const createValues = ref<Record<string, string>>({})
const handler = ref('')
const supplementRequest = ref('')
const supplementDrafts = ref<{ 证据日期: string; 内容: string }[]>([])
const issueRequirement = ref('')
const replyContent = ref('')

function countBy(status: string) {
  return rows.value.filter((row) => row.status === status).length
}

function resetFilter() {
  locationFilter.value = ''
  void reload()
}

function openModal(kind: ModalKind, row: FeedbackOpinion) {
  active.value = row
  errorMessage.value = ''
  notice.value = ''
  if (kind === 'claim') handler.value = row.领取人 || ''
  if (kind === 'requestSupplement') supplementRequest.value = ''
  if (kind === 'submitSupplement') supplementDrafts.value = [{ 证据日期: '', 内容: '' }]
  if (kind === 'issueTask') issueRequirement.value = ''
  if (kind === 'reply') replyContent.value = ''
  modal.value = kind
}

function openCreate() {
  createValues.value = Object.fromEntries(createFields.map((field) => [field, '']))
  errorMessage.value = ''
  notice.value = ''
  modal.value = 'create'
}

function closeModal() {
  modal.value = ''
  active.value = null
  trace.value = null
}

function addSupplementDraft() {
  supplementDrafts.value.push({ 证据日期: '', 内容: '' })
}

async function run(path: string, body: unknown) {
  busy.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    const result = await boardAction(path, body)
    if (!result.ok) throw new Error(result.message)
    notice.value = result.message
    closeModal()
    await reload()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '操作失败'
  } finally {
    busy.value = false
  }
}

async function submitCreate() {
  await run('/opinions', { values: createValues.value })
}

async function submitClaim() {
  if (!active.value) return
  await run(`/opinions/${active.value.id}/claim`, { 办理人: handler.value })
}

async function submitRequestSupplement() {
  if (!active.value) return
  await run(`/opinions/${active.value.id}/request-supplement`, { 补件要求: supplementRequest.value })
}

async function submitSupplement() {
  if (!active.value) return
  await run(`/opinions/${active.value.id}/supplement`, { 材料: supplementDrafts.value })
}

async function submitIssueTask() {
  if (!active.value) return
  await run(`/opinions/${active.value.id}/issue-task`, { 核实要求: issueRequirement.value })
}

async function submitReply() {
  if (!active.value) return
  await run(`/opinions/${active.value.id}/reply`, { 答复内容: replyContent.value })
}

async function openTrace(row: FeedbackOpinion) {
  errorMessage.value = ''
  notice.value = ''
  try {
    trace.value = await fetchOpinionTrace(row.受理号)
    active.value = row
    modal.value = 'trace'
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '追踪查询失败'
  }
}

async function reload() {
  errorMessage.value = ''
  try {
    rows.value = await listOpinions(locationFilter.value)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '意见列表读取失败'
  }
}

onMounted(reload)
</script>

<style scoped>
.material-list {
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 10px;
  background: #fafbfc;
}
.material-title {
  font-size: 13px;
  font-weight: 600;
  margin: 0 0 6px;
}
.material-line {
  font-size: 13px;
  margin: 2px 0;
}
.supplement-row {
  display: grid;
  grid-template-columns: 1fr 2fr;
  gap: 10px;
}
.notice-text {
  color: #175849;
}
</style>
