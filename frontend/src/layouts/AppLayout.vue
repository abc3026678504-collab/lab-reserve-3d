<script setup lang="ts">
import { ref } from 'vue'
import AppSidebar from './AppSidebar.vue'
import AppTopbar from './AppTopbar.vue'

const cursorLight = ref<HTMLSpanElement>()
function followPointer(event: PointerEvent) {
  const light = cursorLight.value
  if (!light) return
  const onEntity = event.pointerType === 'mouse'
    && event.target instanceof Element
    && event.target.closest('.entity-glass')
  if (!onEntity) {
    if (!light.hidden) light.hidden = true
    return
  }
  light.style.transform = `translate3d(${event.clientX}px, ${event.clientY}px, 0)`
  if (light.hidden) light.hidden = false
}
</script>

<template>
  <div class="shell">
    <AppSidebar class="shell__sidebar" />
    <div class="shell__main">
      <AppTopbar />
      <main id="main" class="shell__content" @pointermove.passive="followPointer">
        <RouterView v-slot="{ Component, route }">
          <Transition name="fade" mode="out-in">
            <component :is="Component" :key="route.path" />
          </Transition>
        </RouterView>
      </main>
    </div>
  </div>
  <span ref="cursorLight" class="entity-cursor-light" aria-hidden="true" hidden />
</template>

<style scoped>
.entity-cursor-light {
  display: none;
}
@media (any-hover: hover) and (any-pointer: fine) and (prefers-reduced-motion: no-preference) {
  body:has(.entity-glass:hover) .entity-cursor-light:not([hidden]) {
    display: block;
    position: fixed;
    left: -46px;
    top: -46px;
    width: 92px;
    height: 92px;
    z-index: 5;
    pointer-events: none;
    border-radius: 50%;
    background: radial-gradient(circle closest-side, rgb(255 211 76 / 43%), rgb(255 211 76 / 26%) 32%, rgb(255 209 75 / 10%) 62%, transparent);
  }
}
@media (prefers-reduced-transparency: reduce), (prefers-contrast: more), (forced-colors: active) {
  .entity-cursor-light {
    visibility: hidden;
  }
}

.shell {
  display: grid;
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
  min-height: 100vh;
}
.shell__sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
}
.shell__main {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.shell__content {
  flex: 1;
  min-width: 0;
  padding: 20px 24px 28px;
}
@media (max-width: 1399px) {
  .shell__content {
    padding: 16px 20px 24px;
  }
}
@media(max-width:900px){.shell{grid-template-columns:54px minmax(0,1fr)}.shell__content{padding:12px}}
</style>
