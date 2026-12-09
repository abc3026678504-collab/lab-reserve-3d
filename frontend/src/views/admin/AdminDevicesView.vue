<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Boxes, MapPin, Search, SearchX, Wrench } from '@lucide/vue'
import type { Device, DeviceStatus, Laboratory } from '@/types/domain'
import { DEVICE_STATUS } from '@/constants/status'
import { listDevices, listLaboratories } from '@/services'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { useToast } from '@/composables/useToast'

const router = useRouter()
const toast = useToast()

const laboratories = ref<Laboratory[]>([])
const devices = ref<Device[]>([])
const loading = ref(true)

const labFilter = ref<string>('ALL')
const statusFilter = ref<'ALL' | DeviceStatus>('ALL')
const query = ref('')
const selectedId = ref<string | null>(null)

const labMap = computed(() => new Map(laboratories.value.map((l) => [l.id, l])))

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  return devices.value.filter((d) => {
    if (labFilter.value !== 'ALL' && d.laboratoryId !== labFilter.value) return false
    if (statusFilter.value !== 'ALL' && d.status !== statusFilter.value) return false
    if (!q) return true
    return (
      d.name.toLowerCase().includes(q) ||
      d.code.toLowerCase().includes(q) ||
      d.category.toLowerCase().includes(q) ||
      d.model.toLowerCase().includes(q)
    )
  })
})

const selected = computed(
  () => filtered.value.find((d) => d.id === selectedId.value) ?? filtered.value[0] ?? null,
)

onMounted(async () => {
  const [labs, devs] = await Promise.all([listLaboratories(), listDevices()])
  laboratories.value = labs
  devices.value = devs
  selectedId.value = devs[0]?.id ?? null
  loading.value = false
})

function demoDeviceAction(label: string, dev: Device) {
  toast.demo(`演示操作「${label}」（${dev.code}）：尚未连接后端，设备状态未发生变化。`)
}
</script>

<template>
  <div class="split-page">
    <section class="panel list-panel">
      <div class="toolbar">
        <select v-model="labFilter" class="select" style="width: 190px" aria-label="按实验室筛选">
          <option value="ALL">全部实验室（{{ devices.length }}）</option>
          <option v-for="l in laboratories" :key="l.id" :value="l.id">
            {{ l.name }} {{ l.room }}
          </option>
        </select>

        <div class="segmented" role="tablist" aria-label="按设备状态筛选">
          <button type="button" role="tab" class="segmented__item" :aria-selected="statusFilter === 'ALL'" @click="statusFilter = 'ALL'">
            全部
          </button>
          <button type="button" role="tab" class="segmented__item" :aria-selected="statusFilter === 'AVAILABLE'" @click="statusFilter = 'AVAILABLE'">
            正常
          </button>
          <button type="button" role="tab" class="segmented__item" :aria-selected="statusFilter === 'MAINTENANCE'" @click="statusFilter = 'MAINTENANCE'">
            维护中
          </button>
          <button type="button" role="tab" class="segmented__item" :aria-selected="statusFilter === 'DISABLED'" @click="statusFilter = 'DISABLED'">
            已停用
          </button>
        </div>

        <div class="toolbar__spacer"></div>

        <div class="search-input" style="width: 220px">
          <Search aria-hidden="true" />
          <input v-model="query" type="search" class="input" placeholder="搜索名称、编号或型号…" aria-label="搜索设备" />
        </div>
      </div>

      <div v-if="loading" class="loading-box" aria-busy="true">
        <div v-for="i in 6" :key="i" class="skeleton" style="height: 44px"></div>
      </div>

      <EmptyState
        v-else-if="filtered.length === 0"
        :icon="SearchX"
        title="没有匹配的设备"
        description="尝试调整实验室或状态筛选条件。"
      >
        <button type="button" class="btn" @click="labFilter = 'ALL'; statusFilter = 'ALL'; query = ''">
          重置筛选
        </button>
      </EmptyState>

      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>设备编号</th>
              <th>名称与型号</th>
              <th>实验室</th>
              <th>类型</th>
              <th>本体状态</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="dev in filtered"
              :key="dev.id"
              :class="{ 'is-selected': selected?.id === dev.id }"
              @click="selectedId = dev.id"
            >
              <td class="mono">{{ dev.code }}</td>
              <td>
                <div class="cell-main">{{ dev.name }}</div>
                <div class="cell-sub">{{ dev.model }}</div>
              </td>
              <td>{{ labMap.get(dev.laboratoryId)?.room ?? dev.laboratoryId }}</td>
              <td>{{ dev.category }}</td>
              <td><StatusBadge :view="DEVICE_STATUS[dev.status]" /></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <aside class="panel side-panel" aria-label="设备档案详情">
      <template v-if="selected">
        <div class="panel__header">
          <div class="panel__title">
            <Boxes aria-hidden="true" />
            <span>设备档案</span>
          </div>
          <span class="mono muted">{{ selected.code }}</span>
        </div>

        <div class="side-panel__body">
          <div class="side-top">
            <div>
              <h3>{{ selected.name }}</h3>
              <p class="side-sub">
                <MapPin aria-hidden="true" />
                {{ selected.locationLabel ?? labMap.get(selected.laboratoryId)?.name }}
              </p>
            </div>
            <StatusBadge :view="DEVICE_STATUS[selected.status]" />
          </div>

          <div v-if="selected.statusNote" class="note-box" data-glass="card" v-glass-light>
            <strong>状态说明</strong>
            <p>{{ selected.statusNote }}</p>
          </div>

          <dl class="kv">
            <dt>型号</dt>
            <dd>{{ selected.model }}</dd>
            <dt>类型</dt>
            <dd>{{ selected.category }}</dd>
            <template v-for="spec in selected.specifications" :key="spec.label">
              <dt>{{ spec.label }}</dt>
              <dd>{{ spec.value }}</dd>
            </template>
          </dl>

          <div class="side-actions">
            <button
              type="button"
              class="btn btn--primary btn--block"
              :disabled="selected.stored"
              @click="router.push({ path: '/lab', query: { labId: selected.laboratoryId, deviceId: selected.id } })"
            >
              {{ selected.stored ? '设备已收纳' : '在 3D 实验室中定位' }}
            </button>
            <button
              type="button"
              class="btn btn--block"
              @click="demoDeviceAction(selected.status === 'AVAILABLE' ? '转入维护状态' : '恢复可用状态', selected)"
            >
              <Wrench aria-hidden="true" />
              {{ selected.status === 'AVAILABLE' ? '设为维护中（演示）' : '恢复可用（演示）' }}
            </button>
          </div>
        </div>
      </template>
    </aside>
  </div>
</template>

<style scoped>
.split-page {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  gap: 16px;
  align-items: start;
}
.list-panel {
  overflow: hidden;
}
.loading-box {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.side-panel {
  position: sticky;
  top: calc(var(--topbar-h) + 20px);
}
.side-panel__body {
  padding: 16px 18px 18px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.side-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--c-border);
}
.side-top h3 {
  font-size: var(--fs-md);
}
.side-sub {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 4px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.side-sub svg {
  width: 13px;
  height: 13px;
}
.note-box {
  padding: 10px 12px;
  border: 1px solid var(--tone-amber-bd);
  border-radius: var(--r-sm);
  background: var(--tone-amber-bg);
  color: var(--tone-amber);
  font-size: var(--fs-xs);
}
.note-box strong {
  display: block;
  margin-bottom: 2px;
}
.side-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-top: 6px;
}
@media (max-width: 1180px) {
  .split-page {
    grid-template-columns: 1fr;
  }
  .side-panel {
    position: static;
  }
}
</style>
