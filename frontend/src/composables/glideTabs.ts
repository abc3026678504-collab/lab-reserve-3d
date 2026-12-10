import type { Directive } from 'vue'

const observers = new WeakMap<HTMLElement, ResizeObserver>()

// MicroKit's moving pill, with a vertical offset for wrapped laboratory tabs.
function place(track: HTMLElement) {
  const tab = track.querySelector<HTMLElement>('[role="tab"][aria-selected="true"]')
  if (!tab) {
    delete track.dataset.glide
    return
  }
  track.style.setProperty('--pill-x', tab.offsetLeft + 'px')
  track.style.setProperty('--pill-y', tab.offsetTop + 'px')
  track.style.setProperty('--pill-width', tab.offsetWidth + 'px')
  track.style.setProperty('--pill-height', tab.offsetHeight + 'px')
  track.dataset.glide = ''
}

export const glideTabs: Directive<HTMLElement> = {
  mounted(track) {
    place(track)
    const observer = new ResizeObserver(() => place(track))
    observer.observe(track)
    observers.set(track, observer)
  },
  updated(track, { value, oldValue }) {
    if (value !== oldValue || !track.hasAttribute('data-glide')) place(track)
  },
  unmounted(track) {
    observers.get(track)?.disconnect()
    observers.delete(track)
  },
}
