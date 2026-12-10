<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { Box, Grid2x2 } from '@lucide/vue'

withDefaults(defineProps<{
  plan: boolean
  disabled3d: boolean
  label3d?: string
  title3d?: string
}>(), { label3d: '3D', title3d: '三维空间视角' })
defineEmits<{ change: [view: '3d' | 'plan'] }>()
// MicroKit Cursor Edge Glow Button spring, scaled to the shared view switch.
const rail = ref<HTMLElement>()
let position = 1
let target = 1
let velocity = 0
let frame = 0
let lastTime = 0

function paint(now: number) {
  const dt = Math.min((now - lastTime) / 1000, 0.032)
  lastTime = now
  const omega = 2 * Math.PI * 3.4
  velocity += (omega * omega * (target - position) - 2 * 0.78 * omega * velocity) * dt
  position += velocity * dt
  const settled = Math.abs(target - position) < 0.001 && Math.abs(velocity) < 0.005
  if (settled) {
    position = target
    velocity = 0
  }
  rail.value?.style.setProperty('--light-x', `${(position * 100).toFixed(2)}%`)
  frame = settled ? 0 : requestAnimationFrame(paint)
}

function aim(at: number) {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  target = Math.min(1, Math.max(0, at))
  if (!frame) {
    lastTime = performance.now()
    frame = requestAnimationFrame(paint)
  }
}

function followPointer(event: PointerEvent) {
  if (!rail.value || event.pointerType === 'touch') return
  const bounds = rail.value.getBoundingClientRect()
  aim((event.clientX - bounds.left) / bounds.width)
}
onBeforeUnmount(() => cancelAnimationFrame(frame))
</script>

<template>
  <div ref="rail" class="view-switch" :data-plan="plan" role="group" aria-label="切换空间视图"
    @pointermove="followPointer" @pointerleave="aim(plan ? 0.75 : 0.25)">
    <span class="glide" aria-hidden="true" />
    <span class="indicator" aria-hidden="true" />
    <button type="button" :aria-pressed="!plan" :disabled="disabled3d" :title="title3d" @focusin="aim(0.25)" @click="$emit('change', '3d')">
      <Box aria-hidden="true" />{{ label3d }}
    </button>
    <button type="button" :aria-pressed="plan" @focusin="aim(0.75)" @click="$emit('change', 'plan')">
      <Grid2x2 aria-hidden="true" />平面
    </button>
  </div>
</template>

<style scoped>
/* MicroKit Glide Pill Tabs, adapted to two equal-width Vue buttons. */
.view-switch {
  --cell: 64px;
  --light-x: 100%;
  position: relative;
  isolation: isolate;
  display: inline-grid;
  grid-template-columns: repeat(2, var(--cell));
  padding: 3px;
  border: 1px solid #8189a2;
  border-radius: 99px;
  background: #eff0f9;
  box-shadow: inset 0 1px 3px #4b527522, 0 2px 7px #383d6126;
}
/* Confine the warm moving light to the rim so both labels keep their contrast. */
.view-switch::before, .view-switch::after {
  content: '';
  position: absolute;
  inset: -2px;
  border-radius: inherit;
  pointer-events: none;
  background: radial-gradient(ellipse 30px 130% at var(--light-x) 50%,
    #ffffed 12%, #ffd396 40%, #ff9166 68%, transparent 100%);
  padding: 2px;
  mask: linear-gradient(#fff 0 0) content-box exclude, linear-gradient(#fff 0 0);
}
.view-switch::before { inset: -4px; padding: 4px; filter: blur(2px); opacity: .50; }
.glide, .indicator {
  position: absolute;
  inset: 3px auto 3px 3px;
  width: var(--cell);
  border-radius: inherit;
  pointer-events: none;
}
.glide { opacity: 0; background: #d9dcf2; transition: transform 300ms cubic-bezier(.32,.72,0,1), opacity 160ms; }
.indicator {
  background: linear-gradient(#5457a8, var(--c-primary-active));
  box-shadow: inset 0 1px 0 #c7c7f370, 0 1px 3px #34335e45;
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
  color: var(--control-ink);
  font-size: var(--fs-sm);
  font-weight: 600;
}
.view-switch button[aria-pressed="true"] { color: white; text-shadow: 0 1px 2px #302d60; }
.view-switch button:focus-visible { outline-offset: 1px; }
.view-switch button:disabled { color: var(--control-muted-ink); cursor: not-allowed; }
.view-switch svg { width: 15px; height: 15px; }
@media (max-width: 600px) {
  .view-switch { --cell: 46px; }
  .view-switch svg { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .glide, .indicator { transition: none; }
  .view-switch::before, .view-switch::after { display: none; }
}
@media (forced-colors: active) {
  .view-switch::before, .view-switch::after { display: none; }
  .view-switch button[aria-pressed="true"] { outline: 2px solid Highlight; outline-offset: -2px; }
}
</style>
