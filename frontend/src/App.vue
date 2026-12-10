<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref } from 'vue'
import ToastHost from '@/components/common/ToastHost.vue'
const cursorLight = ref<HTMLSpanElement>()
let litEntity: Element | null = null

function hideLight() {
  if (litEntity && cursorLight.value) cursorLight.value.hidden = true
  litEntity = null
}

function followPointer(event: PointerEvent) {
  const light = cursorLight.value
  if (!light || event.pointerType !== 'mouse' || !(event.target instanceof Element)) return hideLight()
  let entity = event.target.closest('.entity-glass')
  // The scene hint lets clicks and drags pass through to the canvas.
  if (!entity && event.target.closest('.scene-canvas')) {
    const hint = event.target.closest('.scene-host')?.querySelector('.scene-hint')
    const box = hint?.getBoundingClientRect()
    if (hint && box && event.clientX >= box.left && event.clientX < box.right &&
        event.clientY >= box.top && event.clientY < box.bottom) entity = hint
  }
  if (!entity) return hideLight()
  if (entity !== litEntity) {
    litEntity = entity
    const hue = getComputedStyle(entity).getPropertyValue('--entity-light').trim()
    light.style.setProperty('--light-color', hue || '#ffd34c')
    light.hidden = false
  }
  light.style.transform = `translate3d(${event.clientX}px, ${event.clientY}px, 0)`
}
onMounted(() => {
  document.addEventListener('pointermove', followPointer, { capture: true, passive: true })
  document.documentElement.addEventListener('pointerleave', hideLight)
  document.addEventListener('scroll', hideLight, true)
})
onBeforeUnmount(() => {
  document.removeEventListener('pointermove', followPointer, true)
  document.documentElement.removeEventListener('pointerleave', hideLight)
  document.removeEventListener('scroll', hideLight, true)
})
</script>

<template>
  <svg width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">
    <defs>
      <filter id="glass-rim-optics" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB">
        <feTurbulence type="fractalNoise" baseFrequency=".013 .021" numOctaves="1" seed="4" result="curvature" />
        <feDisplacementMap in="SourceGraphic" in2="curvature" scale="5" xChannelSelector="R" yChannelSelector="G" />
      </filter>
      <!-- Standard lens from rdev/liquid-glass-react, adapted for shared Vue cards.
           The displacement map and its license are in public/third-party/liquid-glass. -->
      <filter id="card-optics" x="0%" y="0%" width="100%" height="100%" color-interpolation-filters="sRGB">
        <feImage href="/third-party/liquid-glass/standard.jpg" width="100%" height="100%" preserveAspectRatio="none" result="map" />
        <feDisplacementMap in="SourceGraphic" in2="map" scale="-20" xChannelSelector="R" yChannelSelector="B" result="redLens" />
        <feDisplacementMap in="SourceGraphic" in2="map" scale="-22" xChannelSelector="R" yChannelSelector="B" result="greenLens" />
        <feDisplacementMap in="SourceGraphic" in2="map" scale="-24" xChannelSelector="R" yChannelSelector="B" result="blueLens" />
        <feColorMatrix in="redLens" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="red" />
        <feColorMatrix in="greenLens" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="green" />
        <feColorMatrix in="blueLens" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="blue" />
        <feBlend in="red" in2="green" mode="screen" result="rg" />
        <feBlend in="rg" in2="blue" mode="screen" />
      </filter>
    </defs>
  </svg>
  <RouterView />
  <ToastHost />
  <span ref="cursorLight" class="entity-cursor-light" aria-hidden="true" hidden />
</template>
