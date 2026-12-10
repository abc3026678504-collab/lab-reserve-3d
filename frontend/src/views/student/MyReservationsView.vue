<script setup lang="ts">
import SakugaAction from '@/components/common/SakugaAction.vue'
import { usePage } from '@/composables/usePage'
import { api } from '@/services/http'
import { bookingWindow } from '@/services/labService'
import PageControls from '@/components/common/PageControls.vue'

import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import { CalendarDays, CircleCheck, CircleX, Inbox, MapPin, Search, SearchX, Wrench } from '@lucide/vue'
import type { ReservationRecord } from '@/types/view'
import { displayNote, RESERVATION_STATUS } from '@/constants/status'
import {
  STUDENT_ACTIONS,
  checkInRestriction as checkWindow,
  type BookingPolicy,
  listReservations,
  studentAction,
} from '@/services'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { feedbackPoint, useToast } from '@/composables/useToast'
import { formatDateLabel } from '@/utils/date'

type FilterKey = 'ALL' | 'ACTIVE' | 'PENDING' | 'APPROVED' | 'COMPLETED' | 'ENDED'

const router = useRouter()
const toast = useToast()

const filter = ref<FilterKey>('ALL')
const query = ref('')
const selectedId = ref<string | null>(null)
const busyAction = ref<string | null>(null)

const FILTERS = [
  { key: 'ALL', label: '全部', statuses: '' },
  { key: 'ACTIVE', label: '待使用/使用中', statuses: 'APPROVED,IN_USE' },
  { key: 'PENDING', label: '待审批', statuses: 'PENDING' },
  { key: 'COMPLETED', label: '已完成', statuses: 'COMPLETED' },
  { key: 'ENDED', label: '取消/拒绝/过期', statuses: 'CANCELLED,REJECTED,EXPIRED' },
] as const

const {
  records: filtered,
  page,
  pages,
  total,
  loading,
  error,
  refresh,
} = usePage(
  (page) =>
    listReservations(true, {
      page,
      size: 8,
      keyword: query.value.trim(),
      statuses: FILTERS.find((item) => item.key === filter.value)?.statuses,
    }),
  [query, filter],
)
const selected = computed(
  () => filtered.value.find((r) => r.reservation.id === selectedId.value) ?? filtered.value[0] ?? null,
)

const policy = ref<BookingPolicy | null>(null)
const now = ref(Date.now())
let offset = 0,
  timer: number
onMounted(async () => {
  timer = window.setInterval(() => {
    now.value = Date.now() + offset
  }, 1000)
  const [settings, windowInfo] = await Promise.all([
    api<BookingPolicy>('/booking-policy'),
    bookingWindow(),
  ])
  offset = Date.parse(windowInfo.serverTime) - Date.now()
  now.value = Date.now() + offset
  policy.value = settings
})
onBeforeUnmount(() => clearInterval(timer))
function checkInRestriction(row: ReservationRecord) {
  return checkWindow(row, now.value, policy.value)
}
function cannotCancel(row: ReservationRecord) {
  if (row.reservation.status !== 'APPROVED') return false
  return (
    !policy.value ||
    now.value >
      Date.parse(row.reservation.date + 'T' + row.slot.startTime + ':00+08:00') -
        policy.value.cancellationMinutes * 60000
  )
}
async function runAction(action: 'cancel' | 'checkIn', id: string, event: MouseEvent) {
  if (busyAction.value) return
  const origin = feedbackPoint(event)
  busyAction.value = id
  try {
    await studentAction(id, action)
    toast.show({ kind: action === 'checkIn' ? 'success' : 'info', origin, title: action === 'cancel' ? '预约已取消' : '签到成功' })
    await refresh()
  } finally {
    busyAction.value = null
  }
}

function resetFilters() {
  filter.value = 'ALL'
  query.value = ''
}
</script>

