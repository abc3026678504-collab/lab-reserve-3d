<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  Archive,
  CircleCheck,
  ClipboardList,
  Search,
  SearchX,
  TriangleExclamationPoint,
  Wrench,
} from '@lucide/vue'
import type { RepairStatus } from '@/types/domain'
import type { RepairRecord } from '@/types/view'
import { REPAIR_SEVERITY, REPAIR_STATUS } from '@/constants/status'
import { listRepairTickets, repairActionDemo } from '@/services'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { useToast } from '@/composables/useToast'

const toast = useToast()

const records = ref<RepairRecord[]>([])
const loading = ref(true)
const statusFilter = ref<'ALL' | RepairStatus>('ALL')
const query = ref('')
const selectedId = ref<string | null>(null)

const STATUS_TABS: { key: 'ALL' | RepairStatus; label: string }[] = [
  { key: 'ALL', label: '全部' },
  { key: 'OPEN', label: '待确认' },
  { key: 'IN_PROGRESS', label: '维修中' },
  { key: 'RESOLVED', label: '已修复' },
  { key: 'CLOSED', label: '已关闭' },
]

function countFor(key: 'ALL' | RepairStatus) {
  return key === 'ALL'
    ? records.value.length
    : records.value.filter((r) => r.ticket.status === key).length
}

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  return records.value.filter((r) => {
    if (statusFilter.value !== 'ALL' && r.ticket.status !== statusFilter.value) return false
    if (!q) return true
    return (
      r.device.name.toLowerCase().includes(q) ||
      r.device.code.toLowerCase().includes(q) ||
      (r.ticket.title ?? '').toLowerCase().includes(q) ||
      r.ticket.description.toLowerCase().includes(q) ||
      r.ticket.reporterName.toLowerCase().includes(q)
    )
  })
})

const selected = computed(
  () => filtered.value.find((r) => r.ticket.id === selectedId.value) ?? filtered.value[0] ?? null,
)

onMounted(async () => {
  records.value = await listRepairTickets()
  selectedId.value = records.value[0]?.ticket.id ?? null
  loading.value = false
})

async function handleAction(action: 'confirm' | 'resolve' | 'close', id: string) {
  const res = await repairActionDemo(action, id)
  toast.demo(res.message)
}
</script>

