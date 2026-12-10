<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { MapPin } from '@lucide/vue'

const frame = ref<HTMLElement>()
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)')
let raf = 0
let last = 0
let pitch = 0, yaw = 0
let pitchSpeed = 0, yawSpeed = 0
let targetPitch = 0, targetYaw = 0

function paint() {
  const style = frame.value?.style
  style?.setProperty('--studio-pitch', pitch.toFixed(3) + 'deg')
  style?.setProperty('--studio-yaw', yaw.toFixed(3) + 'deg')
}

function advance(now: number) {
  // Small physics steps keep the rebound consistent across display refresh rates.
  let remaining = Math.min((now - last) / 1000, 0.04)
  last = now
  while (remaining > 0) {
    const dt = Math.min(remaining, 1 / 120)
    pitchSpeed += (245 * (targetPitch - pitch) - 20 * pitchSpeed) * dt
    yawSpeed += (245 * (targetYaw - yaw) - 20 * yawSpeed) * dt
    pitch += pitchSpeed * dt
    yaw += yawSpeed * dt
    remaining -= dt
  }
  if (Math.max(Math.abs(targetPitch - pitch), Math.abs(targetYaw - yaw)) < 0.012 &&
      Math.max(Math.abs(pitchSpeed), Math.abs(yawSpeed)) < 0.12) {
    pitch = targetPitch
    yaw = targetYaw
    pitchSpeed = yawSpeed = raf = 0
  } else {
    raf = requestAnimationFrame(advance)
  }
  paint()
}

function startSpring() {
  if (raf) return
  last = performance.now()
  raf = requestAnimationFrame(advance)
}

function follow(event: PointerEvent) {
  const surface = frame.value
  if (!surface || !event.isPrimary || reducedMotion.matches) return
  // Measure the stationary hit area. Measuring the tilted face causes edge jitter.
  const bounds = surface.getBoundingClientRect()
  const x = Math.min(1, Math.max(0, (event.clientX - bounds.left) / bounds.width))
  const y = Math.min(1, Math.max(0, (event.clientY - bounds.top) / bounds.height))
  surface.style.setProperty('--shine-x', (x * 100).toFixed(1) + '%')
  surface.style.setProperty('--shine-y', (y * 100).toFixed(1) + '%')
  surface.dataset.lit = ''
  targetPitch = (0.5 - y) * 12
  targetYaw = (x - 0.5) * 15
  startSpring()
}

function release(event?: PointerEvent) {
  if (event && !event.isPrimary) return
  if (frame.value) delete frame.value.dataset.lit
  targetPitch = targetYaw = 0
  if (!reducedMotion.matches && (raf || pitch || yaw)) startSpring()
}

function reset() {
  cancelAnimationFrame(raf)
  raf = pitch = yaw = pitchSpeed = yawSpeed = targetPitch = targetYaw = 0
  if (frame.value) delete frame.value.dataset.lit
  paint()
}

onMounted(() => {
  reducedMotion.addEventListener('change', reset)
  window.addEventListener('blur', reset)
  document.addEventListener('visibilitychange', reset)
})
onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  reducedMotion.removeEventListener('change', reset)
  window.removeEventListener('blur', reset)
  document.removeEventListener('visibilitychange', reset)
})
</script>

<template>
  <div ref="frame" class="studio-frame" @pointerdown="follow" @pointermove="follow"
    @pointerleave="release" @pointerup="release" @pointercancel="release" @lostpointercapture="release">
    <figure class="studio">
      <span class="flow-rim studio-rim" aria-hidden="true" />
      <div class="room-id" aria-hidden="true">A201</div>
      <div class="model-stage">
        <img
          src="/a201-room.webp"
          draggable="false"
          width="1200"
          height="880"
          alt="A201 智能制造实验室的剖视模型，可见两排工作站和靠墙的加工设备"
        />
      </div>
      <figcaption>
        <strong>智能制造实验室</strong>
        <span><MapPin aria-hidden="true" />工程训练中心 · A201</span>
      </figcaption>
    </figure>
  </div>
