<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import { readableError } from '@/services/http'
import { useRoute, useRouter } from 'vue-router'
import { Box, CalendarDays, Clock, Grid2x2, ListFilter } from '@lucide/vue'
import type {
  Device,
  DeviceAvailability,
  LabLayout,
  Laboratory,
  SlotStatus,
  TimeSlot,
} from '@/types/domain'
import { SCENE_LEGEND_ORDER, SCENE_STATUS, toSceneStatus } from '@/constants/status'
import {
  getDeviceAvailability,
  getLabLayout,
  bookingWindow,
  listPlacedDevices,
  listLabSlotOccupancy,
  listLaboratories,
  listTimeSlots,
} from '@/services'
import LabScene3D from '@/components/lab/LabScene3D.vue'
import LabPlanFallback from '@/components/lab/LabPlanFallback.vue'
import DeviceDetailPanel from '@/components/lab/DeviceDetailPanel.vue'
import ReservationModal from '@/components/lab/ReservationModal.vue'
import { formatDateLabel } from '@/utils/date'

const route = useRoute()
const router = useRouter()

const laboratories = ref<Laboratory[]>([])
const timeSlots = ref<TimeSlot[]>([])
const bookingDates = ref<string[]>([])

const activeLab = computed(() =>
  laboratories.value.find((lab) => lab.id === route.query.labId) ?? laboratories.value[0] ?? null,
)
const activeLabId = computed(() => activeLab.value?.id)
const selectedDate = ref('')
const activeSlotId = ref('')
const activeCategory = ref<string>('ALL')
const webglError = ref<string | null>(null)
const viewMode = computed(() => webglError.value || route.query.view === 'plan' ? 'plan' : '3d')

const layout = ref<LabLayout | null>(null)
const devices = ref<Device[]>([])
const occupancy = ref<Record<string, SlotStatus>>({})
const availability = ref<DeviceAvailability | null>(null)
const availabilityLoading = ref(false)
const loadingLab = ref(true)
const roomError = ref('')
const availabilityError = ref('')

// 预约弹窗
const bookingOpen = ref(false)
const bookingInitialSlotId = ref<string | undefined>(undefined)

const selectedDevice = computed(() =>
  devices.value.find((device) => device.id === route.query.deviceId) ?? devices.value[0] ?? null,
)
const selectedDeviceId = computed(() => selectedDevice.value?.id ?? null)

function selectLab(id: string) {
  if (id === activeLabId.value) return
  void router.push({ name: 'lab', query: { ...route.query, labId: id, deviceId: undefined }, hash: route.hash })
}

function selectDevice(id: string) {
  if (id === route.query.deviceId) return
  void router.replace({ name: 'lab', query: { ...route.query, labId: activeLabId.value, deviceId: id }, hash: route.hash })
}

function setView(view: 'plan' | '3d') {
  void router.replace({ name: 'lab', query: { ...route.query, view }, hash: route.hash })
}

const categories = computed(() => {
  const set = new Set(devices.value.map((d) => d.category))
  return ['ALL', ...Array.from(set)]
})

const filteredDevices = computed(() =>
  activeCategory.value === 'ALL'
    ? devices.value
    : devices.value.filter((d) => d.category === activeCategory.value),
)

let labRequest = 0
async function loadLab(labId: string) {
  const request = ++labRequest
  loadingLab.value = true
  roomError.value = ''
  devices.value = []
  layout.value = null
  activeCategory.value = 'ALL'
  occupancy.value = {}
  bookingOpen.value = false
  try {
    const [lay, devs] = await Promise.all([getLabLayout(labId), listPlacedDevices(labId)])
    if (request !== labRequest) return
    layout.value = lay
    devices.value = devs
    await refreshOccupancy()
  } catch (cause) {
    if (request === labRequest) roomError.value = readableError(cause)
  } finally {
    if (request === labRequest) loadingLab.value = false
  }
}

async function refreshOccupancy() {
  const lab = activeLabId.value,
    date = selectedDate.value,
    slot = activeSlotId.value
  if (!lab) return
  const isCurrent = () =>
    lab === activeLabId.value && date === selectedDate.value && slot === activeSlotId.value
  try {
    const result = await listLabSlotOccupancy(lab, date, slot)
    if (isCurrent()) occupancy.value = result
  } catch (cause) {
    if (isCurrent()) roomError.value = readableError(cause)
  }
}

async function refreshAvailability() {
  const deviceId = selectedDeviceId.value,
    date = selectedDate.value
  const isCurrent = () => deviceId === selectedDeviceId.value && date === selectedDate.value
  availability.value = null
  availabilityError.value = ''
  availabilityLoading.value = !!deviceId
  if (!deviceId) return
  try {
    const result = await getDeviceAvailability(deviceId, date)
    if (isCurrent()) availability.value = result
  } catch (cause) {
    if (isCurrent()) availabilityError.value = readableError(cause)
  } finally {
    if (isCurrent()) availabilityLoading.value = false
  }
}

