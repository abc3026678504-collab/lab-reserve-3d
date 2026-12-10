<script setup lang="ts">
import { readableError } from '@/services/http'
import HandlingDialog from '@/components/common/HandlingDialog.vue'
const action = ref(''),
  target = ref('')
function openAction(next: string, id: string) {
  action.value = next
  target.value = id
}

import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowRight,
  Boxes,
  ClipboardList,
  Gauge,
  Hourglass,
  ListChecks,
  Play,
  Wrench,
} from '@lucide/vue'
import type { DashboardSummary } from '@/types/domain'
import type { RepairRecord, ReservationRecord } from '@/types/view'
import { REPAIR_SEVERITY, REPAIR_STATUS } from '@/constants/status'
import { getDashboardSummary, listReservations, listRepairs } from '@/services'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { formatDateLabel } from '@/utils/date'

const router = useRouter()

const summary = ref<DashboardSummary | null>(null)
const pendingList = ref<ReservationRecord[]>([])
const activeRepairs = ref<RepairRecord[]>([])
const loading = ref(true)
const error = ref('')

const ratePercent = computed(() =>
  summary.value ? `${Math.round(summary.value.utilization.rate * 100)}%` : '—',
)

async function refresh() {
  loading.value = true
  error.value = ''
  try {
    const [s, reservations, open, inProgress] = await Promise.all([
      getDashboardSummary(),
      listReservations(false, { status: 'PENDING', size: 5 }),
      listRepairs(false, { status: 'OPEN', size: 5 }),
      listRepairs(false, { status: 'IN_PROGRESS', size: 5 }),
    ])
    summary.value = s
    pendingList.value = reservations.records
    activeRepairs.value = [...open.records, ...inProgress.records].sort((a, b) =>
      b.ticket.createdAt.localeCompare(a.ticket.createdAt),
    )
  } catch (cause) {
    error.value = readableError(cause)
  } finally {
    loading.value = false
  }
}
onMounted(refresh)
</script>