<template>
  <div class="split-page">
    <section class="panel list-panel">
      <div class="toolbar">
        <div class="segmented" role="tablist" aria-label="按工单状态筛选">
          <button
            v-for="t in STATUS_TABS"
            :key="t.key"
            type="button"
            role="tab"
            class="segmented__item"
            :aria-selected="statusFilter === t.key"
            @click="statusFilter = t.key"
          >
            {{ t.label }}
            <span class="segmented__count num">{{ countFor(t.key) }}</span>
          </button>
        </div>

        <div class="toolbar__spacer"></div>

        <div class="search-input" style="width: 220px">
          <Search aria-hidden="true" />
          <input v-model="query" type="search" class="input" placeholder="搜索设备、故障或报修人…" aria-label="搜索报修工单" />
        </div>
      </div>

      <div v-if="loading" class="loading-box" aria-busy="true">
        <div v-for="i in 5" :key="i" class="skeleton" style="height: 46px"></div>
      </div>

      <EmptyState
        v-else-if="filtered.length === 0"
        :icon="SearchX"
        title="没有匹配的报修工单"
        description="尝试切换状态或清空搜索关键词。"
      >
        <button type="button" class="btn" @click="statusFilter = 'ALL'; query = ''">查看全部</button>
      </EmptyState>

      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>工单与故障</th>
              <th>设备</th>
              <th>影响程度</th>
              <th>报修人 / 时间</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="item in filtered"
              :key="item.ticket.id"
              :class="{ 'is-selected': selected?.ticket.id === item.ticket.id }"
              @click="selectedId = item.ticket.id"
            >
              <td>
                <div class="cell-main">{{ item.ticket.title ?? '设备报修' }}</div>
                <div class="cell-sub mono">{{ item.ticket.id }}</div>
              </td>
              <td>
                <div class="cell-main">{{ item.device.name }}</div>
                <div class="cell-sub">{{ item.laboratory.room }} · <span class="mono">{{ item.device.code }}</span></div>
              </td>
              <td>
                <StatusBadge
                  v-if="item.ticket.severity"
                  :view="REPAIR_SEVERITY[item.ticket.severity]"
                  size="sm"
                  subtle
                />
              </td>
              <td>
                <div class="cell-main">{{ item.ticket.reporterName }}</div>
                <div class="cell-sub num">{{ item.ticket.createdAt }}</div>
              </td>
              <td><StatusBadge :view="REPAIR_STATUS[item.ticket.status]" /></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <aside class="panel side-panel" aria-label="工单详情">
      <template v-if="selected">
        <div class="panel__header">
          <div class="panel__title">
            <ClipboardList aria-hidden="true" />
            <span>工单详情</span>
          </div>
          <span class="mono muted">{{ selected.ticket.id }}</span>
        </div>

        <div class="side-panel__body">
          <div class="side-top">
            <div>
              <h3>{{ selected.ticket.title ?? selected.device.name }}</h3>
              <p class="side-sub">
                {{ selected.device.name }}（{{ selected.laboratory.room }}）
              </p>
            </div>
            <StatusBadge :view="REPAIR_STATUS[selected.ticket.status]" />
          </div>

          <div
            v-if="selected.ticket.affectedReservationIds?.length"
            class="warn-box" data-glass="card" v-glass-light
            role="note"
          >
            <TriangleExclamationPoint aria-hidden="true" />
            <div>
              <strong>存在受影响的已有预约</strong>
              <p>
                涉及预约编号：<span class="mono">{{ selected.ticket.affectedReservationIds.join('、') }}</span>。维修期间须明确记录处置原因，不得静默删除预约记录。
              </p>
            </div>
          </div>

          <dl class="kv">
            <dt>报修人</dt>
            <dd>{{ selected.ticket.reporterName }}</dd>
            <dt>影响程度</dt>
            <dd>
              <StatusBadge
                v-if="selected.ticket.severity"
                :view="REPAIR_SEVERITY[selected.ticket.severity]"
                size="sm"
              />
            </dd>
            <dt>提交时间</dt>
            <dd class="num">{{ selected.ticket.createdAt }}</dd>
            <dt>故障描述</dt>
            <dd>{{ selected.ticket.description }}</dd>
          </dl>

          <div v-if="selected.ticket.timeline?.length" class="tl-wrap">
            <h4>处理进度</h4>
            <ol class="timeline">
              <li v-for="(step, idx) in selected.ticket.timeline" :key="idx">
                <span class="timeline__dot" aria-hidden="true"></span>
                <div class="timeline__top">
                  <strong>{{ step.label }}</strong>
                  <span class="num muted">{{ step.at }}</span>
                </div>
                <p v-if="step.note">{{ step.note }}</p>
              </li>
            </ol>
          </div>

          <div class="side-actions">
            <button
              v-if="selected.ticket.status === 'OPEN'"
              type="button"
              class="btn btn--primary btn--block"
              @click="handleAction('confirm', selected.ticket.id)"
            >
              <Wrench aria-hidden="true" />确认故障并转入维修（演示）
            </button>
            <button
              v-if="selected.ticket.status === 'IN_PROGRESS'"
              type="button"
              class="btn btn--primary btn--block"
              @click="handleAction('resolve', selected.ticket.id)"
            >
              <CircleCheck aria-hidden="true" />标记修复并恢复设备（演示）
            </button>
            <button
              v-if="selected.ticket.status === 'RESOLVED' || selected.ticket.status === 'OPEN'"
              type="button"
              class="btn btn--block"
              @click="handleAction('close', selected.ticket.id)"
            >
              <Archive aria-hidden="true" />关闭工单（演示）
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
  grid-template-columns: minmax(0, 1fr) 360px;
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
  margin-top: 3px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.warn-box {
  display: flex;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--tone-amber-bd);
  border-radius: var(--r-sm);
  background: var(--tone-amber-bg);
  color: var(--tone-amber);
  font-size: var(--fs-xs);
}
.warn-box svg {
  width: 16px;
  height: 16px;
  flex: none;
  margin-top: 2px;
}
.warn-box strong {
  display: block;
  margin-bottom: 2px;
}
.tl-wrap h4 {
  margin-bottom: 8px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.timeline {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-left: 6px;
  border-left: 1px solid var(--c-border);
  margin-left: 4px;
}
.timeline li {
  position: relative;
  padding-left: 12px;
}
.timeline__dot {
  position: absolute;
  left: -4px;
  top: 6px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--c-primary);
}
.timeline__top {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  font-size: var(--fs-xs);
}
.timeline p {
  font-size: 11px;
  color: var(--c-text-3);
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
