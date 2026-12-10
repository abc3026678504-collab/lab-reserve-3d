<script setup lang="ts">
import { useRoute } from 'vue-router'
import { usePage } from '@/composables/usePage'
import PageControls from '@/components/common/PageControls.vue'
import HandlingDialog from '@/components/common/HandlingDialog.vue'
const action = ref(''),
  target = ref('')
function openAction(next: string, id: string) {
  action.value = next
  target.value = id
}

import { computed, ref } from 'vue'
import { CircleCheck, CircleX, ListChecks, Search, SearchX } from '@lucide/vue'
import { displayNote, RESERVATION_STATUS } from '@/constants/status'
import { listReservations } from '@/services'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { formatDateLabel } from '@/utils/date'

type TabKey = 'ALL' | 'PENDING' | 'APPROVED' | 'IN_USE' | 'COMPLETED' | 'OTHER'

const record = useRoute().query.record
const tab = ref<TabKey>(record ? 'ALL' : 'PENDING')
const query = ref(typeof record === 'string' ? record : '')
const selectedId = ref<string | null>(null)

const TABS = [
  { key: 'PENDING', label: '待审批', statuses: 'PENDING' },
  { key: 'ALL', label: '全部', statuses: '' },
  { key: 'APPROVED', label: '已批准', statuses: 'APPROVED' },
  { key: 'IN_USE', label: '使用中', statuses: 'IN_USE' },
  { key: 'COMPLETED', label: '已完成', statuses: 'COMPLETED' },
  { key: 'OTHER', label: '取消/拒绝/过期', statuses: 'CANCELLED,REJECTED,EXPIRED' },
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
    listReservations(false, {
      page,
      size: 8,
      keyword: query.value.trim(),
      statuses: TABS.find((item) => item.key === tab.value)?.statuses,
    }),
  [query, tab],
)
const selected = computed(
  () => filtered.value.find((r) => r.reservation.id === selectedId.value) ?? filtered.value[0] ?? null,
)
</script>

<template>
  <div class="split-page">
    <HandlingDialog :action="action" :id="target" @close="action=''" @saved="refresh" />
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
          </button>
        </div>

        <div class="toolbar__spacer"></div>

        <div class="search-input" style="width: 220px">
          <Search aria-hidden="true" />
          <input v-model="query" type="search" class="input" placeholder="搜索申请人、设备或用途…" aria-label="搜索预约审批" />
        </div>
      </div>

      <div v-if="error" role="alert" class="panel__body">{{ error }} <button class="btn" @click="refresh">重试</button></div>
      <div v-else-if="loading" class="loading-box" aria-busy="true">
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
              class="entity-glass"
              tabindex="0"
              :aria-selected="selected?.reservation.id === item.reservation.id"
              :class="{ 'is-selected': selected?.reservation.id === item.reservation.id }"
              @click="selectedId = item.reservation.id"
              @keydown.enter.self.prevent="selectedId = item.reservation.id"
              @keydown.space.self.prevent="selectedId = item.reservation.id"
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
                  <button type="button" class="btn btn--sm btn--primary" @click="openAction('approve', item.reservation.id)">
                    批准
                  </button>
                  <button type="button" class="btn btn--sm btn--ghost" @click="openAction('reject', item.reservation.id)">
                    拒绝
                  </button>
                </template>
                <span v-else class="muted" style="font-size: 12px">—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <PageControls :page="page" :pages="pages" :total="total" @change="page=$event" />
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

          <div v-if="selected.reservation.cancelReason || selected.reservation.reviewNote" class="note-box">
            <strong>备注</strong>
            <p>{{ displayNote(selected.reservation.cancelReason || selected.reservation.reviewNote) }}</p>
          </div>

          <div v-if="selected.reservation.status === 'PENDING'" class="side-actions">
            <button
              type="button"
              class="btn btn--primary btn--block"
              @click="openAction('approve', selected.reservation.id)"
            >
              <CircleCheck aria-hidden="true" />批准预约
            </button>
            <button
              type="button"
              class="btn btn--danger btn--block"
              @click="openAction('reject', selected.reservation.id)"
            >
              <CircleX aria-hidden="true" />拒绝预约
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
