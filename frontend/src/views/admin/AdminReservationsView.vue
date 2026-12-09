<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { CircleCheck, CircleX, ListChecks, Search, SearchX } from '@lucide/vue'
import type { ReservationStatus } from '@/types/domain'
import type { ReservationRecord } from '@/types/view'
import { RESERVATION_STATUS } from '@/constants/status'
import { listAdminReservations, reservationActionDemo } from '@/services'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { useToast } from '@/composables/useToast'
import { formatDateLabel } from '@/utils/date'

type TabKey = 'ALL' | 'PENDING' | 'APPROVED' | 'IN_USE' | 'COMPLETED' | 'OTHER'

const toast = useToast()

const records = ref<ReservationRecord[]>([])
const loading = ref(true)
const tab = ref<TabKey>('PENDING')
const query = ref('')
const selectedId = ref<string | null>(null)

const TABS: { key: TabKey; label: string; match: (s: ReservationStatus) => boolean }[] = [
  { key: 'PENDING', label: '待审批', match: (s) => s === 'PENDING' },
  { key: 'ALL', label: '全部', match: () => true },
  { key: 'APPROVED', label: '已批准', match: (s) => s === 'APPROVED' },
  { key: 'IN_USE', label: '使用中', match: (s) => s === 'IN_USE' },
  { key: 'COMPLETED', label: '已完成', match: (s) => s === 'COMPLETED' },
  {
    key: 'OTHER',
    label: '取消/拒绝/过期',
    match: (s) => s === 'CANCELLED' || s === 'REJECTED' || s === 'EXPIRED',
  },
]

function countFor(key: TabKey) {
  const t = TABS.find((x) => x.key === key)!
  return records.value.filter((r) => t.match(r.reservation.status)).length
}

const filtered = computed(() => {
  const t = TABS.find((x) => x.key === tab.value)!
  const q = query.value.trim().toLowerCase()
  return records.value.filter((r) => {
    if (!t.match(r.reservation.status)) return false
    if (!q) return true
    return (
      r.reservation.applicantName.toLowerCase().includes(q) ||
      r.device.name.toLowerCase().includes(q) ||
      r.device.code.toLowerCase().includes(q) ||
      r.reservation.purpose.toLowerCase().includes(q)
    )
  })
})

const selected = computed(
  () => filtered.value.find((r) => r.reservation.id === selectedId.value) ?? filtered.value[0] ?? null,
)

onMounted(async () => {
  records.value = await listAdminReservations()
  selectedId.value = filtered.value[0]?.reservation.id ?? null
  loading.value = false
})

async function review(action: 'approve' | 'reject', id: string) {
  const res = await reservationActionDemo(action, id)
  toast.demo(res.message)
}
</script>

