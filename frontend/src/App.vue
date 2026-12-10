<script setup lang="ts">
import ToastHost from '@/components/common/ToastHost.vue'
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
</template>
