import { createRouter, createWebHistory } from 'vue-router'

import EnterpriseSuperView from '@/views/EnterpriseSuperView.vue'
import FeedbackBoardView from '@/views/FeedbackBoardView.vue'
import Overview from '@/views/Overview.vue'
import SoilPollutionDashboard from '@/views/SoilPollutionDashboard.vue'
import WorkbenchView from '@/views/WorkbenchView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'overview', component: Overview },
    { path: '/dashboard', name: 'dashboard', component: SoilPollutionDashboard },
    { path: '/feedback-board', name: 'feedback-board', component: FeedbackBoardView },
    { path: '/enterprise_super', name: 'enterprise-super', component: EnterpriseSuperView },
    { path: '/:moduleKey', name: 'module', component: WorkbenchView, props: true },
  ],
})

export default router
