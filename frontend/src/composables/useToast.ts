import { ref } from 'vue'

export type ToastKind = 'info' | 'warning' | 'success'

export interface FeedbackPoint { x: number; y: number }

// Capture before awaiting the request, while the button is still on screen.
export function feedbackPoint(event: Event): FeedbackPoint | undefined {
  if (event instanceof MouseEvent && event.detail > 0) return { x: event.clientX, y: event.clientY }
  const control = event instanceof SubmitEvent ? event.submitter : event.currentTarget
  if (!(control instanceof Element)) return
  const box = control.getBoundingClientRect()
  return { x: box.left + box.width / 2, y: box.top + box.height / 2 }
}

export interface ToastItem {
  id: number
  kind: ToastKind
  title: string
  message?: string
  origin?: FeedbackPoint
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
