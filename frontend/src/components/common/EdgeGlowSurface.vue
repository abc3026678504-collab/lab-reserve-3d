<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import '@/vendor/microkit/cursor-edge-glow.css'

defineProps<{ group?: boolean; label?: string; title?: string }>()
defineEmits<{ click: [event: MouseEvent] }>()
const host = ref<HTMLElement>()
const motion = matchMedia('(prefers-reduced-motion: reduce)')
let frame = 0
let last = 0
let bound = 1
let x = 0
let target = 0
let velocity = 0
let observer: ResizeObserver | undefined

// MicroKit Cursor Edge Glow Button, MIT. The original spring and gradients
// drive both the native action button and the two-button view switch.
function paint() {
  const style = host.value?.style
  if (!style) return
  const side = Math.max(-1, Math.min(1, x / bound))
  const magnitude = Math.abs(side)
  const intensity = Math.sqrt(magnitude)
  style.setProperty('--edge-offset', x.toFixed(2) + 'px')
  style.setProperty('--edge-left', String(side < 0 ? intensity : 0))
  style.setProperty('--edge-right', String(side > 0 ? intensity : 0))
  style.setProperty('--edge-filter', `hue-rotate(-5deg) saturate(${1 + 0.55 * magnitude}) brightness(${1 + 0.12 * magnitude})`)
}

function advance(now: number) {
  const dt = Math.min((now - last) / 1000, 0.032)
  const omega = 2 * Math.PI * 3.4
  last = now
  velocity += (omega * omega * (target - x) - 2 * 0.78 * omega * velocity) * dt
  x += velocity * dt
  if (motion.matches || (Math.abs(target - x) < 0.15 && Math.abs(velocity) < 0.6)) {
    x = target
    velocity = 0
    frame = 0
  } else {
    frame = requestAnimationFrame(advance)
  }
  paint()
}

function aim(next: number) {
  if (motion.matches) return
  target = Math.max(-bound, Math.min(bound, next))
  if (!frame) {
    last = performance.now()
    frame = requestAnimationFrame(advance)
  }
}

function follow(event: PointerEvent) {
  if (!host.value || event.pointerType === 'touch' || motion.matches) return
  const rect = host.value.getBoundingClientRect()
  aim(event.clientX - rect.left - rect.width / 2)
}

function hold() { target = x }

onMounted(() => {
  const el = host.value!
  const measure = () => {
    const next = el.getBoundingClientRect().width / 2 + 12
    x *= next / bound
    target *= next / bound
    bound = next
    paint()
  }
  // The demo rests with the light just beyond the right edge.
  x = target = bound
  measure()
  observer = new ResizeObserver(measure)
  observer.observe(el)
})
onBeforeUnmount(() => {
  observer?.disconnect()
  cancelAnimationFrame(frame)
})
</script>

<template>
  <div ref="host" class="edge-light-button" @pointermove="follow" @pointerleave="hold"
    @focusin="aim(0)" @focusout="hold">
    <span v-for="side in ['right', 'left']" :key="side" class="edge-light-button__glow"
      :class="{ 'edge-light-button__glow--mirrored': side === 'left' }" aria-hidden="true">
      <span class="edge-light-button__outer-glow" />
      <span class="edge-light-button__inner-glow" />
      <span class="edge-light-button__rim"><span class="edge-light-button__rim-glow" /></span>
    </span>
    <component :is="group ? 'div' : 'button'" class="edge-light-button__control"
      :type="group ? undefined : 'button'" :role="group ? 'group' : undefined" :aria-label="label"
      :title="title" @click="$emit('click', $event)">
      <span class="edge-light-button__light-track" aria-hidden="true">
        <span class="edge-light-button__light-core" />
        <span class="edge-light-button__light-bloom" />
      </span>
      <slot />
    </component>
  </div>
</template>

<style scoped>
.edge-light-button__control { height: var(--edge-height, 40px); padding-inline: var(--edge-padding, 3.25rem); }
.edge-light-button__light-track { --light-x: var(--edge-offset, 120px); pointer-events: none; }
.edge-light-button__glow { opacity: var(--edge-right, 1); filter: var(--edge-filter); }
.edge-light-button__glow--mirrored { opacity: var(--edge-left, 0); }
@media (prefers-reduced-motion: reduce), (prefers-contrast: more), (forced-colors: active) {
  .edge-light-button__light-track, .edge-light-button__glow { display: none; }
}
</style>