<template>
  <div class="split-page">
    <section class="panel list-panel">
      <div class="toolbar">
        <div class="segmented" v-glide-tabs="filter" role="tablist" aria-label="按预约状态筛选">
          <button
            v-for="item in FILTERS"
            :key="item.key"
            type="button"
            role="tab"
            class="segmented__item"
            :aria-selected="filter === item.key"
            @click="filter = item.key"
          >
            {{ item.label }}
          </button>
        </div>

        <div class="toolbar__spacer"></div>

        <div class="search-input" style="width: 230px">
          <Search aria-hidden="true" />
          <input
            v-model="query"
            type="search"
            class="input"
            placeholder="搜索设备、编号或用途…"
            aria-label="搜索我的预约"
          />
        </div>
      </div>

      <div v-if="error" role="alert" class="panel__body">{{ error }} <button class="btn" @click="refresh">重试</button></div>
      <div v-else-if="loading" class="loading-box" aria-busy="true">
        <div v-for="i in 5" :key="i" class="skeleton" style="height: 44px"></div>
      </div>

      <EmptyState
        v-else-if="total === 0 && filter === 'ALL' && !query"
        :icon="Inbox"
        title="还没有预约记录"
        description="前往实验室空间选择设备与时段，即可发起预约申请。"
      >
        <button type="button" class="btn btn--primary" @click="router.push('/lab')">去预约设备</button>
      </EmptyState>

      <EmptyState
        v-else-if="filtered.length === 0"
        :icon="SearchX"
        title="没有匹配的预约记录"
        description="尝试切换状态筛选或清空搜索关键词。"
      >
        <button type="button" class="btn" @click="resetFilters">清空筛选</button>
      </EmptyState>

      <div v-else class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>设备与位置</th>
              <th>预约日期与时段</th>
              <th>用途</th>
              <th>状态</th>
              <th class="cell-actions">操作</th>
            </tr>
          </thead>
          <tbody v-spring-list>
            <tr
              v-for="item in filtered"
              class="entity-glass"
              :key="item.reservation.id"
              :class="{ 'is-selected': selected?.reservation.id === item.reservation.id }"
              @click="selectedId = item.reservation.id"
            >
              <td>
                <div class="cell-main">{{ item.device.name }}</div>
                <div class="cell-sub">
                  <span class="mono">{{ item.device.code }}</span> · {{ item.laboratory.room }}
                </div>
              </td>
              <td>
                <div class="cell-main num">{{ formatDateLabel(item.reservation.date) }}</div>
                <div class="cell-sub num">{{ item.slot.startTime }}–{{ item.slot.endTime }}</div>
              </td>
              <td class="purpose-cell">{{ item.reservation.purpose }}</td>
              <td>
                <StatusBadge :view="RESERVATION_STATUS[item.reservation.status]" />
              </td>
              <td class="cell-actions" @click.stop>
                <SakugaAction
                  v-if="STUDENT_ACTIONS[item.reservation.status]?.includes('checkIn')"
                  type="button"
                  class="compact"
                  :disabled="!!checkInRestriction(item) || !!busyAction"
                  :title="checkInRestriction(item) || undefined"
                  @click="runAction('checkIn', item.reservation.id, $event)"
                >
                  {{ checkInRestriction(item) ? '不可签到' : '签到' }}
                </SakugaAction>
                <button
                  v-if="STUDENT_ACTIONS[item.reservation.status]?.includes('cancel')"
                  type="button"
                  class="btn btn--sm btn--ghost"
                  :disabled="!!busyAction || cannotCancel(item)"
                  @click="runAction('cancel', item.reservation.id, $event)"
                >
                  取消
                </button>
                <span
                  v-if="!STUDENT_ACTIONS[item.reservation.status]?.length"
                  class="muted"
                  style="font-size: 12px"
                >
                  —
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <PageControls :page="page" :pages="pages" :total="total" @change="page=$event" />
    </section>

    <!-- 右侧详情面板 -->
    <aside class="panel side-panel" aria-label="预约详情">
      <template v-if="selected">
        <div class="panel__header">
          <div class="panel__title">
            <CalendarDays aria-hidden="true" />
            <span>预约详情</span>
          </div>
          <span class="mono muted">{{ selected.reservation.id }}</span>
        </div>

        <div class="side-panel__body">
          <div class="side-top">
            <div>
              <h3>{{ selected.device.name }}</h3>
              <p class="side-sub">
                <MapPin aria-hidden="true" />
                {{ selected.laboratory.name }} {{ selected.laboratory.room }}
              </p>
            </div>
            <StatusBadge :view="RESERVATION_STATUS[selected.reservation.status]" />
          </div>

          <dl class="kv">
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

          <div v-if="selected.reservation.cancelReason || selected.reservation.reviewNote" class="note-box entity-glass entity-accent tone-neutral">
            <strong>审批 / 状态说明</strong>
            <p>{{ displayNote(selected.reservation.cancelReason || selected.reservation.reviewNote) }}</p>
          </div>

          <div class="side-actions">
            <SakugaAction
              v-if="STUDENT_ACTIONS[selected.reservation.status]?.includes('checkIn')"
              type="button"
              class="btn--block"
              :disabled="!!checkInRestriction(selected) || !!busyAction"
              @click="runAction('checkIn', selected.reservation.id, $event)"
            >
              <CircleCheck aria-hidden="true" />{{ checkInRestriction(selected) || '签到使用' }}
            </SakugaAction>
            <button
              v-if="STUDENT_ACTIONS[selected.reservation.status]?.includes('cancel')"
              type="button"
              class="btn btn--danger btn--block"
              :disabled="!!busyAction || cannotCancel(selected)" @click="runAction('cancel', selected.reservation.id, $event)"
            >
              <CircleX aria-hidden="true" />取消此预约
            </button>
            <button
              type="button"
              class="btn btn--block"
              :disabled="selected.device.deleted" @click="router.push({ path: '/lab', query: { labId: selected.laboratory.id, deviceId: selected.device.id } })"
            >
              在实验室空间中查看
            </button>
            <button
              type="button"
              class="btn btn--ghost btn--block"
              :disabled="selected.device.deleted" @click="router.push({ path: '/my/repairs', query: { deviceId: selected.device.id } })"
            >
              <Wrench aria-hidden="true" />该设备异常？去报修
            </button>
          </div>
        </div>
      </template>

      <EmptyState
        v-else
        :icon="CalendarDays"
        title="未选择记录"
        description="点击左侧任意预约记录查看详细信息。"
        compact
      />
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
.purpose-cell {
  max-width: 240px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.side-panel {
  position: sticky;
  top: calc(var(--topbar-h) + 20px);
}
.side-panel__body {
  padding: 16px 18px 18px;
  display: flex;
  flex-direction: column;
  gap: 16px;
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
