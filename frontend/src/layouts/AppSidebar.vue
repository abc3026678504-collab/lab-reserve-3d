<script setup lang="ts">
import { computed, type Component } from 'vue'
import {
  Boxes,
  Grid2x2,
  CalendarDays,
  ClipboardList,
  LayoutDashboard,
  ListChecks,
  Map,
  Wrench,
  Users,
} from '@lucide/vue'
import BrandMark from '@/components/common/BrandMark.vue'
import { currentUser } from '@/services/authService'

interface NavItem {
  to: string
  label: string
  icon: Component
  count?: number
}

const groups = computed<{ title: string; items: NavItem[] }[]>(() =>
  currentUser.value?.role === 'STUDENT'
    ? [
        {
          title: '学生',
          items: [
            { to: '/lab', label: '实验室空间', icon: Map },
            { to: '/my/reservations', label: '我的预约', icon: CalendarDays },
            { to: '/my/repairs', label: '设备报修', icon: Wrench },
          ],
        },
      ]
    : [
        {
          title: '管理',
          items: [
            { to: '/admin', label: '工作台', icon: LayoutDashboard },
            { to: '/admin/reservations', label: '预约审批', icon: ListChecks },
            { to: '/admin/repairs', label: '报修工单', icon: ClipboardList },
            { to: '/admin/users', label: '用户管理', icon: Users },
            { to: '/admin/devices', label: '设备管理', icon: Boxes },
          ],
        },
        {
          title: '空间',
          items: [
            { to: '/admin/layout', label: '空间布置', icon: Grid2x2 },
            { to: '/lab', label: '实验室空间', icon: Map },
          ],
        },
      ],
)
</script>

<template>
  <aside class="sidebar" aria-label="主导航">
    <RouterLink to="/" class="brand" title="返回首页">
      <BrandMark :size="30" />
      <span class="brand__text">
        <strong>LabSpace</strong>
        <small>实验室设备预约与报修</small>
      </span>
    </RouterLink>

    <nav class="nav">
      <div v-for="g in groups" :key="g.title" class="nav__group">
        <p class="nav__title">{{ g.title }}</p>
        <RouterLink
          v-for="item in g.items"
          :key="item.to"
          :to="item.to"
          class="nav__item"
          :class="{ 'is-exact': item.to === '/admin' }"
        >
          <component :is="item.icon" class="nav__icon" aria-hidden="true" />
          <span class="nav__label">{{ item.label }}</span>
          <span v-if="item.count" class="nav__count" :aria-label="`${item.count} 项待处理`">{{ item.count }}</span>
        </RouterLink>
      </div>
    </nav>

  </aside>
</template>

<style scoped>
.sidebar {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 16px 12px;
  border-right: 1px solid #192139;
  background: var(--nav-bg);
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 8px 16px;
  color: var(--nav-text);
}
.brand__text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}
.brand__text strong {
  font-size: 15px;
  letter-spacing: 0.02em;
}
.brand__text small {
  font-size: 11px;
  color: var(--nav-secondary);
}
.nav {
  display: flex;
  flex-direction: column;
  gap: 16px;
  flex: 1;
}
.nav__group {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.nav__title {
  padding: 0 10px 6px;
  font-size: 11px;
  font-weight: var(--fw-medium);
  letter-spacing: 0.08em;
  color: var(--nav-secondary);
}
.nav__item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  height: 38px;
  padding: 0 10px;
  border-radius: 8px;
  color: var(--nav-text);
  font-size: var(--fs-md);
  transition:
    background-color var(--dur-fast) var(--ease),
    color var(--dur-fast) var(--ease);
}
.nav__item:hover {
  background: #343f5d;
  color: var(--nav-text);
}
.nav__item.router-link-active:not(.is-exact),
.nav__item.is-exact.router-link-exact-active {
  background: var(--nav-selected);
  color: var(--c-primary-active);
  font-weight: var(--fw-medium);
}
.nav__item.router-link-active:not(.is-exact)::before,
.nav__item.is-exact.router-link-exact-active::before {
  content: '';
  position: absolute;
  left: -12px;
  top: 9px;
  bottom: 9px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--c-primary);
}
.nav__item--muted.router-link-active {
  background: transparent !important;
  color: var(--c-text-2) !important;
}
.nav__item--muted::before {
  display: none;
}
.nav__icon {
  width: 18px;
  height: 18px;
  flex: none;
  stroke-width: 1.75;
}
.nav__label {
  flex: 1;
}
.nav__count {
  min-width: 20px;
  padding: 0 6px;
  border-radius: var(--r-pill);
  background: var(--tone-amber-bg);
  color: var(--tone-amber);
  font-size: 11px;
  font-weight: var(--fw-semibold);
  line-height: 20px;
  text-align: center;
}
.sidebar__foot {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.demo-note {
  display: flex;
  gap: 10px;
  padding: 12px;
  border: 1px solid var(--tone-amber-bd);
  border-radius: var(--r-md);
  background: var(--tone-amber-bg);
  font-size: var(--fs-xs);
  color: var(--tone-amber);
  line-height: 1.5;
}
.demo-note strong {
  display: block;
  margin-bottom: 2px;
  font-size: var(--fs-sm);
}
.demo-note__dot {
  flex: none;
  width: 8px;
  height: 8px;
  margin-top: 6px;
  border-radius: 50%;
  background: currentColor;
}
.sidebar{background:var(--nav-bg);padding-top:24px}.brand{padding-bottom:28px}.brand__text strong{font-size:18px;letter-spacing:-.04em}.brand__text small{margin-top:4px}.nav__item{height:40px}.nav__item.router-link-active:not(.is-exact),.nav__item.is-exact.router-link-exact-active{background:var(--nav-selected);box-shadow:var(--shadow-1)}.nav__item.router-link-active:not(.is-exact)::before,.nav__item.is-exact.router-link-exact-active::before{display:none}.demo-note{padding:12px 6px;color:var(--c-text-2);border:0;background:transparent}.demo-note__dot{color:var(--c-primary)}
@media(max-width:900px){.sidebar{padding:16px 6px}.brand{justify-content:center;padding:4px 0 20px}.brand__text,.nav__title,.demo-note,.nav__count{display:none}.nav__item{justify-content:center}.nav__label{position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden}}
</style>
