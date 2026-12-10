import { ref } from 'vue'

export type ToastKind = 'info' | 'warning'

export interface ToastItem {
  id: number
  kind: ToastKind
  title: string
  message?: string
}

const toasts = ref<ToastItem[]>([])
let seed = 0

export function useToast() {
  function dismiss(id: number) {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }
  function show(toast: Omit<ToastItem, 'id'>, duration = 4200) {
    const id = ++seed
    toasts.value = [...toasts.value.slice(-2), { ...toast, id }]
    window.setTimeout(() => dismiss(id), duration)
    return id
  }
  return {
    toasts,
    show,
    dismiss,
  }
}