<template>
  <div class="split-page">
    <section class="panel list-panel">
      <div class="toolbar">
        <div class="segmented" role="tablist" aria-label="按审批状态筛选">
          <button
            v-for="item in TABS"
            :key="item.key"
            type="button"
            role="tab"
            class="segmented__item"
            :aria-selected="tab === item.key"
            @click="tab = item.key"
          >
            {{ item.label }}
            <span class="segmented__count num">{{ countFor(item.key) }}</span>
          </button>
        </div>

        <div class="toolbar__spacer"></div>

        <div class="search-input" style="width: 220px">
          <Search aria-hidden="true" />
          <input v-model="query" type="search" class="input" placeholder="搜索申请人、设备或用途…" aria-label="搜索预约审批" />
        </div>
      </div>

      <div v-if="loading" class="loading-box" aria-busy="true">
        <div v-for="i in 6" :key="i" class="skeleton" style="height: 44px"></div>
      </div>

      <EmptyState
        v-else-if="filtered.length === 0"
        :icon="SearchX"
        title="没有符合条件的预约申请"
        description="可以切换状态分类或清空搜索关键词。"
      >
        <button type="button" class="btn" @click="tab = 'ALL'; query = ''">查看全部</button>
      </EmptyState>

      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>申请人</th>
              <th>设备与实验室</th>
              <th>日期与时段</th>
              <th>状态</th>
              <th class="cell-actions">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="item in filtered"
              :key="item.reservation.id"
              :class="{ 'is-selected': selected?.reservation.id === item.reservation.id }"
              @click="selectedId = item.reservation.id"
            >
              <td>
                <div class="cell-main">{{ item.reservation.applicantName }}</div>
                <div class="cell-sub mono">{{ item.reservation.id }}</div>
              </td>
              <td>
                <div class="cell-main">{{ item.device.name }}</div>
                <div class="cell-sub">{{ item.laboratory.room }} · <span class="mono">{{ item.device.code }}</span></div>
              </td>
              <td>
                <div class="cell-main num">{{ formatDateLabel(item.reservation.date) }}</div>
                <div class="cell-sub num">{{ item.slot.startTime }}–{{ item.slot.endTime }}</div>
              </td>
              <td><StatusBadge :view="RESERVATION_STATUS[item.reservation.status]" /></td>
              <td class="cell-actions" @click.stop>
                <template v-if="item.reservation.status === 'PENDING'">
                  <button type="button" class="btn btn--sm btn--primary" @click="review('approve', item.reservation.id)">
                    批准
                  </button>
                  <button type="button" class="btn btn--sm btn--ghost" @click="review('reject', item.reservation.id)">
                    拒绝
                  </button>
                </template>
                <span v-else class="muted" style="font-size: 12px">—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <aside class="panel side-panel" aria-label="审批详情">
      <template v-if="selected">
        <div class="panel__header">
          <div class="panel__title">
            <ListChecks aria-hidden="true" />
            <span>申请详情</span>
          </div>
          <span class="mono muted">{{ selected.reservation.id }}</span>
        </div>

        <div class="side-panel__body">
          <div class="side-top">
            <div>
              <h3>{{ selected.device.name }}</h3>
              <p class="side-sub">{{ selected.laboratory.name }} {{ selected.laboratory.room }}</p>
            </div>
            <StatusBadge :view="RESERVATION_STATUS[selected.reservation.status]" />
          </div>

          <dl class="kv">
            <dt>申请人</dt>
            <dd>{{ selected.reservation.applicantName }}</dd>
            <dt>设备编号</dt>
            <dd class="mono">{{ selected.device.code }}</dd>
            <dt>预约日期</dt>
            <dd class="num">{{ formatDateLabel(selected.reservation.date) }}</dd>
            <dt>预约时段</dt>
            <dd class="num">{{ selected.slot.startTime }}–{{ selected.slot.endTime }}</dd>
            <dt>申请用途</dt>
            <dd>{{ selected.reservation.purpose }}</dd>
            <dt>提交时间</dt>
            <dd class="num">{{ selected.reservation.createdAt ?? '—' }}</dd>
          </dl>

          <div v-if="selected.reservation.reviewNote" class="note-box">
            <strong>备注</strong>
            <p>{{ selected.reservation.reviewNote }}</p>
          </div>

          <div v-if="selected.reservation.status === 'PENDING'" class="side-actions">
            <button
              type="button"
              class="btn btn--primary btn--block"
              @click="review('approve', selected.reservation.id)"
            >
              <CircleCheck aria-hidden="true" />批准预约（演示）
            </button>
            <button
              type="button"
              class="btn btn--danger btn--block"
              @click="review('reject', selected.reservation.id)"
            >
              <CircleX aria-hidden="true" />拒绝预约（演示）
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
  margin-top: 3px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.note-box {
  padding: 10px 12px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-sm);
  background: var(--c-surface-2);
  font-size: var(--fs-xs);
  color: var(--c-text-2);
}
.note-box strong {
  display: block;
  margin-bottom: 2px;
  color: var(--c-text);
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