</template>

<style scoped>
.studio-frame {
  position: relative;
  isolation: isolate;
  display: grid;
  min-width: 0;
  perspective: 1100px;
  touch-action: pan-y pinch-zoom;
  border-radius: 19px;
}
.studio-frame::before {
  content: '';
  position: absolute;
  inset: auto 11% -9px;
  height: 16%;
  border-radius: 50%;
  background: linear-gradient(90deg, #5853a3, #5c86cd 56%, #d6a15e);
  opacity: .42;
  filter: blur(15px);
  pointer-events: none;
}
.studio {
  isolation: isolate;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  position: relative;
  overflow: hidden;
  margin: 0;
  padding: clamp(24px, 2.8vw, 42px);
  border-radius: inherit;
  user-select: none;
  color: #fff9ed;
  background-color: #252e61;
  background-image:
    linear-gradient(#f0efff16 1px, transparent 1px),
    linear-gradient(90deg, #f0efff16 1px, transparent 1px),
    radial-gradient(ellipse at 48% 46%, #54649b, #2e3c71 70%, #222947);
  background-size: 32px 32px, 32px 32px, auto;
}
.room-id {
  align-self: start;
  font: 500 clamp(28px, 3.2vw, 46px)/1 var(--font-mono);
  letter-spacing: -.055em;
  color: #ffd99b;
}
.model-stage { min-height: 210px; position: relative; }
.model-stage img {
  display: block;
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
  pointer-events: none;
  transform: translateY(4%);
  filter: drop-shadow(0 14px 10px #15162988);
}
figcaption {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px 14px;
  border-top: 1px solid #d0d2ee72;
  padding-top: 18px;
}
figcaption strong { font-size: clamp(17px, 1.45vw, 22px); font-weight: 600; }
figcaption span { display: inline-flex; align-items: center; gap: 5px; color: #eceafa; font-size: 12px; }
figcaption svg { width: 15px; height: 15px; }
.room-id, figcaption { position: relative; z-index: 2; }
.studio-rim {
  --rim-gradient: conic-gradient(from 30deg, #8395ca, #e8f1ff 18%, #91a6ee 28%, #6167ab 45%,
    #f3c982 63%, #fff1c7 68%, #9995ce 80%, #8395ca);
}
@media (prefers-reduced-motion: no-preference) {
  .studio { transform: rotateX(var(--studio-pitch, 0deg)) rotateY(var(--studio-yaw, 0deg)); }
  .studio::after {
    content: '';
    position: absolute;
    z-index: 1;
    inset: 0;
    border-radius: inherit;
    pointer-events: none;
    background: radial-gradient(ellipse 47% 66% at var(--shine-x, 50%) var(--shine-y, 50%),
      #fff3cd55, #c7d6ff26 43%, transparent 88%);
    opacity: 0;
    transition: opacity 350ms ease-out;
  }
  .studio-frame[data-lit] .studio::after { opacity: 1; transition-duration: 110ms; }
  .studio-frame::before { animation: studio-breathe 5.2s ease-in-out infinite alternate; }
}
@keyframes studio-breathe {
  from { filter: blur(13px); opacity: .30; transform: scaleX(.90); }
  to { filter: blur(21px); opacity: .58; transform: scaleX(1.04); }
}
@media (max-width: 760px) {
  .studio-frame { border-radius: 13px; }
  .studio { padding: 18px 20px; }
  .model-stage { height: clamp(150px, 38vw, 200px); min-height: 0; }
  .room-id { font-size: 24px; }
  figcaption { padding-top: 10px; }
}
@media (forced-colors: active) {
  .studio { border: 1px solid CanvasText; }
  .studio::after, .studio-frame::before { display: none; }
}
</style>
