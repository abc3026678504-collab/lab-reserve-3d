<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { Check } from '@lucide/vue'
import type { FeedbackPoint } from '@/composables/useToast'

const props = defineProps<{ origin?: FeedbackPoint }>()
const palette = ['#15766a', '#e5ab49', '#6baad0', '#dd826d', '#77b99f']
const papers = Array.from({ length: 16 }, (_, i) => {
  const angle = Math.PI * (0.08 + 0.84 * i / 15)
  const distance = 47 + (i * 29) % 38
  return {
    '--drift': Math.round(Math.cos(angle) * distance) + 'px',
    '--lift': -Math.round(Math.sin(angle) * distance) + 'px',
    '--turn': (i % 2 ? -1 : 1) * (90 + i * 23) + 'deg',
    '--delay': 150 + (i % 4) * 18 + 'ms',
    '--paper': palette[i % palette.length],
  }
})
const icon = ref<HTMLElement>()
let timer: number | undefined
onMounted(() => {
  if (!props.origin || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const { x, y } = props.origin
  timer = window.setTimeout(async () => {
    try {
      const { default: fx } = await import('@/vendor/sakuga-vfx/core.js')
      if (!icon.value?.isConnected || fx.calm || document.hidden) return
      Object.assign(fx.P, { fill: '#fbfff4', shade: '#9bdcc9', line: '#276f62', accent: '#e4ab4b' })
      fx.burst(x + scrollX, y + scrollY, { r: 32, spikes: 10, life: 0.33 })
      fx.shards(x + scrollX, y + scrollY, { n: 7, speed: 145, size: 3, life: 0.55 })
    } catch {
      // The visible success message also works offline if the effects chunk fails to load.
    }
  }, 140)
})
onBeforeUnmount(() => window.clearTimeout(timer))
</script>

<template>
  <span ref="icon" class="success-mark" aria-hidden="true">
    <Check />
    <i v-for="(style, index) in papers" :key="index" :style="style" />
  </span>
</template>

<style scoped>
.success-mark { position: relative; display: grid; place-items: center; pointer-events: none; }
.success-mark svg { width: 18px; height: 18px; stroke-width: 3; }
.success-mark i { display: none; }
@media (prefers-reduced-motion: no-preference) {
  .success-mark svg { animation: stamp 180ms ease-out both; }
  .success-mark i {
    display: block;
    position: absolute;
    left: 50%;
    top: 50%;
    width: 4px;
    height: 8px;
    border-radius: 1px;
    background: var(--paper);
    animation: confetti 720ms var(--delay) both;
  }
  .success-mark i:nth-of-type(3n) { width: 5px; height: 5px; border-radius: 50%; }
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
