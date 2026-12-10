<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import { currentUser as user, logout } from '@/services/authService'
const route = useRoute()
const now = ref(new Date())
let timer: number
onMounted(() => {
  timer = window.setInterval(() => {
    now.value = new Date()
  }, 1000)
})
onBeforeUnmount(() => clearInterval(timer))
</script>
<template>
 <header class="topbar">
  <div class="topbar__title"><h1>{{ route.meta.title }}</h1><p>{{ route.meta.subtitle }}</p></div>
  <div v-if="user" class="topbar__right">
   <time class="chip">{{ now.toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'}) }}</time>
   <div class="user" :title="user.affiliation"><strong>{{ user.name }}</strong><span class="user__text">{{ user.affiliation }}</span></div>
   <button class="btn btn--sm" @click="logout">退出登录</button>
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
  background: var(--c-primary-soft);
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
.topbar {background:color-mix(in srgb, var(--c-bg) 92%, transparent);backdrop-filter:blur(18px);border-color:transparent;}
.topbar__title {display:block}.topbar__title h1 {font-size:clamp(21px,2vw,29px);letter-spacing:-.04em}.topbar__title p {margin-top:3px;}
.chip {background:transparent;border:0;padding:0 6px;}.user__avatar {background:var(--c-primary-soft);}
@media(max-width:760px){.topbar {position:static; flex-wrap:wrap;height:auto; padding:16px 14px 4px;gap:8px}.topbar__right{gap:4px}.chip,.user{display:none}.topbar__right .segmented__item{padding:0 8px}}
</style>
