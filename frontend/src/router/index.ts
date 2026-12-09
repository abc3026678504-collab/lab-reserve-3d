import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import { useDemoRole, type DemoRole } from '@/composables/useDemoRole'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    subtitle?: string
    /** 进入该页面时切换到的演示角色；不设则保持当前角色 */
    demoRole?: DemoRole
  }
}

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'entry',
    component: () => import('@/views/DemoEntryView.vue'),
    meta: { title: '演示入口' },
  },
  {
    path: '/',
    component: AppLayout,
    children: [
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
        meta: { title: '我的预约', subtitle: '查看申请进度、签到与取消', demoRole: 'STUDENT' },
      },
      {
        path: 'my/repairs',
        name: 'my-repairs',
        component: () => import('@/views/student/RepairView.vue'),
        meta: { title: '设备报修', subtitle: '提交故障并跟踪处理进度', demoRole: 'STUDENT' },
      },
      {
        path: 'admin',
        name: 'admin-dashboard',
        component: () => import('@/views/admin/AdminDashboardView.vue'),
        meta: { title: '工作台', subtitle: '今日待办与设备状态', demoRole: 'ADMIN' },
      },
      {
        path: 'admin/layout',
        name: 'admin-layout',
        component: () => import('@/views/admin/AdminLayoutView.vue'),
        meta: { title: '空间布置', subtitle: '调整家具与设备位置，发布实验室布局', demoRole: 'ADMIN' },
      },
      {
        path: 'admin/devices',
        name: 'admin-devices',
        component: () => import('@/views/admin/AdminDevicesView.vue'),
        meta: { title: '设备管理', subtitle: '两间实验室的设备台账', demoRole: 'ADMIN' },
      },
      {
        path: 'admin/reservations',
        name: 'admin-reservations',
        component: () => import('@/views/admin/AdminReservationsView.vue'),
        meta: { title: '预约审批', subtitle: '处理学生提交的设备预约申请', demoRole: 'ADMIN' },
      },
      {
        path: 'admin/repairs',
        name: 'admin-repairs',
        component: () => import('@/views/admin/AdminRepairsView.vue'),
        meta: { title: '报修工单', subtitle: '确认故障、跟进维修与恢复设备', demoRole: 'ADMIN' },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach((to) => {
  // 演示角色随页面切换，仅影响导航展示；正式权限须由服务端校验
  if (to.meta.demoRole) useDemoRole().setRole(to.meta.demoRole)
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · LabSpace 实验室` : 'LabSpace 实验室'
})

export default router
