<script setup lang="ts">
import type { Component } from 'vue'

withDefaults(
  defineProps<{ icon: Component; title: string; description?: string; compact?: boolean }>(),
  { compact: false },
)
</script>

<template>
  <div class="empty" :class="{ 'empty--compact': compact }" role="status">
    <span class="empty__icon"><component :is="icon" aria-hidden="true" /></span>
    <p class="empty__title">{{ title }}</p>
    <p v-if="description" class="empty__desc">{{ description }}</p>
    <div v-if="$slots.default" class="empty__actions"><slot /></div>
  </div>
</template>

<style scoped>
.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 48px 24px;
  text-align: center;
}
.empty--compact {
  padding: 28px 16px;
}
.empty__icon {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  margin-bottom: 6px;
  border: 1px dashed var(--c-border-strong);
  border-radius: 12px;
  background: var(--c-surface-2);
  color: var(--c-text-3);
}
.empty__icon svg {
  width: 20px;
  height: 20px;
}
.empty__title {
  font-size: var(--fs-md);
  font-weight: var(--fw-semibold);
}
.empty__desc {
  max-width: 320px;
  font-size: var(--fs-sm);
  color: var(--c-text-3);
}
.empty__actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}
</style>
