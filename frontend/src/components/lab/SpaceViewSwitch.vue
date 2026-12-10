<script setup lang="ts">
import EdgeGlowSurface from '@/components/common/EdgeGlowSurface.vue'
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
  <EdgeGlowSurface group label="切换空间视图" class="view-switch" :data-plan="plan">
    <span class="indicator" aria-hidden="true" />
    <button type="button" :aria-pressed="!plan" :disabled="disabled3d" :title="title3d" @click="$emit('change', '3d')">
      <Box aria-hidden="true" />{{ label3d }}
    </button>
    <button type="button" :aria-pressed="plan" @click="$emit('change', 'plan')">
      <Grid2x2 aria-hidden="true" />平面
    </button>
  </EdgeGlowSurface>
</template>

<style scoped>
.view-switch { --cell: 64px; --edge-height: 36px; --edge-padding: 3px; }
.view-switch :deep(.edge-light-button__control) { gap: 0; cursor: default; }
.indicator {
  position: absolute;
  inset: 3px auto 3px 3px;
  width: var(--cell);
  border-radius: 99px;
  pointer-events: none;
  background: linear-gradient(#5457a8, var(--c-primary-active));
  box-shadow: inset 0 1px 0 #c7c7f370, 0 1px 3px #34335e45;
  transition: transform 380ms cubic-bezier(.32,.72,0,1);
}
.view-switch[data-plan="true"] .indicator { transform: translateX(100%); }
.view-switch button {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  width: var(--cell);
  height: 29px;
  padding: 0;
  border: 0;
  border-radius: 99px;
  background: transparent;
  color: #5a250a;
  font-size: var(--fs-sm);
  font-weight: 600;
}
.view-switch button[aria-pressed="true"] { color: white; }
.view-switch button:focus-visible { outline: 2px solid currentColor; outline-offset: -3px; }
.view-switch button:disabled { color: #5d5553; cursor: not-allowed; }
.view-switch svg { width: 15px; height: 15px; }
@media (max-width: 600px) {
  .view-switch { --cell: 46px; }
  .view-switch svg { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .indicator { transition: none; }
}
@media (forced-colors: active) {
  .view-switch button[aria-pressed="true"] { outline: 2px solid Highlight; outline-offset: -2px; }
}
</style>