async function initialize() {
  loadingLab.value = true
  roomError.value = ''
  try {
    const [labs, slots, booking] = await Promise.all([
      listLaboratories(),
      listTimeSlots(),
      bookingWindow(),
    ])
    if (!labs.length || !slots.length || !booking.dates.length) {
      roomError.value = '暂时没有开放的实验室或预约时段，请稍后再来。'
      return
    }
    bookingDates.value = booking.dates
    selectedDate.value = booking.dates[0]
    const time = booking.serverTime.slice(11, 16)
    activeSlotId.value = (slots.find((slot) => slot.endTime > time) ?? slots[0]).id
    timeSlots.value = slots
    laboratories.value = labs
  } catch (cause) {
    roomError.value = readableError(cause)
  } finally {
    if (!activeLabId.value) loadingLab.value = false
  }
}
onMounted(initialize)

function changeCategory(category: string) {
  activeCategory.value = category
  const visible = filteredDevices.value
  if (visible.length && !visible.some((device) => device.id === selectedDeviceId.value)) {
    selectDevice(visible[0].id)
  }
}
watch(selectedDevice, (device) => {
  if (device && activeCategory.value !== 'ALL' && device.category !== activeCategory.value) {
    activeCategory.value = 'ALL'
  }
})
watch(activeLabId, (id) => {
  if (id && route.name === 'lab') void loadLab(id)
}, { flush: 'sync' })

watch([selectedDate, activeSlotId], () => {
  if (layout.value) refreshOccupancy()
})

watch([selectedDeviceId, selectedDate], () => {
  refreshAvailability()
})

function onWebglFailed(reason: string) {
  webglError.value = reason
  setView('plan')
}

function openBooking(device: Device, initialSlotId?: string) {
  if (selectedDeviceId.value !== device.id) selectDevice(device.id)
  bookingInitialSlotId.value = initialSlotId
  bookingOpen.value = true
}

function closeBooking() {
  bookingOpen.value = false
  void refreshAvailability()
  void refreshOccupancy()
}

function goRepair(device: Device) {
  router.push({ path: '/my/repairs', query: { deviceId: device.id } })
}

function statusDotColor(dev: Device): string {
  return SCENE_STATUS[toSceneStatus(dev.status, occupancy.value[dev.id])].color
}
</script>

