<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

const props = defineProps<{ durationMs: number }>()
const canvas = ref<HTMLCanvasElement | null>(null)
const colors = ['#e94069', '#f88828', '#e9b21d', '#277dd3', '#9254d4', '#e854a0', '#1ca17f', '#f1c464']
let frame = 0

onMounted(() => {
  const surface = canvas.value
  const motion = matchMedia('(prefers-reduced-motion: reduce)')
  if (!surface || document.hidden || motion.matches) return
  const ctx = surface.getContext('2d')
  if (!ctx) return

  const papersPerSide = 112
  const papers = Array.from({ length: papersPerSide * 2 }, (_, i) => {
    const fromLeft = i % 2 === 0
    // Randomize within equally spaced angles so even the edges of each fan get paper.
    const ray = (Math.floor(i / 2) + Math.random()) / papersPerSide
    const angle = (4 + 70 * ray) * Math.PI / 180
    const heading = fromLeft ? angle : Math.PI - angle
    const reach = .28 + (Math.random() + Math.random()) * .26
    return {
      fromLeft, heading,
      launchX: Math.cos(heading) * reach,
      launchY: Math.sin(heading) * reach,
      delay: Math.random() * .045,
      drag: 13 + Math.random() * 5,
      fall: .28 + Math.random() * .55,
      flutter: 3 + Math.random() * 8,
      phase: Math.random() * Math.PI * 2,
      spin: (Math.random() < .5 ? -1 : 1) * (5 + Math.random() * 9),
      length: 2.8 + Math.random() ** 2 * 6,
      thickness: 1.5 + Math.random() * 2.1,
      fadeAt: .70 + Math.random() * .13,
      color: colors[i % colors.length],
    }
  })
  const start = performance.now()

  function draw(now: number) {
    if (!surface || !ctx) return
    const width = surface.clientWidth
    const height = surface.clientHeight
    const dpr = Math.min(window.devicePixelRatio || 1, 2)
    if (surface.width !== Math.round(width * dpr) || surface.height !== Math.round(height * dpr)) {
      surface.width = Math.round(width * dpr)
      surface.height = Math.round(height * dpr)
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.clearRect(0, 0, width, height)
    const progress = (now - start) / props.durationMs
    if (progress >= 1 || document.hidden || motion.matches) return

    const inset = Math.min(15, width * .035)
    const span = width - 2 * inset
    for (const paper of papers) {
      const t = progress - paper.delay
      if (t <= 0) continue
      const travel = 1 - Math.exp(-paper.drag * t)
      const dx = paper.launchX * span
      const dy = paper.launchY * span
      const nozzleX = paper.fromLeft ? inset : width - inset
      const flutter = Math.sin(paper.phase + t * 10) - Math.sin(paper.phase)
      const x = nozzleX + dx * travel + paper.flutter * t * flutter
      // Downward drift takes over as the initial impulse dies away.
      const y = inset + dy * travel + height * paper.fall * (t - (1 - Math.exp(-5 * t)) / 5)
      const alpha = Math.min(1, (1 - progress) / (1 - paper.fadeAt))
      ctx.fillStyle = ctx.strokeStyle = paper.color

      if (travel < .94) {
        const trail = Math.min(travel, .012 * paper.drag * (1 - travel))
        ctx.globalAlpha = .8 * (1 - travel)
        ctx.lineWidth = paper.thickness * .65
        ctx.beginPath()
        ctx.moveTo(x - dx * trail, y - dy * trail)
        ctx.lineTo(x, y)
        ctx.stroke()
      }

      const flip = Math.abs(Math.cos(paper.phase + paper.spin * t))
      ctx.save()
      ctx.translate(x, y)
      ctx.rotate(paper.heading + paper.spin * (t - travel / paper.drag))
      ctx.globalAlpha = alpha * (.72 + .28 * flip)
      const thickness = paper.thickness * (.18 + .82 * flip)
      ctx.fillRect(-paper.length / 2, -thickness / 2, paper.length, thickness)
      ctx.restore()
    }
    frame = requestAnimationFrame(draw)
  }
  frame = requestAnimationFrame(draw)
})
onBeforeUnmount(() => cancelAnimationFrame(frame))
</script>

<template>
  <div class="login-confetti" aria-hidden="true" inert>
    <canvas ref="canvas" />
  </div>
</template>

<style scoped>
.login-confetti {
  position: absolute;
  grid-area: 1 / 1 / 2 / 2;
  inset: calc(0px - var(--spread-padding)) 0 0 calc(0px - var(--spread-padding));
  z-index: 3;
  border-top-left-radius: inherit;
  overflow: hidden;
  pointer-events: none;
}
.login-confetti canvas { display: block; width: 100%; height: 100%; }
@media (prefers-reduced-motion: reduce) {
  .login-confetti { display: none; }
}
</style>
