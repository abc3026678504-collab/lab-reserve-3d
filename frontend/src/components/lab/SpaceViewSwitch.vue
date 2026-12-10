<script setup lang="ts">
import { Box, Grid2x2 } from '@lucide/vue'

withDefaults(defineProps<{
  plan: boolean
  disabled3d: boolean
  label3d?: string
  title3d?: string
}>(), { label3d: '3D', title3d: '三维空间视角' })
defineEmits<{ change: [view: '3d' | 'plan'] }>()
</script>

<template>
  <div class="view-switch" :data-plan="plan" role="group" aria-label="切换空间视图">
    <span class="glide" aria-hidden="true" />
    <span class="indicator" aria-hidden="true" />
    <button type="button" :aria-pressed="!plan" :disabled="disabled3d" :title="title3d" @click="$emit('change', '3d')">
      <Box aria-hidden="true" />{{ label3d }}
    </button>
    <button type="button" :aria-pressed="plan" @click="$emit('change', 'plan')">
      <Grid2x2 aria-hidden="true" />平面
    </button>
  </div>
</template>

<style scoped>
/* MicroKit Glide Pill Tabs, adapted to two equal-width Vue buttons. */
.view-switch {
  --cell: 64px;
  position: relative;
  isolation: isolate;
  display: inline-grid;
  grid-template-columns: repeat(2, var(--cell));
  padding: 3px;
  border: 1px solid #889f94;
  border-radius: 99px;
  background: #ebf1ec;
  box-shadow: inset 0 1px 3px #3e635622, 0 2px 7px #27493626;
}
.glide, .indicator {
  position: absolute;
  inset: 3px auto 3px 3px;
  width: var(--cell);
  border-radius: inherit;
  pointer-events: none;
}
.glide { opacity: 0; background: #c9dfd3; transition: transform 300ms cubic-bezier(.32,.72,0,1), opacity 160ms; }
.indicator {
  background: linear-gradient(#287d6e, #175c53);
  box-shadow: inset 0 1px 0 #a7decc70, 0 1px 3px #20453a45;
  transition: transform 380ms cubic-bezier(.32,.72,0,1);
}
.view-switch[data-plan="true"] .indicator,
.view-switch:has(button:last-child:is(:hover, :focus-visible)) .glide { transform: translateX(100%); }
.view-switch:has(button:enabled:is(:hover, :focus-visible)) .glide { opacity: 1; }
.view-switch button {
  position: relative;
  display: inline-flex;
  justify-content: center;
  align-items: center;
  gap: 5px;
  height: 29px;
  padding: 0;
  border: 0;
  border-radius: inherit;
  background: transparent;
  color: #314e42;
  font-size: var(--fs-sm);
  font-weight: 600;
}
.view-switch button[aria-pressed="true"] { color: white; text-shadow: 0 1px 2px #164d3e; }
.view-switch button:focus-visible { outline-offset: 1px; }
.view-switch button:disabled { color: var(--control-muted-ink); cursor: not-allowed; }
.view-switch svg { width: 15px; height: 15px; }
@media (max-width: 600px) {
  .view-switch { --cell: 46px; }
  .view-switch svg { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .glide, .indicator { transition: none; }
}
@media (forced-colors: active) {
  .view-switch button[aria-pressed="true"] { outline: 2px solid Highlight; outline-offset: -2px; }
}
</style>
