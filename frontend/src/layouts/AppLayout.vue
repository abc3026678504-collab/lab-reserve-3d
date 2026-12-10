<script setup lang="ts">
import AppSidebar from './AppSidebar.vue'
import AppTopbar from './AppTopbar.vue'

</script>

<template>
  <div class="shell">
    <AppSidebar class="shell__sidebar" />
    <div class="shell__main">
      <AppTopbar />
      <main id="main" class="shell__content">
        <RouterView v-slot="{ Component, route }">
          <Transition name="fade" mode="out-in">
            <component :is="Component" :key="route.path" />
          </Transition>
        </RouterView>
      </main>
    </div>
  </div>
</template>

<style scoped>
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
