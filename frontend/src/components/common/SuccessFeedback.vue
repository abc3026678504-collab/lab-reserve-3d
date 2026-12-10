<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { Check } from '@lucide/vue'
import type { FeedbackPoint } from '@/composables/useToast'

const props = defineProps<{ origin?: FeedbackPoint }>()
const palette = ['#f43d62', '#ff9024', '#ffca19', '#238bea', '#9757e9', '#ec47aa', '#22b776']
const paperCount = 21
const papers = Array.from({ length: paperCount }, (_, i) => {
  const angle = Math.PI * (0.08 + 0.84 * i / (paperCount - 1))
  const distance = 42 + (i * 29) % 61
  return {
    '--drift': Math.round(Math.cos(angle) * distance) + 'px',
    '--lift': -Math.round(Math.sin(angle) * distance) + 'px',
    '--turn': (i % 2 ? -1 : 1) * (90 + i * 23) + 'deg',
    '--delay': 150 + (i % 4) * 18 + 'ms',
    '--paper': palette[i % palette.length],
  }
})
interface SakugaButton extends HTMLElement {
  impact(): void
  done(): void
}
let timer: number | undefined
let replay: SakugaButton | undefined
let paperTimer: number | undefined
const spraying = ref(false)
onMounted(() => {
  const origin = props.origin
  if (!origin || document.hidden || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  spraying.value = true
  paperTimer = window.setTimeout(() => { spraying.value = false }, 1000)
  if (origin.control.localName !== 'sakuga-button') return
  timer = window.setTimeout(() => {
    if (document.hidden || !customElements.get('sakuga-button')) return
    let button = origin.control as SakugaButton
    // A successful dialog closes immediately. The same upstream button can finish
    // its reaction at the original position without taking focus or receiving clicks.
    if (typeof button.impact !== 'function' || !button.isConnected || button.closest('[role="dialog"]') || !button.getClientRects().length) {
      replay = document.createElement('sakuga-button') as SakugaButton
      replay.className = 'sakuga-action sakuga-replay'
      replay.textContent = origin.label
      replay.inert = true
      replay.setAttribute('aria-hidden', 'true')
      Object.assign(replay.style, {
        left: origin.x + 'px', top: origin.y + 'px',
        width: origin.width + 'px', height: origin.height + 'px',
      })
      document.body.append(replay)
      button = replay
      timer = window.setTimeout(() => replay?.remove(), 700)
    }
    button.impact()
    button.done()
  }, 140)
})
onBeforeUnmount(() => {
  window.clearTimeout(timer)
  window.clearTimeout(paperTimer)
  replay?.remove()
})
</script>

<template>
  <span class="success-mark" aria-hidden="true">
    <Check />
  </span>
  <Teleport to="body">
    <div v-if="spraying && origin" class="confetti-layer" aria-hidden="true" inert>
      <span class="confetti-source" :style="{ left: origin.sparkX + 'px', top: origin.sparkY + 'px' }">
        <i v-for="(style, index) in papers" :key="index" :style="style" />
      </span>
    </div>
  </Teleport>
</template>

<style scoped>
.success-mark { position: relative; display: grid; place-items: center; pointer-events: none; }
.success-mark svg { width: 18px; height: 18px; stroke-width: 3; }
.confetti-layer { display: none; }
@media (prefers-reduced-motion: no-preference) {
  .success-mark svg { animation: stamp 180ms ease-out both; }
  .confetti-layer {
    display: block;
    position: fixed;
    inset: 0;
    overflow: clip;
    pointer-events: none;
    z-index: calc(var(--z-toast) + 1);
  }
  .confetti-source { position: absolute; width: 0; height: 0; }
  .confetti-source i {
    display: block;
    position: absolute;
    left: 50%;
    top: 50%;
    width: 5px;
    height: 9px;
    border-radius: 1px;
    background: var(--paper);
    animation: confetti 760ms var(--delay) both;
  }
  .confetti-source i:nth-of-type(3n) { width: 5px; height: 5px; border-radius: 50%; }
}
@keyframes stamp {
  from { transform: scale(.65); }
  74% { transform: scale(1.1); }
  to { transform: scale(1); }
}
@keyframes confetti {
  0% { opacity: 0; transform: scale(.3); animation-timing-function: ease-out; }
  12% { opacity: 1; }
  48% { transform: translate(calc(var(--drift) * .72), var(--lift)) rotate(var(--turn)); animation-timing-function: ease-in; }
  70% { opacity: 1; }
  100% { opacity: 0; transform: translate(var(--drift), calc(var(--lift) + 46px)) rotate(calc(var(--turn) * 1.7)) scale(.65); }
}
</style>