<template>
  <div v-if="error" class="panel panel__body" role="alert">{{ error }} <button class="btn" @click="refresh">重新加载工作台</button></div>
  <div v-else class="dash">
    <HandlingDialog :action="action" :id="target" @close="action=''" @saved="refresh" />
    <!-- 顶部 4 个有明确口径的指标卡 -->
    <section class="kpi-grid" aria-label="关键运行指标">
      <template v-if="loading || !summary">
        <div v-for="i in 4" :key="i" class="panel kpi" data-glass="card" v-glass-light>
          <div class="skeleton" style="height: 76px"></div>
        </div>
      </template>

      <template v-else>
        <article class="panel kpi" data-glass="card" v-glass-light>
          <div class="kpi__top">
            <span class="kpi__label">今日预约占用率</span>
            <span class="kpi__icon kpi__icon--teal"><Gauge aria-hidden="true" /></span>
          </div>
          <p class="kpi__value num">{{ ratePercent }}</p>
          <p class="kpi__sub num">
            已占用 {{ summary.utilization.reserved }} / {{ summary.utilization.capacity }} 时段（仅计可用设备）
          </p>
        </article>

        <RouterLink class="panel kpi kpi--link" data-glass="card" v-glass-light to="/admin/reservations">
          <div class="kpi__top">
            <span class="kpi__label">待审批预约</span>
            <span class="kpi__icon kpi__icon--amber"><Hourglass aria-hidden="true" /></span>
          </div>
          <p class="kpi__value num">{{ summary.pendingReservations }}</p>
          <p class="kpi__sub">等待管理员审核的预约申请</p>
        </RouterLink>

        <RouterLink class="panel kpi kpi--link" data-glass="card" v-glass-light to="/admin/repairs?filter=ACTIVE">
          <div class="kpi__top">
            <span class="kpi__label">待处理报修</span>
            <span class="kpi__icon kpi__icon--blue"><Wrench aria-hidden="true" /></span>
          </div>
          <p class="kpi__value num">
            {{ summary.activeRepairs.open + summary.activeRepairs.inProgress }}
          </p>
          <p class="kpi__sub num">
            待确认 {{ summary.activeRepairs.open }} · 维修中 {{ summary.activeRepairs.inProgress }}
          </p>
        </RouterLink>

        <RouterLink class="panel kpi kpi--link" data-glass="card" v-glass-light to="/admin/reservations?filter=IN_USE">
          <div class="kpi__top">
            <span class="kpi__label">当前使用中</span>
            <span class="kpi__icon kpi__icon--violet"><Play aria-hidden="true" /></span>
          </div>
          <p class="kpi__value num">{{ summary.inUseNow }}</p>
          <p class="kpi__sub num">
            正常 {{ summary.deviceStatus.AVAILABLE }} · 维护 {{ summary.deviceStatus.MAINTENANCE }} · 停用 {{ summary.deviceStatus.DISABLED }}
          </p>
        </RouterLink>
      </template>
    </section>

    <!-- 中部：待审批预约 + 待处理故障（主任务区） -->
    <section class="todo-grid">
      <div class="panel">
        <div class="panel__header">
          <div class="panel__title">
            <ListChecks aria-hidden="true" />
            <span>待审批预约</span>
          </div>
          <RouterLink to="/admin/reservations?filter=ALL" class="more-link">
            全部预约 <ArrowRight aria-hidden="true" />
          </RouterLink>
        </div>

        <div v-if="loading" class="panel__body" aria-busy="true">
          <div v-for="i in 4" :key="i" class="skeleton" style="height: 46px; margin-bottom: 10px"></div>
        </div>

        <EmptyState
          v-else-if="pendingList.length === 0"
          :icon="ListChecks"
          title="当前没有待审批预约"
          compact
        />

        <div v-else class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>申请人 / 设备</th>
                <th>日期与时段</th>
                <th>用途</th>
                <th class="cell-actions">审批</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in pendingList.slice(0, 5)"
                :key="item.reservation.id"
                @click="router.push({ path: '/admin/reservations', query: { record: item.reservation.id } })"
              >
                <td>
                  <div class="cell-main">{{ item.reservation.applicantName }} · {{ item.device.name }}</div>
                  <div class="cell-sub">{{ item.laboratory.room }} · <span class="mono">{{ item.device.code }}</span></div>
                </td>
                <td>
                  <div class="cell-main num">{{ formatDateLabel(item.reservation.date) }}</div>
                  <div class="cell-sub num">{{ item.slot.startTime }}–{{ item.slot.endTime }}</div>
                </td>
                <td class="ellipsis-cell">{{ item.reservation.purpose }}</td>
                <td class="cell-actions" @click.stop>
                  <button
                    type="button"
                    class="btn btn--sm btn--primary"
                    @click="openAction('approve', item.reservation.id)"
                  >
                    批准
                  </button>
                  <button
                    type="button"
                    class="btn btn--sm btn--ghost"
                    @click="openAction('reject', item.reservation.id)"
                  >
                    拒绝
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="panel">
        <div class="panel__header">
          <div class="panel__title">
            <ClipboardList aria-hidden="true" />
            <span>待处理报修</span>
          </div>
          <RouterLink to="/admin/repairs" class="more-link">
            全部工单 <ArrowRight aria-hidden="true" />
          </RouterLink>
        </div>

        <div v-if="loading" class="panel__body" aria-busy="true">
          <div v-for="i in 4" :key="i" class="skeleton" style="height: 52px; margin-bottom: 10px"></div>
        </div>

        <EmptyState
          v-else-if="activeRepairs.length === 0"
          :icon="ClipboardList"
          title="没有待处理的故障工单"
          compact
        />

        <ul v-else class="repair-list">
          <li
            v-for="item in activeRepairs"
            :key="item.ticket.id"
            class="repair-row"
            @click="router.push({ path: '/admin/repairs', query: { record: item.ticket.id } })"
          >
            <div class="repair-row__main">
              <div class="repair-row__top">
                <strong>{{ item.ticket.title ?? item.device.name }}</strong>
                <StatusBadge
                  v-if="item.ticket.severity"
                  :view="REPAIR_SEVERITY[item.ticket.severity]"
                  size="sm"
                  subtle
                />
              </div>
              <p class="repair-row__meta">
                {{ item.device.name }}（{{ item.laboratory.room }}）· 报修人：{{ item.ticket.reporterName }}
              </p>
              <p v-if="item.ticket.affectedReservationIds?.length" class="repair-row__warn">
                影响 {{ item.ticket.affectedReservationIds.length }} 条预约，可在工单中查看处理结果
              </p>
            </div>
            <StatusBadge :view="REPAIR_STATUS[item.ticket.status]" />
          </li>
        </ul>
      </div>
    </section>

    <!-- 底部：各实验室设备状态分布 -->
    <section v-if="summary" class="panel">
      <div class="panel__header">
        <div class="panel__title">
          <Boxes aria-hidden="true" />
          <span>实验室设备状态与今日占用（{{ formatDateLabel(summary.date) }}）</span>
        </div>
        <RouterLink to="/lab" class="more-link">
          打开 3D 空间 <ArrowRight aria-hidden="true" />
        </RouterLink>
      </div>

      <div class="lab-board">
        <div v-for="lab in summary.labs" :key="lab.laboratoryId" class="lab-card">
          <div class="lab-card__head">
            <h3>{{ lab.name }}</h3>
            <span class="num muted">共 {{ lab.deviceCount }} 台设备</span>
          </div>

          <div class="lab-bar" role="img" :aria-label="`${lab.name} 今日已预约 ${lab.reserved} / ${lab.capacity} 时段`">
            <div
              class="lab-bar__fill"
              :style="{ width: `${lab.capacity ? Math.round((lab.reserved / lab.capacity) * 100) : 0}%` }"
            ></div>
          </div>

          <div class="lab-card__foot">
            <span class="num">
              今日占用 {{ lab.reserved }}/{{ lab.capacity }} 时段（{{ lab.capacity ? Math.round((lab.reserved / lab.capacity) * 100) : 0 }}%）
            </span>
            <span class="lab-counts num">
              正常 {{ lab.status.AVAILABLE }} · 维护 {{ lab.status.MAINTENANCE }} · 停用 {{ lab.status.DISABLED }}
            </span>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.dash {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}
