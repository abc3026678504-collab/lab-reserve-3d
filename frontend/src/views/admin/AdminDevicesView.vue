<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Boxes, MapPin, Search, SearchX, Wrench } from '@lucide/vue'
import type { Device, DeviceStatus, Laboratory } from '@/types/domain'
import { displayNote, DEVICE_STATUS } from '@/constants/status'
import { listLaboratories } from '@/services'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { api, params, type Page } from '@/services/http'
import { usePage } from '@/composables/usePage'
import PageControls from '@/components/common/PageControls.vue'
import HandlingDialog from '@/components/common/HandlingDialog.vue'
import DeviceDialog from '@/components/lab/DeviceDialog.vue'

const router = useRouter()
const action = ref(''),
  target = ref(''),
  edit = ref<null | '新增' | '编辑' | '删除'>(null)
function openAction(next: string, id: string) {
  action.value = next
  target.value = id
}

const laboratories = ref<Laboratory[]>([])

const labFilter = ref<string>('ALL')
const statusFilter = ref<'ALL' | DeviceStatus>('ALL')
const query = ref('')
const selectedId = ref<string | null>(null)

const labMap = computed(() => new Map(laboratories.value.map((l) => [l.id, l])))

const {
  records: filtered,
  page,
  pages,
  total,
  refresh,
  loading,
  error,
} = usePage(
  (n) =>
    api<Page<Device>>(
      '/admin/devices?' +
        params({
          page: n,
          size: 8,
          laboratoryId: labFilter.value === 'ALL' ? '' : labFilter.value,
          status: statusFilter.value === 'ALL' ? '' : statusFilter.value,
          keyword: query.value,
        }),
    ),
  [labFilter, statusFilter, query],
)
const selected = computed(
  () => filtered.value.find((d) => d.id === selectedId.value) ?? filtered.value[0] ?? null,
)

onMounted(async () => {
  laboratories.value = await listLaboratories()
})
</script>

<template>
  <div class="split-page">
    <DeviceDialog :mode="edit" :device="selected" :labs="laboratories" @close="edit=null" @saved="refresh"/>
    <HandlingDialog :action="action" :id="target" @close="action=''" @saved="refresh"/>
    <section class="panel list-panel">
      <div class="toolbar"><button class="btn btn--primary" @click="edit='新增'">新增设备</button>
        <select v-model="labFilter" class="select" style="width: 190px" aria-label="按实验室筛选">
          <option value="ALL">全部实验室</option>
          <option v-for="l in laboratories" :key="l.id" :value="l.id">
            {{ l.name }} {{ l.room }}
          </option>
        </select>

        <div class="segmented" v-glide-tabs="statusFilter" role="tablist" aria-label="按设备状态筛选">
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

      <div v-if="error" class="panel__body" role="alert">{{ error }} <button class="btn" @click="refresh">重新加载设备</button></div>
      <div v-else-if="loading" class="loading-box" aria-busy="true">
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
              <th>设备状态</th>
            </tr>
          </thead>
          <tbody v-spring-list>
            <tr
              v-for="dev in filtered"
              :key="dev.id"
              class="entity-glass"
              tabindex="0"
              :aria-selected="selected?.id === dev.id"
              :class="{ 'is-selected': selected?.id === dev.id }"
              @click="selectedId = dev.id"
              @keydown.enter.self.prevent="selectedId = dev.id"
              @keydown.space.self.prevent="selectedId = dev.id"
            >
              <td class="mono">{{ dev.code }}</td>
              <td>
                <div class="cell-main device-name">
                  {{ dev.name }}
                  <span v-if="dev.stored" class="storage-tag">已收纳</span>
                </div>
                <div class="cell-sub">{{ dev.model }}</div>
              </td>
              <td>{{ labMap.get(dev.laboratoryId)?.room ?? dev.laboratoryId }}</td>
              <td>{{ dev.category }}</td>
              <td><StatusBadge :view="DEVICE_STATUS[dev.status]" /></td>
            </tr>
          </tbody>
        </table>
      </div>
      <PageControls :page="page" :pages="pages" :total="total" @change="page=$event"/>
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

          <div v-if="selected.statusNote" class="note-box entity-glass entity-accent tone-warning">
            <strong>状态说明</strong>
            <p>{{ displayNote(selected.statusNote) }}</p>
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
            <button class="btn" @click="edit='编辑'">编辑设备</button>
            <button v-if="selected.status!=='DISABLED'" class="btn" @click="openAction('disable',selected.id)">停用设备</button>
            <button class="btn btn--danger" @click="edit='删除'">删除设备</button>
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
              @click="openAction(selected.status === 'AVAILABLE' ? 'maintenance' : 'available', selected.id)"
            >
              <Wrench aria-hidden="true" />
              {{ selected.status === 'AVAILABLE' ? '设为维护中' : '恢复可用' }}
            </button>
          </div>
        </div>
      </template>
    </aside>
  </div>
</template>

<style scoped>
.device-name {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.4rem;
}
.storage-tag {
  border: 1px solid var(--c-border);
  border-radius: var(--r-sm);
  padding: 0 0.35rem;
  color: var(--c-text-2);
  font-size: var(--fs-xs);
  font-weight: 500;
  white-space: nowrap;
}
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
