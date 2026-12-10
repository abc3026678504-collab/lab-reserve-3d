<script setup lang="ts">
import { Info, X } from '@lucide/vue'
import { useToast } from '@/composables/useToast'
import SuccessFeedback from './SuccessFeedback.vue'

const { toasts, dismiss } = useToast()
</script>

<template>
  <div class="toast-host" aria-live="polite" aria-atomic="false">
    <TransitionGroup name="toast">
      <div v-for="t in toasts" :key="t.id" class="toast entity-glass entity-accent" :class="`toast--${t.kind}`" role="status">
        <span class="toast__icon">
          <SuccessFeedback v-if="t.kind === 'success'" :origin="t.origin" />
          <Info v-else />
        </span>
        <div class="toast__body">
          <p class="toast__title">{{ t.title }}</p>
          <p v-if="t.message" class="toast__msg">{{ t.message }}</p>
        </div>
        <button class="toast__close" type="button" aria-label="关闭提示" @click="dismiss(t.id)">
          <X />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-host {
  position: fixed;
  right: min(24px, 4vw);
  bottom: 24px;
  z-index: var(--z-toast);
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: min(360px, calc(100% - 32px));
  pointer-events: none;
}
.toast {
  --entity-band-width: var(--r-md);
  display: flex;
  gap: 12px;
  align-items: flex-start;
  padding: 12px 12px 12px calc(var(--entity-band-width) + 8px);
  border: 1px solid var(--c-border);
  border-radius: var(--r-md);
  background: var(--c-surface);
  box-shadow: var(--shadow-2);
  pointer-events: auto;
}
.toast--info {
  --entity-edge: var(--c-primary);
}
.toast--warning {
  --entity-edge: var(--tone-amber);
  --entity-tint: #e5b25d;
}
.toast__icon {
  display: grid;
  place-items: center;
  flex: none;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: var(--c-primary-soft);
  color: var(--c-primary);
}
.toast--warning .toast__icon {
  background: var(--tone-amber-bg);
  color: var(--tone-amber);
}
.toast--success { --entity-edge: var(--tone-teal); --entity-tint: #91d3b4; }
.toast--success .toast__icon {
  background: #17695d;
  color: white;
}
.toast__icon svg {
  width: 16px;
  height: 16px;
}
.toast__body {
  flex: 1;
  min-width: 0;
}
.toast__title {
  font-size: var(--fs-sm);
  font-weight: var(--fw-semibold);
}
.toast__msg {
  margin-top: 2px;
  font-size: var(--fs-sm);
  color: var(--c-text-2);
}
.toast__close {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border: 1px solid var(--control-edge);
  border-radius: 6px;
  background: #f8faf8;
  color: var(--c-text-3);
}
.toast__close:hover {
  background: var(--c-surface-3);
  color: var(--c-text);
}
.toast__close svg {
  width: 14px;
  height: 14px;
}
.toast-enter-active,
.toast-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
</style>
