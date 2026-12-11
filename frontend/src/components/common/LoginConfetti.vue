<script setup lang="ts">
const props = defineProps<{ durationMs: number }>()
const colors = ['#f43d62', '#ff9024', '#ffca19', '#238bea', '#9757e9', '#ec47aa', '#22b776']

// Each group fans out from one point on the card's top edge.
const papers = Array.from({ length: 42 }, (_, index) => {
  const nozzle = index % 7
  const ribbon = Math.floor(index / 7)
  const delay = (nozzle * 17 + ribbon * 11) % 95
  return {
    left: (8 + nozzle * 14) + '%',
    backgroundColor: colors[(nozzle + 3 * ribbon) % colors.length],
    animationDelay: delay + 'ms',
    animationDuration: (props.durationMs - delay - (index * 29) % 170) + 'ms',
    '--fan': ((ribbon - 2.5) * 2.2) + 'cqw',
    '--sway': ((index % 2 ? -1 : 1) * (6 + index % 11)) + 'px',
    '--drop': (43 + (index * 13) % 38) + 'cqh',
    '--spin': ((index % 2 ? -1 : 1) * (100 + (index * 31) % 160)) + 'deg',
  }
})
</script>

<template>
  <div class="login-confetti" aria-hidden="true" inert>
    <i v-for="(paper, index) in papers" :key="index" :style="paper" />
  </div>
</template>

<style scoped>
.login-confetti {
  position: absolute;
  inset: 0;
  z-index: 3;
  border-radius: inherit;
  overflow: hidden;
  pointer-events: none;
  container-type: size;
}
.login-confetti i {
  position: absolute;
  top: -10px;
  width: 6px;
  height: 10px;
  border-radius: 1px;
  animation: paper-fall linear both;
}
.login-confetti i:nth-child(3n) { width: 5px; height: 6px; }
.login-confetti i:nth-child(4n) { width: 4px; border-radius: 2px; }
@keyframes paper-fall {
  0% { opacity: 0; transform: translate(0, 0); animation-timing-function: ease-out; }
  5% { opacity: 1; }
  20% { transform: translate(var(--fan), calc(var(--drop) * .33)) rotate(var(--spin)); }
  48% { transform: translate(calc(var(--fan) + var(--sway)), calc(var(--drop) * .56)) rotate(calc(var(--spin) * 1.4)) rotateY(62deg); }
  75% { opacity: 1; transform: translate(calc(var(--fan) - var(--sway)), calc(var(--drop) * .8)) rotate(calc(var(--spin) * 1.7)) rotateY(145deg); }
  100% { opacity: 0; transform: translate(calc(var(--fan) + var(--sway)), var(--drop)) rotate(calc(var(--spin) * 2)) rotateY(215deg); }
}
@media (prefers-reduced-motion: reduce) {
  .login-confetti { display: none; }
}
</style>
