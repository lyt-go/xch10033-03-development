<template>
  <WorkbenchView :key="stamp" module-key="enterprise_super" />
  <VerifyTaskPanel @updated="stamp += 1" />
</template>

<script setup lang="ts">
import { ref } from 'vue'

import WorkbenchView from '@/views/WorkbenchView.vue'
import VerifyTaskPanel from '@/views/VerifyTaskPanel.vue'

// 核实任务单签领/结案会联动监管档案，面板更新后重载上方工作台。
const stamp = ref(0)
</script>