<template>
  <div class="space-page">
    <!-- 顶部控制条 -->
    <div class="space-bar panel">
      <div class="space-bar__group">
        <div class="segmented room-tabs" role="tablist" aria-label="选择实验室">
          <button
            v-for="lab in laboratories"
            :key="lab.id"
            type="button"
            role="tab"
            class="segmented__item"
            :aria-selected="lab.id === activeLabId"
            @click="selectLab(lab.id)"
          >
            {{ lab.name }}
            <span class="mono lab-room">{{ lab.room }}</span>
          </button>
        </div>
      </div>

      <div class="space-bar__group space-bar__filters">
        <label class="inline-field">
          <CalendarDays aria-hidden="true" />
          <span class="sr-only">查看日期</span>
          <select v-model="selectedDate" class="select select--compact" aria-label="查看日期">
            <option v-for="d in bookingDates" :key="d" :value="d">
              {{ formatDateLabel(d) }}{{ d === bookingDates[0] ? '（今天）' : '' }}
            </option>
          </select>
        </label>

        <label class="inline-field">
          <Clock aria-hidden="true" />
          <span class="sr-only">查看时段</span>
          <select v-model="activeSlotId" class="select select--compact" aria-label="查看时段">
            <option v-for="s in timeSlots" :key="s.id" :value="s.id">
              {{ s.startTime }}–{{ s.endTime }}
            </option>
          </select>
        </label>

        <label class="inline-field">
          <ListFilter aria-hidden="true" />
          <span class="sr-only">设备类型</span>
          <select :value="activeCategory" @change="changeCategory(($event.target as HTMLSelectElement).value)" class="select select--compact" aria-label="筛选设备类型">
            <option value="ALL">全部类型（{{ devices.length }}）</option>
            <option v-for="cat in categories.slice(1)" :key="cat" :value="cat">{{ cat }}</option>
          </select>
        </label>


      </div>
    </div>

    <!-- 主工作区：左侧 3D 场景 + 设备速选条，右侧设备详情 -->
    <div class="space-grid">
      <div class="stage-col">
        <div class="stage panel">
          <div v-if="roomError" class="panel__body" role="alert">{{ roomError }} <button class="btn" @click="activeLabId ? loadLab(activeLabId) : initialize()">重新加载实验室</button></div>
          <div v-else-if="loadingLab || !layout" class="stage__loading" aria-busy="true">
            <div class="skeleton" style="width: 100%; height: 100%"></div>
          </div>

          <template v-else>
            <LabScene3D
              v-if="viewMode === '3d'"
              :layout="layout"
              :devices="devices"
              :occupancy="occupancy"
              :selected-id="selectedDeviceId"
              :active-category="activeCategory"
              @select="selectDevice($event)"
              @webgl-failed="onWebglFailed"
            />
            <LabPlanFallback
              v-else
              :layout="layout"
              :devices="devices"
              :occupancy="occupancy"
              :selected-id="selectedDeviceId"
              :active-category="activeCategory"
              :fallback-reason="webglError"
              @select="selectDevice($event)"
            />

            <div class="segmented view-lens" data-glass="rim" v-glass-light :data-plan="viewMode === 'plan'" role="group" aria-label="切换空间视图">
          <button
            type="button"
            class="segmented__item"
            :aria-pressed="viewMode === '3d'"
            :disabled="!!webglError"
            :title="webglError ?? '三维空间视角'"
            @click="setView('3d')"
          >
            <Box aria-hidden="true" />3D
          </button>
          <button
            type="button"
            class="segmented__item"
            :aria-pressed="viewMode === 'plan'"
            @click="setView('plan')"
          >
            <Grid2x2 aria-hidden="true" />平面
          </button>
        </div>
            <!-- 左上角实验室简介条 -->
            <div v-if="activeLab" class="stage-meta" data-glass="card" v-glass-light>
              <strong>{{ activeLab.name }}</strong>
              <span>{{ activeLab.building }} · {{ activeLab.room }}　{{ devices.length }} 台设备</span>
            </div>

            <!-- 左下角状态图例 -->
            <div class="stage-legend" :class="{'plan-legend': viewMode === 'plan'}" data-glass="rim" v-glass-light aria-label="设备状态图例">
              <span v-for="st in SCENE_LEGEND_ORDER" :key="st" class="legend-item">
                <i class="legend-dot" :style="{ background: SCENE_STATUS[st].color }"></i>
                <span>{{ SCENE_STATUS[st].label }}</span>
              </span>
            </div>
          </template>
        </div>

        <!-- 底部设备速选列表（便于键盘操作与快速切换） -->
        <div class="quick-strip panel" aria-label="实验室设备快速切换">
          <div class="quick-strip__list">
            <button
              v-for="dev in filteredDevices"
              :key="dev.id"
              type="button"
              class="quick-chip" data-glass="card" v-glass-light
              :class="{ 'is-selected': dev.id === selectedDeviceId }"
              @click="selectDevice(dev.id)"
            >
              <i class="legend-dot" :style="{ background: statusDotColor(dev) }"></i>
              <span class="quick-chip__name">{{ dev.name }}</span>
              <span class="mono quick-chip__code">{{ dev.code.split('-').slice(1).join('-') }}</span>
            </button>
          </div>
        </div>
      </div>

      <DeviceDetailPanel
        :device="selectedDevice"
        :availability="availability"
        :availability-loading="availabilityLoading"
        :availability-error="availabilityError"
        @retry="refreshAvailability"
        :time-slots="timeSlots"
        :selected-date="selectedDate"
        :active-slot-id="activeSlotId"
        @reserve="openBooking"
        @report-repair="goRepair"
      />
    </div>

    <ReservationModal
      :open="bookingOpen"
      :device="selectedDevice"
      :laboratory="activeLab"
      :time-slots="timeSlots"
      :initial-date="selectedDate"
      :initial-slot-id="bookingInitialSlotId"
      :booking-dates="bookingDates"
      @close="closeBooking"
    />
  </div>
</template>

