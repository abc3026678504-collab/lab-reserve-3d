<script setup lang="ts">
/** 品牌标识：几何烧瓶轮廓，原创 SVG */
withDefaults(defineProps<{ size?: number }>(), { size: 30 })
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 32 32" aria-hidden="true" class="brand-mark">
    <rect width="32" height="32" rx="8" fill="var(--c-primary)" />
    <path d="M13 8h6M14 8v5.5L9 22.6A1.6 1.6 0 0 0 10.4 25h11.2a1.6 1.6 0 0 0 1.4-2.4L18 13.5V8" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" />
    <path d="M11.6 20h8.8" stroke="#F2C46D" stroke-width="1.9" stroke-linecap="round" />
  </svg>
</template>
