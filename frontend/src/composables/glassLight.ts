import type { ObjectDirective } from 'vue'

// Use the pointer only to light the glass. Keyboard focus and actions stay native.
function lightAt(event: PointerEvent) {
  if (event.pointerType !== 'mouse' || !matchMedia('(prefers-reduced-motion: no-preference)').matches) return
  const el = event.currentTarget as HTMLElement
  const rect = el.getBoundingClientRect()
  el.style.setProperty('--glass-x', `${100 * (event.clientX - rect.left) / rect.width}%`)
  el.style.setProperty('--glass-y', `${100 * (event.clientY - rect.top) / rect.height}%`)
}
function resetLight(event: PointerEvent) {
  const el = event.currentTarget as HTMLElement
  el.style.removeProperty('--glass-x')
  el.style.removeProperty('--glass-y')
}
export const glassLight: ObjectDirective<HTMLElement> = {
  mounted(el) {
    el.addEventListener('pointermove', lightAt)
    el.addEventListener('pointerleave', resetLight)
  },
  unmounted(el) {
    el.removeEventListener('pointermove', lightAt)
    el.removeEventListener('pointerleave', resetLight)
  },
}
