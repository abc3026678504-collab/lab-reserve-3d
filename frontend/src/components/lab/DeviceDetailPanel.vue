<script setup lang="ts">
import { currentUser } from '@/services/authService'
import { computed } from 'vue'
import { CalendarPlus, MapPin, Wrench, TriangleExclamationPoint, Info } from '@lucide/vue'
import type { Device, DeviceAvailability, SlotStatus, TimeSlot } from '@/types/domain'
import { displayNote, DEVICE_STATUS, SLOT_STATUS } from '@/constants/status'
import StatusBadge from '@/components/common/StatusBadge.vue'
import { formatDateLabel } from '@/utils/date'

const props = defineProps<{
  device: Device | null
  availability: DeviceAvailability | null
  availabilityLoading: boolean
  availabilityError: string
  timeSlots: TimeSlot[]
  selectedDate: string
  activeSlotId: string
}>()

const emit = defineEmits<{
  retry: []
  reserve: [device: Device, initialSlotId?: string]
  reportRepair: [device: Device]
}>()

const activeSlotStatus = computed<SlotStatus | null>(() => {
  if (!props.availability) return null
  return props.availability.slots.find((s) => s.slotId === props.activeSlotId)?.status ?? null
})

const canReserve = computed(() => props.device?.status === 'AVAILABLE')

function slotEntry(slotId: string) {
  return props.availability?.slots.find((s) => s.slotId === slotId)
}
</script>

<template>
  <aside class="detail panel" aria-label="设备详情">
    <template v-if="device">
      <div class="detail__head" data-glass="card" v-glass-light>
        <div class="detail__meta-row">
          <span class="mono detail__code">{{ device.code }}</span>
          <span class="detail__cat">{{ device.category }}</span>
        </div>
        <h2 class="detail__name">{{ device.name }}</h2>
        <p class="detail__model">{{ device.model }}</p>

        <div class="detail__badges">
          <StatusBadge :view="DEVICE_STATUS[device.status]" />
          <StatusBadge
            v-if="device.status === 'AVAILABLE' && activeSlotStatus"
            :view="SLOT_STATUS[activeSlotStatus]"
            subtle
          />
        </div>

        <p v-if="device.locationLabel" class="detail__loc">
          <MapPin aria-hidden="true" />
          <span>{{ device.locationLabel }}</span>
        </p>
      </div>

      <div class="detail__body">
        <!-- 维护或停用提示 -->
        <div
          v-if="device.status !== 'AVAILABLE'"
          class="notice" data-glass="card" v-glass-light
          :class="device.status === 'MAINTENANCE' ? 'notice--amber' : 'notice--gray'"
          role="note"
        >
          <TriangleExclamationPoint aria-hidden="true" />
          <div>
            <strong>{{ device.status === 'MAINTENANCE' ? '设备维护中，暂不可预约' : '设备已停用' }}</strong>
            <p v-if="device.statusNote">{{ displayNote(device.statusNote) }}</p>
          </div>
        </div>

        <!-- 选定日期时段速览 -->
        <section class="section">
          <div class="section__head">
            <h3>{{ formatDateLabel(selectedDate) }} 时段</h3>
            <span class="section__sub">{{ currentUser?.role === 'STUDENT' ? '点击可约时段直接预约' : '查看各时段的预约情况' }}</span>
          </div>

          <div v-if="availabilityLoading" class="slot-skeletons" aria-busy="true">
            <div v-for="i in 5" :key="i" class="skeleton" style="height: 36px"></div>
          </div>

          <div v-else-if="availabilityError" role="alert">{{ availabilityError }} <button class="btn" @click="emit('retry')">重新加载时段</button></div>
          <div v-else class="slot-list">
            <button
              v-for="ts in timeSlots"
              :key="ts.id"
              type="button"
              class="slot-row" data-glass="card"
              :class="[
                `is-${(slotEntry(ts.id)?.status ?? 'UNAVAILABLE').toLowerCase()}`,
                { 'is-focus': ts.id === activeSlotId },
              ]"
              :disabled="currentUser?.role!=='STUDENT' || slotEntry(ts.id)?.status !== 'AVAILABLE'"
              @click="emit('reserve', device, ts.id)"
            >
              <span class="slot-row__time num">{{ ts.startTime }}–{{ ts.endTime }}</span>
              <span class="slot-row__state">
                {{ slotEntry(ts.id)?.note || SLOT_STATUS[slotEntry(ts.id)?.status ?? 'UNAVAILABLE'].label }}
              </span>
            </button>
          </div>
        </section>

        <!-- 简介 -->
        <section class="section">
          <h3>用途说明</h3>
          <p class="section__text">{{ device.description }}</p>
        </section>

        <!-- 规格参数 -->
        <section class="section">
          <h3>规格参数</h3>
          <dl class="kv">
            <template v-for="spec in device.specifications" :key="spec.label">
              <dt>{{ spec.label }}</dt>
              <dd>{{ spec.value }}</dd>
            </template>
          </dl>
        </section>

        <!-- 使用须知 -->
        <section class="section">
          <h3>使用须知</h3>
          <ul class="instructions">
            <li v-for="(line, i) in device.instructions" :key="i">{{ line }}</li>
          </ul>
        </section>
      </div>

      <div class="detail__foot">
        <button
          type="button"
          class="btn action-sweep btn--primary btn--block"
          :disabled="currentUser?.role!=='STUDENT' || !canReserve"
          :title="canReserve ? '选择日期与时段提交预约申请' : '这台设备暂时无法预约'"
          @click="emit('reserve', device)"
        >
          <CalendarPlus aria-hidden="true" />
          {{ canReserve ? '预约此设备' : '暂不可预约' }}
        </button>
        <button
          type="button"
          class="btn btn--ghost btn--block"
          v-if="currentUser?.role==='STUDENT'" @click="emit('reportRepair', device)"
        >
          <Wrench aria-hidden="true" />
          发现异常？提交报修
        </button>
      </div>
    </template>

    <div v-else class="detail__empty">
      <Info aria-hidden="true" />
      <p>在左侧场景或列表中选择一台设备查看详情</p>
    </div>
  </aside>
