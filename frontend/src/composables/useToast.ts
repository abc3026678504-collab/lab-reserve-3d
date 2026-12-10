import { ref } from 'vue'

export type ToastKind = 'info' | 'warning' | 'success'

export interface FeedbackPoint {
  control: HTMLElement
  x: number
  y: number
  width: number
  height: number
  label: string
  sparkX: number
  sparkY: number
}

const submitClicks = new WeakMap<HTMLFormElement, MouseEvent>()
export function captureSubmitClick(event: MouseEvent) {
  if (event.currentTarget instanceof HTMLFormElement) submitClicks.set(event.currentTarget, event)
}

// Capture before awaiting the request, while the button is still on screen.
export function feedbackPoint(event: Event): FeedbackPoint | undefined {
  let control = event.currentTarget
  let click = event instanceof MouseEvent ? event : undefined
  if (event instanceof SubmitEvent && event.target instanceof HTMLFormElement) {
    const form = event.target
    control = event.submitter instanceof HTMLElement && !event.submitter.hidden
      ? event.submitter : form.querySelector('sakuga-button[type="submit"], button[type="submit"]:not([hidden])')
    click = submitClicks.get(form)
    submitClicks.delete(form)
  }
  if (!(control instanceof HTMLElement)) return
  const box = control.getBoundingClientRect()
  const pointer = click && click.detail > 0 && click.target instanceof Node && control.contains(click.target) ? click : undefined
  return {
    control, x: box.left, y: box.top, width: box.width, height: box.height,
    label: control.textContent?.trim() ?? '',
    sparkX: pointer?.clientX ?? box.left + box.width / 2,
    sparkY: pointer?.clientY ?? box.top + box.height / 2,
  }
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
