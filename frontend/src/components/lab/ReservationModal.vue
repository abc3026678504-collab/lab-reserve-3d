<script setup lang="ts">
import SakugaAction from '@/components/common/SakugaAction.vue'
import { readableError } from '@/services/http'
import { computed, ref, watch } from 'vue'
import { CircleCheck, CircleExclamationPoint, LoaderCircle, MapPin } from '@lucide/vue'
import type { Device, DeviceAvailability, Laboratory, TimeSlot } from '@/types/domain'
import { SLOT_STATUS } from '@/constants/status'
import { getDeviceAvailability, submitReservation } from '@/services'
import BaseDialog from '@/components/common/BaseDialog.vue'
import { feedbackPoint, useToast } from '@/composables/useToast'
import { formatDateLabel, formatMonthDay, weekdayOf } from '@/utils/date'

const props = defineProps<{
  open: boolean
  device: Device | null
  laboratory: Laboratory | null
  timeSlots: TimeSlot[]
  bookingDates: string[]
  initialDate: string
  initialSlotId?: string
}>()

const emit = defineEmits<{ close: [] }>()

const toast = useToast()

const date = ref(props.initialDate)
const selectedSlotIds = ref<string[]>([])
const purpose = ref('')
const availability = ref<DeviceAvailability | null>(null)
const loadingSlots = ref(false)
const submitting = ref(false)
const validationError = ref<string | null>(null)

async function loadSlots() {
  const deviceId = props.device?.id
  const day = date.value
  if (!deviceId) return
  loadingSlots.value = true
  availability.value = null
  try {
    const result = await getDeviceAvailability(deviceId, day)
    if (day !== date.value || deviceId !== props.device?.id) return
    availability.value = result
    selectedSlotIds.value = selectedSlotIds.value.filter((id) =>
      result.slots.some((slot) => slot.slotId === id && slot.status === 'AVAILABLE'),
    )
  } catch (cause) {
    if (day === date.value && deviceId === props.device?.id) {
      selectedSlotIds.value = []
      validationError.value = readableError(cause)
    }
  } finally {
    if (day === date.value && deviceId === props.device?.id) loadingSlots.value = false
  }
}

watch(
  () => [props.open, props.device?.id, props.initialDate, props.initialSlotId] as const,
  async ([open]) => {
    if (!open || !props.device) return
    date.value = props.bookingDates.includes(props.initialDate)
      ? props.initialDate
      : props.bookingDates[0]
    selectedSlotIds.value = []
    purpose.value = ''
    validationError.value = null
    await loadSlots()
    if (
      props.initialSlotId &&
      availability.value?.slots.find((s) => s.slotId === props.initialSlotId)?.status === 'AVAILABLE'
    ) {
      selectedSlotIds.value = [props.initialSlotId]
    }
  },
)

watch(date, () => {
  if (props.open && props.device) {
    validationError.value = null
    loadSlots()
  }
})

function slotMeta(slotId: string) {
  return availability.value?.slots.find((s) => s.slotId === slotId)
}

function toggleSlot(slotId: string) {
  if (slotMeta(slotId)?.status !== 'AVAILABLE') return
  validationError.value = null
  if (selectedSlotIds.value.includes(slotId)) {
    selectedSlotIds.value = selectedSlotIds.value.filter((id) => id !== slotId)
  } else {
    selectedSlotIds.value = [...selectedSlotIds.value, slotId]
  }
}

const selectedSlotLabels = computed(() =>
  props.timeSlots
    .filter((s) => selectedSlotIds.value.includes(s.id))
    .map((s) => `${s.startTime}–${s.endTime}`),
)

