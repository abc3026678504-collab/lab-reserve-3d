import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

export function useWorkflowTabs<T extends string>(tabs: readonly { key: T }[], defaultTab: T) {
  const route = useRoute()
  const router = useRouter()
  const query = ref('')
  watch(() => route.query.record, (record) => {
    query.value = typeof record === 'string' ? record : ''
  }, { immediate: true })

  const tab = computed({
    get() {
      const key = route.query.filter ?? (route.query.record ? 'ALL' : defaultTab)
      return tabs.find((item) => item.key === key)?.key ?? defaultTab
    },
    set(filter: T) {
      void router.replace({ path: route.path, query: { ...route.query, filter }, hash: route.hash })
    },
  })
  return { tab, query }
}
