<template>
  <section class="page" data-module="verify_task">
    <header class="page-head">
      <div>
        <h2>核实任务单</h2>
        <p class="page-desc">
          来自意见办理板的核实任务只含涉事排口与监管地块，反馈人联络信息与同名企业其他厂区不在任务范围内。
        </p>
      </div>
    </header>

    <div class="table-scroll"><table class="data-table">
      <thead>
        <tr>
          <th>任务单号</th>
          <th>来源受理号</th>
          <th>企业名称</th>
          <th>涉事排口</th>
          <th>监管地块</th>
          <th>核实要求</th>
          <th>随单材料</th>
          <th>承办人</th>
          <th>检查结论</th>
          <th>当前状态</th>
          <th>办理操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="task in tasks" :key="task.id" :data-testid="`task-row-${task.id}`" :data-status="task.status">
          <td>{{ task.任务单号 }}</td>
          <td>{{ task.来源受理号 }}</td>
          <td>{{ task.企业名称 }}</td>
          <td>{{ task.涉事排口 }}</td>
          <td>{{ task.监管地块 }}</td>
          <td>{{ task.核实要求 }}</td>
          <td>
            <span v-for="item in task.材料明细" :key="item.编号" class="material-chip">
              {{ item.编号 }} · {{ item.证据日期 }}
            </span>
            <span v-if="!task.材料明细.length">—</span>
          </td>
          <td>{{ task.承办人 || '—' }}</td>
          <td>{{ task.检查结论 || '—' }}</td>
          <td>{{ task.status }}</td>
          <td class="row-actions">
            <button
              v-if="task.status === '待签领'"
              class="link" type="button"
              :data-testid="`task-claim-${task.id}`"
              @click="openClaim(task)"
            >签领专项检查</button>
            <button
              v-if="task.status === '已签领'"
              class="link" type="button"
              :data-testid="`task-conclude-${task.id}`"
              @click="openConclude(task)"
            >提交检查结论</button>
          </td>
        </tr>
        <tr v-if="!tasks.length">
          <td colspan="11" class="empty-state">暂无核实任务单，等待意见办理板发出</td>
        </tr>
      </tbody>
    </table></div>

    <!-- 签领专项检查 -->
    <div v-if="modal === 'claim' && active" class="modal-backdrop" data-testid="task-claim-modal">
      <form class="modal" @submit.prevent="submitClaim">
        <h3>签领专项检查 {{ active.任务单号 }}</h3>
        <p class="page-desc">
          从企业档案领取 {{ active.监管地块 }} 的专项检查，范围仅限 {{ active.涉事排口 }}。
        </p>
        <label class="create-field">
          <span>承办人</span>
          <input v-model="inspector" data-testid="task-claim-inspector" required placeholder="签领的监管员" />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="closeModal">取消</button>
          <button class="btn primary" data-testid="task-claim-submit" type="submit" :disabled="busy">确认签领</button>
        </div>
      </form>
    </div>

    <!-- 提交现场检查结论 -->
    <div v-if="modal === 'conclude' && active" class="modal-backdrop" data-testid="task-conclude-modal">
      <form class="modal" @submit.prevent="submitConclude">
        <h3>提交检查结论 {{ active.任务单号 }}</h3>
        <p class="page-desc">
          结论与核实任务单关联提交后，意见办理板可继续办理公开答复。
        </p>
        <label class="create-field">
          <span>结论类别</span>
          <select v-model="category" data-testid="task-conclude-category" required>
            <option value="" disabled>请选择</option>
            <option value="属实">属实</option>
            <option value="不属实">不属实</option>
            <option value="需补查">需补查</option>
          </select>
        </label>
        <label class="create-field">
          <span>检查日期</span>
          <input v-model="checkDate" type="date" data-testid="task-conclude-date" required />
        </label>
        <label class="create-field">
          <span>现场检查结论</span>
          <input v-model="conclusion" data-testid="task-conclude-text" required placeholder="如：夜间排口抽检超标，已现场取证" />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="closeModal">取消</button>
          <button class="btn primary" data-testid="task-conclude-submit" type="submit" :disabled="busy">提交结论</button>
        </div>
      </form>
    </div>

    <footer class="page-foot">
      <span>共 {{ tasks.length }} 张核实任务单</span>
      <span v-if="notice" class="notice-text" data-testid="task-notice">{{ notice }}</span>
      <span v-if="errorMessage" class="error-text" data-testid="task-error">{{ errorMessage }}</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { boardAction, listVerifyTasks } from '@/api/backend-service'
import type { VerifyTask } from '@/data/types'

const emit = defineEmits<{ updated: [] }>()

const tasks = ref<VerifyTask[]>([])
const errorMessage = ref('')
const notice = ref('')
const busy = ref(false)
const modal = ref<'' | 'claim' | 'conclude'>('')
const active = ref<VerifyTask | null>(null)

const inspector = ref('')
const category = ref('')
const checkDate = ref('')
const conclusion = ref('')

function openClaim(task: VerifyTask) {
  active.value = task
  inspector.value = ''
  errorMessage.value = ''
  notice.value = ''
  modal.value = 'claim'
}

function openConclude(task: VerifyTask) {
  active.value = task
  category.value = ''
  checkDate.value = ''
  conclusion.value = ''
  errorMessage.value = ''
  notice.value = ''
  modal.value = 'conclude'
}

function closeModal() {
  modal.value = ''
  active.value = null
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
    emit('updated')
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '操作失败'
  } finally {
    busy.value = false
  }
}

async function submitClaim() {
  if (!active.value) return
  await run(`/tasks/${active.value.id}/claim`, { 承办人: inspector.value })
}

async function submitConclude() {
  if (!active.value) return
  await run(`/tasks/${active.value.id}/conclude`, {
    检查结论: conclusion.value,
    结论类别: category.value,
    检查日期: checkDate.value,
  })
}

async function reload() {
  errorMessage.value = ''
  try {
    tasks.value = await listVerifyTasks()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '核实任务单读取失败'
  }
}

onMounted(reload)
</script>

<style scoped>
.material-chip {
  display: inline-block;
  font-size: 12px;
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 2px 6px;
  margin: 1px 2px 1px 0;
  white-space: nowrap;
}
.notice-text {
  color: #175849;
}
.create-field select {
  width: 100%;
  box-sizing: border-box;
  border: 1px solid #9eafa4;
  border-radius: 6px;
  padding: 8px;
  font: inherit;
}
</style>
