<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Clock, GraduationCap, ShieldCheck } from '@lucide/vue'
import { useDemoRole, type DemoRole } from '@/composables/useDemoRole'
import { DEMO_CLOCK } from '@/services'
import { formatDateLabel } from '@/utils/date'

const route = useRoute()
const router = useRouter()
const { role, user, setRole } = useDemoRole()

const title = computed(() => route.meta.title ?? '')
const subtitle = computed(() => route.meta.subtitle ?? '')
const clockLabel = `${formatDateLabel(DEMO_CLOCK.date)} ${DEMO_CLOCK.time}`

function switchRole(next: DemoRole) {
  if (next === role.value) return
  setRole(next)
  router.push(next === 'ADMIN' ? '/admin' : '/lab')
}
</script>

<template>
  <header class="topbar">
    <div class="topbar__title">
      <h1>{{ title }}</h1>
      <p v-if="subtitle">{{ subtitle }}</p>
    </div>

    <div class="topbar__right">
      <span class="chip" title="演示时钟：所有页面的“今天”统一来自这里，非真实系统时间">
        <Clock aria-hidden="true" />
        <span>演示时钟</span>
        <strong class="num">{{ clockLabel }}</strong>
      </span>

      <div class="role" role="group" aria-label="演示角色切换（非真实登录）">
        <div class="segmented">
          <button
            type="button"
            class="segmented__item"
            :aria-pressed="role === 'STUDENT'"
            @click="switchRole('STUDENT')"
          >
            <GraduationCap aria-hidden="true" />学生
          </button>
          <button
            type="button"
            class="segmented__item"
            :aria-pressed="role === 'ADMIN'"
            @click="switchRole('ADMIN')"
          >
            <ShieldCheck aria-hidden="true" />管理员
          </button>
        </div>
      </div>

      <div class="user" :title="`${user.name} · ${user.affiliation}（虚构演示身份）`">
        <span class="user__avatar" aria-hidden="true">{{ user.name.slice(-2) }}</span>
        <span class="user__text">
          <strong>{{ user.name }}</strong>
          <small>{{ user.affiliation }}</small>
        </span>
      </div>
    </div>
  </header>
</template>

<style scoped>
.topbar {
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  height: var(--topbar-h);
  padding: 0 24px;
  border-bottom: 1px solid var(--c-border);
  background: rgba(244, 243, 239, 0.92);
  backdrop-filter: saturate(1.2) blur(8px);
}
.topbar__title {
  display: flex;
  align-items: baseline;
  gap: 12px;
  min-width: 0;
}
.topbar__title h1 {
  font-size: var(--fs-xl);
  white-space: nowrap;
}
.topbar__title p {
  overflow: hidden;
  font-size: var(--fs-sm);
  color: var(--c-text-3);
  white-space: nowrap;
  text-overflow: ellipsis;
}
.topbar__right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: none;
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 10px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-pill);
  background: var(--c-surface);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  white-space: nowrap;
}
.chip strong {
  color: var(--c-text);
  font-weight: var(--fw-medium);
}
.chip svg {
  width: 14px;
  height: 14px;
}
.chip--demo {
  border-color: var(--tone-amber-bd);
  background: var(--tone-amber-bg);
  color: var(--tone-amber);
  font-weight: var(--fw-semibold);
}
.role {
  display: flex;
  align-items: center;
  gap: 8px;
}
.role__caption {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.user {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 10px;
  border-left: 1px solid var(--c-border);
}
.user__avatar {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #dfe9e6;
  color: var(--c-primary-active);
  font-size: 12px;
  font-weight: var(--fw-semibold);
}
.user__text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}
.user__text strong {
  font-size: var(--fs-sm);
}
.user__text small {
  font-size: 11px;
  color: var(--c-text-3);
}
@media (max-width: 1439px) {
  .topbar__title p,
  .user__text,
  .role__caption {
    display: none;
  }
}
.topbar {background:rgba(245,246,247,.92);backdrop-filter:blur(18px);border-color:transparent;}
.topbar__title {display:block}.topbar__title h1 {font-size:clamp(21px,2vw,29px);letter-spacing:-.04em}.topbar__title p {margin-top:3px;}
.chip {background:transparent;border:0;padding:0 6px;}.user__avatar {background:#e1ebe7;}
@media(max-width:760px){.topbar {position:static; flex-wrap:wrap;height:auto; padding:16px 14px 4px;gap:8px}.topbar__right{gap:4px}.chip,.user{display:none}.topbar__right .segmented__item{padding:0 8px}}
</style>