</template>

<style scoped>
.detail {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  overflow: hidden;
}
.detail__head {
  padding: 16px 18px 14px;
  border-bottom: 1px solid var(--c-border);
  background: var(--c-surface-2);
}
.detail__meta-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}
.detail__code {
  color: var(--c-primary-active);
  font-weight: var(--fw-medium);
}
.detail__cat {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.detail__name {
  font-size: var(--fs-lg);
}
.detail__model {
  margin-top: 2px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.detail__badges {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}
.detail__loc {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 10px;
  font-size: var(--fs-xs);
  color: var(--c-text-2);
}
.detail__loc svg {
  width: 14px;
  height: 14px;
  color: var(--c-text-3);
  flex: none;
}
.detail__body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 14px 18px 18px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.notice {
  display: flex;
  gap: 10px;
  padding: 10px 12px;
  border-radius: var(--r-sm);
  border: 1px solid;
  font-size: var(--fs-xs);
  line-height: 1.5;
}
.notice svg {
  width: 16px;
  height: 16px;
  flex: none;
  margin-top: 2px;
}
.notice strong {
  display: block;
  font-size: var(--fs-sm);
}
.notice--amber {
  background: var(--tone-amber-bg);
  border-color: var(--tone-amber-bd);
  color: var(--tone-amber);
}
.notice--gray {
  background: var(--tone-gray-bg);
  border-color: var(--tone-gray-bd);
  color: var(--tone-gray);
}
.section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.section__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}
.section h3 {
  font-size: var(--fs-sm);
  color: var(--c-text-2);
}
.section__sub {
  font-size: 11px;
  color: var(--c-text-3);
}
.section__text {
  font-size: var(--fs-sm);
  color: var(--c-text-2);
}
.slot-skeletons,
.slot-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.slot-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  padding: 7px 10px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-sm);
  background: var(--c-surface);
  font-size: var(--fs-xs);
  text-align: left;
  transition:
    border-color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}
.slot-row.is-focus {
  box-shadow: inset 3px 0 0 var(--c-primary);
}
.slot-row.is-available {
  border-color: var(--tone-teal-bd);
  background: var(--c-primary-softer);
}
.slot-row.is-available:hover {
  border-color: var(--c-primary);
  background: var(--c-primary-soft);
}
.slot-row.is-available .slot-row__state {
  color: var(--tone-teal);
  font-weight: var(--fw-medium);
}
.slot-row.is-reserved .slot-row__state {
  color: var(--tone-blue);
}
.slot-row.is-in_use .slot-row__state {
  color: var(--tone-violet);
}
.slot-row.is-unavailable {
  background: var(--c-surface-2);
  color: var(--c-text-3);
}
.slot-row:disabled {
  cursor: default;
}
.slot-row__time {
  font-weight: var(--fw-medium);
  color: var(--c-text);
}
.slot-row.is-unavailable .slot-row__time {
  color: var(--c-text-3);
}
.instructions {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding-left: 16px;
  font-size: var(--fs-xs);
  color: var(--c-text-2);
}
.detail__foot {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px 18px 14px;
  border-top: 1px solid var(--c-border);
  background: var(--c-surface-2);
}
.detail__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 100%;
  padding: 24px;
  color: var(--c-text-3);
  font-size: var(--fs-sm);
  text-align: center;
}
.detail__empty svg {
  width: 20px;
  height: 20px;
}
.detail__head {padding:20px;background:white}.detail__name{font-size:22px;letter-spacing:-.025em;line-height:1.28}.detail__meta-row{margin-bottom:8px}.detail__body{padding:16px 20px;gap:22px}.slot-list{gap:0;border:1px solid var(--c-border);border-radius:12px;overflow:hidden}.slot-row{border:0;border-bottom:1px solid var(--c-border);border-radius:0;min-height:36px;padding:7px 12px}.slot-row:last-child{border:0}.detail__foot{background:white;padding:12px 20px;gap:2px}.detail__foot .btn--primary{height:40px;border-radius:12px}
@media(max-width:1080px){.detail{height:auto}.detail__body{overflow:visible}}
.detail {background: radial-gradient(ellipse at 96% 2%,#b8d6cf 0,transparent 26%),var(--c-surface)}
.detail__head {margin:10px 10px 0;border-radius:14px;padding:14px}
.detail__body {background:var(--c-surface)}
.slot-list {gap:4px;overflow:visible;border:0}
.slot-list .slot-row {border-radius:9px}
.slot-row.is-focus[data-glass] {outline:1px solid var(--c-primary);outline-offset:-1px}
</style>