.kpi {
  padding: 16px 18px;
}
.kpi--link {
  cursor: pointer;
  transition: border-color var(--dur-fast) var(--ease);
}
.kpi--link:hover {
  border-color: var(--c-primary);
}
.kpi__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.kpi__label {
  font-size: var(--fs-sm);
  color: var(--c-text-2);
}
.kpi__icon {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 8px;
}
.kpi__icon svg {
  width: 16px;
  height: 16px;
}
.kpi__icon--teal {
  background: var(--tone-teal-bg);
  color: var(--tone-teal);
}
.kpi__icon--amber {
  background: var(--tone-amber-bg);
  color: var(--tone-amber);
}
.kpi__icon--blue {
  background: var(--tone-blue-bg);
  color: var(--tone-blue);
}
.kpi__icon--violet {
  background: var(--tone-violet-bg);
  color: var(--tone-violet);
}
.kpi__value {
  margin-top: 8px;
  font-size: var(--fs-2xl);
  font-weight: var(--fw-semibold);
  line-height: 1.2;
}
.kpi__sub {
  margin-top: 6px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.todo-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}
.more-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: var(--fs-xs);
  font-weight: var(--fw-medium);
}
.more-link svg {
  width: 14px;
  height: 14px;
}
.ellipsis-cell {
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.repair-list {
  list-style: none;
}
.repair-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 13px 18px;
  border-bottom: 1px solid var(--c-border);
  cursor: pointer;
  transition: background-color var(--dur-fast) var(--ease);
}
.repair-row:hover {
  background: var(--c-surface-2);
}
.repair-row:last-child {
  border-bottom: 0;
}
.repair-row__top {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: var(--fs-sm);
}
.repair-row__meta {
  margin-top: 3px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.repair-row__warn {
  margin-top: 4px;
  font-size: 11px;
  color: var(--tone-amber);
  font-weight: var(--fw-medium);
}
.lab-board {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  padding: 16px 20px 20px;
}
.lab-card {
  padding: 14px 16px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-sm);
  background: var(--c-surface-2);
}
.lab-card__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}
.lab-card__head h3 {
  font-size: var(--fs-md);
}
.lab-bar {
  height: 8px;
  margin: 12px 0 10px;
  border-radius: var(--r-pill);
  background: var(--c-bg-sunken);
  overflow: hidden;
}
.lab-bar__fill {
  height: 100%;
  border-radius: var(--r-pill);
  background: var(--c-primary);
}
.lab-card__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  font-size: var(--fs-xs);
  color: var(--c-text-2);
}
.lab-counts {
  color: var(--c-text-3);
}
@media (max-width: 1180px) {
  .kpi-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .todo-grid,
  .lab-board {
    grid-template-columns: 1fr;
  }
}
.kpi{padding:20px;color:var(--c-text)}.kpi__value{font-size:36px;letter-spacing:-.045em}.kpi__icon{background:transparent;color:var(--c-text-2)}.kpi--link:focus-visible{outline-offset:2px}@media(max-width:820px){.kpi-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.todo-grid{grid-template-columns:minmax(0,1fr)}}
.kpi-grid {
  padding: 12px;
  border-radius: 23px;
  background: radial-gradient(ellipse at 12% 90%, #9dcac1, transparent 50%),
    radial-gradient(ellipse at 85% 0%, #cad8ec, transparent 55%), #dce7e5;
}
.kpi--link:hover {outline:1px solid var(--c-primary);outline-offset:-1px}
@media (prefers-reduced-transparency:reduce),(prefers-contrast:more){.kpi-grid{background:var(--c-surface-3)}}
</style>
