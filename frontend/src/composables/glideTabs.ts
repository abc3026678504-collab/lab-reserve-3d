import type { Directive } from 'vue'

const observers = new WeakMap<HTMLElement, ResizeObserver>()

function updateHover(track: HTMLElement, tab?: HTMLElement | null) {
  if (!tab) {
    delete track.dataset.pillHover
    return
  }
  track.style.setProperty('--hover-x', tab.offsetLeft + 'px')
  track.style.setProperty('--hover-y', tab.offsetTop + 'px')
  track.style.setProperty('--hover-width', tab.offsetWidth + 'px')
  track.style.setProperty('--hover-height', tab.offsetHeight + 'px')
  track.dataset.pillHover = ''
}

function hover(event: Event) {
  const track = event.currentTarget as HTMLElement
  const target = event.target instanceof Element ? event.target.closest<HTMLElement>('[role="tab"]') : null
  updateHover(track, target)
}

function leave(event: Event) {
  const track = event.currentTarget as HTMLElement
  updateHover(track, track.querySelector<HTMLElement>('[role="tab"]:focus-visible'))
}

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
    track.addEventListener('pointerover', hover)
    track.addEventListener('focusin', hover)
    track.addEventListener('pointerleave', leave)
    track.addEventListener('focusout', leave)
    const observer = new ResizeObserver(() => {
      place(track)
      updateHover(track, track.querySelector<HTMLElement>('[role="tab"]:hover, [role="tab"]:focus-visible'))
    })
    observer.observe(track)
    observers.set(track, observer)
  },
  updated(track, { value, oldValue }) {
    if (value !== oldValue || !track.hasAttribute('data-glide')) place(track)
  },
  unmounted(track) {
    track.removeEventListener('pointerover', hover)
    track.removeEventListener('focusin', hover)
    track.removeEventListener('pointerleave', leave)
    track.removeEventListener('focusout', leave)
    observers.get(track)?.disconnect()
    observers.delete(track)
  },
}
