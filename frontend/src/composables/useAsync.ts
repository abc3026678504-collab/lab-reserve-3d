import {readableError} from '@/services/http'
import { ref, shallowRef } from 'vue'

/**
 * 统一的异步加载状态，配合服务层 Promise 使用。
 */
export function useAsync<T>(loader: () => Promise<T>) {
  const data = shallowRef<T | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  let token = 0

  async function run() {
    const current = ++token
    loading.value = true
    error.value = null
    try {
      const result = await loader()
      if (current === token) data.value = result
    } catch (e) {
      if (current === token) error.value = readableError(e)
    } finally {
      if (current === token) loading.value = false
    }
  }

  return { data, loading, error, run }
}