async function onSubmit(event: MouseEvent) {
  if (!props.device || submitting.value || loadingSlots.value) return
  if (selectedSlotIds.value.length === 0) {
    validationError.value = '请至少选择一个可预约时段。'
    return
  }
  if (purpose.value.trim().length < 4) {
    validationError.value = '请填写申请用途（不少于 4 个字），便于管理员审批。'
    return
  }
  validationError.value = null
  const origin = feedbackPoint(event)
  submitting.value = true
  try {
    await submitReservation({
      deviceId: props.device.id,
      date: date.value,
      slotIds: selectedSlotIds.value,
      purpose: purpose.value.trim(),
    })
    toast.show({ kind: 'success', origin, title: '预约已提交', message: '可在我的预约中查看审批进度。' })
    emit('close')
  } catch (e) {
    validationError.value = readableError(e)
    await loadSlots()
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <BaseDialog
    :open="open"
    title="预约设备"
    subtitle="选择日期与时段，填写实验用途后提交管理员审批"
    :width="860"
    @close="emit('close')"
  >
    <div v-if="device" class="booking-grid">
      <!-- 左侧表单区 -->
      <div class="booking-main">
        <!-- 日期条 -->
        <div class="field">
          <span class="field__label">选择日期<span class="req">*</span></span>
          <div class="date-strip" role="radiogroup" aria-label="选择预约日期">
            <button
              v-for="d in bookingDates"
              :key="d"
              type="button"
              role="radio"
              class="date-pill"
              :aria-checked="d === date"
              @click="date = d"
            >
              <span class="date-pill__wk">{{ d === bookingDates[0] ? '今天' : weekdayOf(d) }}</span>
              <strong class="date-pill__md num">{{ formatMonthDay(d) }}</strong>
            </button>
          </div>
        </div>

        <!-- 时段选择 -->
        <div class="field">
          <div class="slot-head">
            <span class="field__label">选择时段<span class="req">*</span></span>
            <span class="field__hint">可多选连续时段</span>
          </div>

          <div v-if="loadingSlots" class="slot-grid" aria-busy="true">
            <div v-for="i in 5" :key="i" class="skeleton" style="height: 64px"></div>
          </div>

          <div v-else class="slot-grid">
            <button
              v-for="ts in timeSlots"
              :key="ts.id"
              type="button"
              class="slot-card"
              :class="[
                `is-${(slotMeta(ts.id)?.status ?? 'UNAVAILABLE').toLowerCase()}`,
                { 'is-selected': selectedSlotIds.includes(ts.id) },
              ]"
              :disabled="slotMeta(ts.id)?.status !== 'AVAILABLE'"
              :aria-pressed="selectedSlotIds.includes(ts.id)"
              @click="toggleSlot(ts.id)"
            >
              <span class="slot-card__time num">{{ ts.startTime }}–{{ ts.endTime }}</span>
              <span class="slot-card__state">
                <CircleCheck v-if="selectedSlotIds.includes(ts.id)" aria-hidden="true" />
                {{
                  selectedSlotIds.includes(ts.id)
                    ? '已选'
                    : slotMeta(ts.id)?.note || SLOT_STATUS[slotMeta(ts.id)?.status ?? 'UNAVAILABLE'].label
                }}
              </span>
            </button>
          </div>
        </div>

        <!-- 申请用途 -->
        <div class="field">
          <label class="field__label" for="booking-purpose">申请用途<span class="req">*</span></label>
          <textarea
            id="booking-purpose"
            v-model="purpose"
            class="textarea"
            :class="{ 'is-invalid': validationError && purpose.trim().length < 4 }"
            rows="3"
            maxlength="120"
            placeholder="请写明课程或项目名称，以及要用这台设备完成什么实验"
            @input="validationError = null"
          ></textarea>
          <div class="purpose-foot">
            <span v-if="validationError" class="field__error" role="alert">
              <CircleExclamationPoint aria-hidden="true" />{{ validationError }}
            </span>
            <span v-else class="field__hint">请写明课程或项目名称，便于管理员快速审批</span>
            <span class="field__hint num">{{ purpose.length }}/120</span>
          </div>
        </div>


      </div>

      <!-- 右侧预约摘要 -->
      <aside class="booking-summary entity-glass entity-accent tone-neutral">
        <div class="summary-device">
          <span class="mono summary-device__code">{{ device.code }}</span>
          <h3>{{ device.name }}</h3>
          <p v-if="laboratory" class="summary-device__loc">
            <MapPin aria-hidden="true" />
            {{ laboratory.name }} {{ laboratory.room }}
          </p>
        </div>

        <dl class="kv summary-kv">
          <dt>预约日期</dt>
          <dd class="num">{{ formatDateLabel(date) }}</dd>
          <dt>已选时段</dt>
          <dd>
            <template v-if="selectedSlotLabels.length">
              <span v-for="lbl in selectedSlotLabels" :key="lbl" class="slot-chip num">{{ lbl }}</span>
            </template>
            <span v-else class="muted">尚未选择</span>
          </dd>
          <dt>审批流程</dt>
          <dd>提交后由实验室管理员审批</dd>
        </dl>


      </aside>
    </div>

    <template #footer>
      <button type="button" class="btn" @click="emit('close')">取消</button>
      <SakugaAction
        type="button"
        :disabled="submitting"
        @click="onSubmit"
      >
        <LoaderCircle v-if="submitting" class="spin" aria-hidden="true" />
        {{ submitting ? '提交中…' : '提交预约申请' }}
      </SakugaAction>
    </template>
  </BaseDialog>
</template>

<style scoped>
.booking-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 268px;
}
.booking-main {
  padding: 20px 24px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.booking-summary {
  padding: 20px;
  border-left: 1px solid var(--c-border);
  background: var(--c-surface-2);
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.date-strip {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
}
.date-pill {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 8px 4px;
  border: 1px solid var(--control-edge);
  border-radius: var(--r-sm);
  background: var(--control-fill);
  transition:
    border-color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}
.date-pill:hover {
  border-color: var(--c-primary-active);
  background: var(--control-hover);
}
.date-pill[aria-checked='true'] {
  border-color: var(--c-primary);
  background: var(--c-primary-active);
  color: white;
}
.date-pill__wk {
  font-size: 11px;
  color: var(--c-text-3);
}
.date-pill[aria-checked='true'] .date-pill__wk {
  color: white;
}
.date-pill__md {
  font-size: var(--fs-xs);
  font-weight: var(--fw-semibold);
}
.slot-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}
.slot-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}
.slot-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  padding: 10px 12px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-sm);
  background: var(--c-surface);
  text-align: left;
  transition:
    border-color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}