<style scoped>
.space-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
  height: calc(100vh - var(--topbar-h) - 48px);
  min-height: 600px;
}
.space-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 10px 14px;
}
.space-bar__group {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.room-tabs { display: flex; flex-wrap: wrap; height: auto; max-width: 100%; }
.room-tabs .segmented__item { min-height: 32px; }
.lab-room {
  font-size: 11px;
  color: var(--c-text-3);
}
.room-tabs [aria-selected='true'] .lab-room { color: inherit; }
.inline-field {
  position: relative;
  display: inline-flex;
  align-items: center;
}
.inline-field svg {
  position: absolute;
  left: 9px;
  width: 14px;
  height: 14px;
  color: var(--c-text-3);
  pointer-events: none;
}
.select--compact {
  width: auto;
  min-height: 32px;
  padding: 4px 10px 4px 28px;
  font-size: var(--fs-xs);
}
.space-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr) var(--detail-w);
  gap: 14px;
}
.stage-col {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
  min-height: 0;
}
.stage {
  position: relative;
  flex: 1;
  min-height: 400px;
  overflow: hidden;
}
.stage__loading {
  width: 100%;
  height: 100%;
  padding: 16px;
}
.stage-meta {
  position: absolute;
  top: 12px;
  left: 12px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-pill);
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(4px);
  font-size: var(--fs-xs);
  color: var(--c-text-2);
  pointer-events: none;
}
.stage-meta svg {
  width: 14px;
  height: 14px;
  color: var(--c-primary);
}
.stage-meta__sep {
  color: var(--c-border-strong);
}
.stage-legend {
  position: absolute;
  left: 12px;
  bottom: 12px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  padding: 6px 12px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-pill);
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(4px);
  font-size: 11px;
  color: var(--c-text-2);
}
.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: none;
}
.quick-strip {
  padding: 8px 10px;
}
.quick-strip__list {
  display: flex;
  align-items: center;
  gap: 6px;
  overflow-x: auto;
  padding-bottom: 2px;
}
.quick-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 10px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-sm);
  background: var(--c-surface-2);
  font-size: var(--fs-xs);
  white-space: nowrap;
  transition:
    border-color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}
.quick-chip:hover {
  border-color: var(--c-border-strong);
  background: var(--c-surface);
}
.quick-chip.is-selected {
  border-color: var(--c-primary);
  color: var(--c-primary-active);
  font-weight: var(--fw-medium);
}
.quick-chip__code {
  font-size: 11px;
  color: var(--c-text-3);
}
@media (max-width: 1399px) {
  .space-page {
    height: calc(100vh - var(--topbar-h) - 40px);
    min-height: 540px;
  }
  .space-grid {
    grid-template-columns: minmax(0, 1fr) 336px;
  }
}
@media (max-width: 1080px) {
  .space-page {
    height: auto;
  }
  .space-grid {
    grid-template-columns: 1fr;
  }
  .stage {
    height: 440px;
  }
}
.space-bar{background:transparent;box-shadow:none;border:0;border-radius:0;padding:0 0 2px}.stage{border-radius:22px}.stage-meta{top:18px;left:20px;display:grid;gap:2px;border:0;border-radius:0;padding:0;background:transparent;backdrop-filter:none}.stage-meta strong{font-size:20px;letter-spacing:-.035em;color:var(--c-text)}.stage-meta span{font-size:12px}.stage-legend{max-width:calc(100% - 24px)}.quick-strip{box-shadow:none;background:transparent;border:0;padding:2px 0}.quick-chip{height:34px;background:white}.quick-chip.is-selected .legend-dot{outline:1px solid white}
@media(max-width:1080px){.stage{flex:none;height:clamp(320px,55vw,530px);min-height:0}.stage-col,.space-grid,.space-bar__group{min-width:0}.space-grid{flex:none}.stage-legend{bottom:8px;gap:4px 8px}.space-bar__filters{gap:6px}.space-bar .segmented__item{padding:0 8px}}
@media(max-width:600px){.lab-room{display:none}.stage-meta{top:10px;left:12px}.stage-meta strong{font-size:15px}.stage-meta span{font-size:10px}.space-bar__group .segmented{max-width:100%}}
.view-lens {position:absolute;right:14px;top:14px;display:grid;grid-template-columns:repeat(2,60px);padding:4px;border-radius:99px;gap:0;isolation:isolate}
.view-lens::before {content:'';position:absolute;inset:4px auto 4px 4px;width:60px;background:var(--c-primary-active);border-radius:inherit;box-shadow:inset 0 1px 1px white,0 1px 4px #364b4838;transition:transform var(--dur-slow) var(--ease)}
.view-lens[data-plan="true"]::before{transform:translateX(100%)}
.view-lens .segmented__item{z-index:1;justify-content:center;background:transparent;box-shadow:none;border-radius:99px;padding:0}
.view-lens .segmented__item[aria-pressed="true"]{color:white;background:transparent;box-shadow:none}
@media(max-width:600px){.view-lens{top:8px;right:8px;grid-template-columns:repeat(2,46px)}.view-lens::before{width:46px}.view-lens .segmented__item svg{display:none}}
.stage-meta{padding:9px 14px;border-radius:15px}
.quick-chip.is-selected .quick-chip__code{color:var(--c-primary-active)}
.quick-strip {background:linear-gradient(112deg,#c4dfd7,#e2eaec 65%,#d5dfed);border-radius:14px;padding:6px}
@media(max-width:600px){.stage-meta{padding:6px 8px}}
@media(max-width:700px){.plan-legend{display:none}}
</style>
