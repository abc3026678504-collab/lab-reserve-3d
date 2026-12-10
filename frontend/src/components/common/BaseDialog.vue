<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { X } from '@lucide/vue'

/**
 * 通用弹窗：Esc 关闭、打开时聚焦弹窗、关闭后焦点回到触发元素、Tab 焦点限制在弹窗内。
 */
const props = withDefaults(
  defineProps<{ open: boolean; title: string; subtitle?: string; width?: number }>(),
  { width: 880 },
)
const emit = defineEmits<{ close: [] }>()

const dialogRef = ref<HTMLElement | null>(null)
let lastFocused: HTMLElement | null = null

function focusables(): HTMLElement[] {
  if (!dialogRef.value) return []
  return Array.from(
    dialogRef.value.querySelectorAll<HTMLElement>(
      'button:not([disabled], [hidden]), sakuga-button:not([disabled]), [href], input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])',
    ),
  )
}

function onKeydown(e: KeyboardEvent) {
  if (!props.open) return
  if (e.key === 'Escape') {
    e.preventDefault()
    emit('close')
  } else if (e.key === 'Tab') {
    const items = focusables()
    if (!items.length) return
    const first = items[0]
    const last = items[items.length - 1]
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault()
      last.focus()
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault()
      first.focus()
    }
  }
}

watch(
  () => props.open,
  async (open) => {
    if (open) {
      lastFocused = document.activeElement as HTMLElement | null
      document.addEventListener('keydown', onKeydown)
      document.body.style.overflow = 'hidden'
      await nextTick()
      dialogRef.value?.focus()
    } else {
      document.removeEventListener('keydown', onKeydown)
      document.body.style.overflow = ''
      lastFocused?.focus?.()
    }
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<template>
  <Teleport to="body">
    <Transition name="dialog">
      <div v-if="open" class="overlay" @mousedown.self="emit('close')">
        <div
          ref="dialogRef"
          class="dialog" data-glass="sheet"
          role="dialog"
          aria-modal="true"
          :aria-label="title"
          tabindex="-1"
          :style="{ width: `min(${width}px, calc(100vw - 48px))` }"
        >
          <header class="dialog__header">
            <div>
              <h2 class="dialog__title">{{ title }}</h2>
              <p v-if="subtitle" class="dialog__subtitle">{{ subtitle }}</p>
            </div>
            <button class="btn btn--ghost btn--icon" type="button" aria-label="关闭" @click="emit('close')">
              <X />
            </button>
          </header>
          <div class="dialog__body"><slot /></div>
          <footer v-if="$slots.footer" class="dialog__footer"><slot name="footer" /></footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: var(--z-modal);
  display: grid;
  place-items: center;
  padding: 24px;
  background: rgba(30, 34, 37, 0.38);
  backdrop-filter: blur(2px);
}
.dialog {
  display: flex;
  flex-direction: column;
  max-height: calc(100vh - 48px);
  border-radius: var(--r-lg);
  background: var(--c-surface);
  box-shadow: var(--shadow-2);
  outline: none;
  overflow: hidden;
}
.dialog__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 20px 14px 24px;
  border-bottom: 1px solid var(--c-border);
}
.dialog__title {
  font-size: var(--fs-lg);
}
.dialog__subtitle {
  margin-top: 2px;
  font-size: var(--fs-sm);
  color: var(--c-text-3);
}
.dialog__body {
  flex: 1;
  min-height: 0;
  overflow: auto;
}
.dialog__footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  padding: 14px 24px;
  border-top: 1px solid var(--c-border);
  background: var(--c-surface-2);
}
.dialog-enter-active,
.dialog-leave-active {
  transition: opacity var(--dur) var(--ease);
}
.dialog-enter-active .dialog,
.dialog-leave-active .dialog {
  transition: transform var(--dur) var(--ease);
}
.dialog-enter-from,
.dialog-leave-to {
  opacity: 0;
}
.dialog-enter-from .dialog,
.dialog-leave-to .dialog {
  transform: translateY(8px) scale(0.99);
}
.overlay{background:rgba(24,45,42,.29);backdrop-filter:blur(3px)}.dialog[data-glass]{--glass-fill:rgba(249,255,252,.82);border-radius:22px}.dialog__footer{background:rgba(255,255,255,.52)}@media(prefers-reduced-transparency:reduce),(prefers-contrast:more){.overlay{backdrop-filter:none}.dialog__footer{background:var(--c-surface)}}
</style>
