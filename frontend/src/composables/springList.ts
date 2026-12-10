import type { ObjectDirective } from 'vue'

// Only newly mounted items enter. Selecting a row or refreshing its data keeps it still.
function staggerNewItems(list: HTMLElement) {
  list.dataset.springList = ''
  const entering = Array.from(list.children).filter((item): item is HTMLElement =>
    item instanceof HTMLElement && !item.style.getPropertyValue('--entry-delay'),
  )
  const step = Math.min(38, 228 / Math.max(1, entering.length - 1))
  entering.forEach((item, index) => item.style.setProperty('--entry-delay', `${Math.round(index * step)}ms`))
}

export const springList: ObjectDirective<HTMLElement> = {
  mounted: staggerNewItems,
  updated: staggerNewItems,
}
