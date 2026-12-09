<script setup lang="ts">
import type { StatusView } from '@/constants/status'

/** 状态标签：图标 + 文字 + 色调，三者同时出现，颜色不是唯一区分手段 */
withDefaults(defineProps<{ view: StatusView; size?: 'sm' | 'md'; subtle?: boolean }>(), {
  size: 'md',
  subtle: false,
})
</script>

<template>
  <span
    class="badge"
    :class="[`badge--${view.tone}`, `badge--${size}`, { 'badge--subtle': subtle }]"
    :title="view.hint"
  >
    <component :is="view.icon" class="badge__icon" aria-hidden="true" />
    <span>{{ view.label }}</span>
  </span>
</template>

<style scoped>
.badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 24px;
  padding: 0 8px 0 6px;
  border: 1px solid var(--bd);
  border-radius: var(--r-pill);
  background: var(--bg);
  color: var(--fg);
  font-size: var(--fs-xs);
  font-weight: var(--fw-medium);
  line-height: 1;
  white-space: nowrap;
}
.badge--sm {
  height: 20px;
  padding: 0 6px 0 5px;
  font-size: 11px;
}
.badge--subtle {
  border-color: transparent;
}
.badge__icon {
  width: 13px;
  height: 13px;
  flex: none;
}
.badge--sm .badge__icon {
  width: 12px;
  height: 12px;
}
.badge--teal {
  --fg: var(--tone-teal);
  --bg: var(--tone-teal-bg);
  --bd: var(--tone-teal-bd);
}
.badge--blue {
  --fg: var(--tone-blue);
  --bg: var(--tone-blue-bg);
  --bd: var(--tone-blue-bd);
}
.badge--violet {
  --fg: var(--tone-violet);
  --bg: var(--tone-violet-bg);
  --bd: var(--tone-violet-bd);
}
.badge--amber {
  --fg: var(--tone-amber);
  --bg: var(--tone-amber-bg);
  --bd: var(--tone-amber-bd);
}
.badge--red {
  --fg: var(--tone-red);
  --bg: var(--tone-red-bg);
  --bd: var(--tone-red-bd);
}
.badge--gray {
  --fg: var(--tone-gray);
  --bg: var(--tone-gray-bg);
  --bd: var(--tone-gray-bd);
}
</style>
