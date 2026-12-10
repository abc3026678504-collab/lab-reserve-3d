import { readableError } from '@/services/http'
import { ref, shallowRef, watch, type Ref } from 'vue'
import type { Page } from '@/services/http'

export function usePage<T>(load: (page: number) => Promise<Page<T>>, filters: Ref<unknown>[] = []) {
  const page = ref(1),
    total = ref(0),
    pages = ref(0),
    loading = ref(true),
    error = ref('')
  const records = shallowRef<T[]>([])
  let version = 0
  async function refresh() {
    const request = ++version
    loading.value = true
    error.value = ''
    try {
      const result = await load(page.value)
      if (request !== version) return
      if (page.value > Math.max(1, result.pages)) {
        page.value = Math.max(1, result.pages)
        return
      }
      records.value = result.records
      total.value = result.total
      pages.value = result.pages
    } catch (e) {
      if (request === version) {
        records.value = []
        total.value = 0
        pages.value = 0
        error.value = readableError(e)
      }
    } finally {
      if (request === version) loading.value = false
    }
  }
  watch(page, refresh, { immediate: true })
  watch(filters, () => {
    if (page.value === 1) void refresh()
    else page.value = 1
  })
  return { records, page, total, pages, loading, error, refresh }
}
