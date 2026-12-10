import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import { restoreSession } from '@/services/authService'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    subtitle?: string
    /** 访问该页面所需的账号角色 */
    role?: 'ADMIN' | 'STUDENT'
  }
}

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/login',
  },
  { path: '/login', component: () => import('@/views/LoginView.vue'), meta: { title: '登录' } },
  {
    path: '/',
    component: AppLayout,
    children: [
      {
        path: 'admin/users',
        component: () => import('@/views/admin/AdminUsersView.vue'),
        meta: { title: '用户管理', role: 'ADMIN' },
      },
      {
        path: 'lab',
        name: 'lab',
        component: () => import('@/views/student/LabSpaceView.vue'),
        meta: { title: '实验室空间', subtitle: '在空间中找到设备，查看时段并发起预约' },
      },
      {
        path: 'my/reservations',
        name: 'my-reservations',
        component: () => import('@/views/student/MyReservationsView.vue'),
        meta: { title: '我的预约', subtitle: '查看申请进度、签到与取消', role: 'STUDENT' },
      },
      {
        path: 'my/repairs',
        name: 'my-repairs',
        component: () => import('@/views/student/RepairView.vue'),
        meta: { title: '设备报修', subtitle: '提交故障并跟踪处理进度', role: 'STUDENT' },
      },
      {
        path: 'admin',
        name: 'admin-dashboard',
        component: () => import('@/views/admin/AdminDashboardView.vue'),
        meta: { title: '工作台', subtitle: '今日待办与设备状态', role: 'ADMIN' },
      },
      {
        path: 'admin/layout',
        name: 'admin-layout',
        component: () => import('@/views/admin/AdminLayoutView.vue'),
        meta: { title: '空间布置', subtitle: '调整家具与设备位置，发布实验室布局', role: 'ADMIN' },
      },
      {
        path: 'admin/devices',
        name: 'admin-devices',
        component: () => import('@/views/admin/AdminDevicesView.vue'),
        meta: { title: '设备管理', subtitle: '查看各实验室的设备台账', role: 'ADMIN' },
      },
      {
        path: 'admin/reservations',
        name: 'admin-reservations',
        component: () => import('@/views/admin/AdminReservationsView.vue'),
        meta: { title: '预约审批', subtitle: '处理学生提交的设备预约申请', role: 'ADMIN' },
      },
      {
        path: 'admin/repairs',
        name: 'admin-repairs',
        component: () => import('@/views/admin/AdminRepairsView.vue'),
        meta: { title: '报修工单', subtitle: '确认故障、跟进维修与恢复设备', role: 'ADMIN' },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (to.name === 'lab' && from.name === 'lab') return savedPosition ?? false
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  const user = await restoreSession().catch(() => null)
  if (!user) return to.path === '/login' || { path: '/login', query: { redirect: to.fullPath } }
  const home = user.role === 'ADMIN' ? '/admin' : '/lab'
  if (to.path === '/login' || (to.meta.role && to.meta.role !== user.role)) return home
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · LabSpace 实验室` : 'LabSpace 实验室'
})

export default router