.slot-card.is-available {
  border-color: var(--control-edge);
  background: var(--control-fill);
}
.slot-card.is-available:not(.is-selected):hover {
  border-color: var(--c-primary);
  background: var(--c-primary-softer);
}
.slot-card.is-selected {
  border-color: var(--c-primary);
  background: var(--c-primary);
  color: var(--c-text-inverse);
}
.slot-card.is-selected .slot-card__state {
  color: var(--c-text-inverse);
}
.slot-card.is-reserved {
  background: var(--tone-blue-bg);
  border-color: var(--tone-blue-bd);
  color: var(--tone-blue);
}
.slot-card.is-in_use {
  background: var(--tone-violet-bg);
  border-color: var(--tone-violet-bd);
  color: var(--tone-violet);
}
.slot-card.is-unavailable {
  background: var(--c-surface-3);
  color: var(--c-text-3);
}
.slot-card:disabled {
  cursor: not-allowed;
}
.slot-card__time {
  font-size: var(--fs-sm);
  font-weight: var(--fw-semibold);
}
.slot-card__state {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
}
.slot-card__state svg {
  width: 13px;
  height: 13px;
}
.purpose-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.demo-result {
  display: flex;
  gap: 10px;
  padding: 12px 14px;
  border: 1px solid var(--tone-teal-bd);
  border-radius: var(--r-sm);
  background: var(--c-primary-softer);
  color: var(--c-primary-active);
  font-size: var(--fs-xs);
}
.demo-result svg {
  width: 18px;
  height: 18px;
  flex: none;
  margin-top: 2px;
}
.demo-result strong {
  display: block;
  font-size: var(--fs-sm);
}
.summary-device {
  padding-bottom: 14px;
  border-bottom: 1px solid var(--c-border);
}
.summary-device__code {
  font-size: var(--fs-xs);
  color: var(--c-primary-active);
}
.summary-device h3 {
  margin-top: 2px;
  font-size: var(--fs-md);
}
.summary-device__loc {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 6px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.summary-device__loc svg {
  width: 13px;
  height: 13px;
}
.summary-kv {
  grid-template-columns: 64px 1fr;
}
.slot-chip {
  display: inline-block;
  margin: 0 4px 4px 0;
  padding: 2px 7px;
  border-radius: var(--r-sm);
  background: var(--c-primary-active);
  color: white;
  font-size: var(--fs-xs);
  font-weight: var(--fw-medium);
}
.summary-demo {
  margin-top: auto;
  display: flex;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid var(--tone-amber-bd);
  border-radius: var(--r-sm);
  background: var(--tone-amber-bg);
  color: var(--tone-amber);
  font-size: var(--fs-xs);
  line-height: 1.5;
}
.summary-demo svg {
  width: 15px;
  height: 15px;
  flex: none;
  margin-top: 2px;
}
.spin {
  animation: spin 0.9s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
@media (max-width: 820px) {
  .booking-grid {
    grid-template-columns: 1fr;
  }
  .booking-summary {
    border-left: 0;
    border-top: 1px solid var(--c-border);
  }
}
.slot-card.is-available:not(.is-selected) .slot-card__state { color: var(--c-primary-active); }
.slot-card.is-reserved .slot-card__state{color:var(--tone-blue)}
.slot-card.is-in_use .slot-card__state{color:var(--tone-violet)}
.slot-card.is-unavailable .slot-card__state{color:var(--c-text-3)}
</style>
