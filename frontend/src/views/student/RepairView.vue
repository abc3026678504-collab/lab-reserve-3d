<script setup lang="ts">
import { readableError } from '@/services/http'
import { usePage } from '@/composables/usePage'
import PageControls from '@/components/common/PageControls.vue'

import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import {
  CircleExclamationPoint,
  ClipboardList,
  ImagePlus,
  Info,
  LoaderCircle,
  Wrench,
  X,
} from '@lucide/vue'
import type { Device, Laboratory, RepairSeverity } from '@/types/domain'

import { REPAIR_SEVERITY, REPAIR_STATUS } from '@/constants/status'
import { listDevices, listLaboratories, listRepairs, upload, submitRepair } from '@/services'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { useToast } from '@/composables/useToast'

const route = useRoute()
const toast = useToast()

const laboratories = ref<Laboratory[]>([])
const devices = ref<Device[]>([])
const {
  records: myTickets,
  page,
  pages,
  total,
  loading,
  error: listError,
  refresh,
} = usePage((page) => listRepairs(true, { page, size: 5 }))
const title = ref('')

const selectedLabId = ref<string>('lab-a201')
const selectedDeviceId = ref<string>('')
const severity = ref<RepairSeverity>('MEDIUM')
const description = ref('')
const attachments = ref<{ name: string; size: string; url: string; file: File; uploaded?: string }[]>([])
const errorMsg = ref<string | null>(null)
const submitting = ref(false)

const labDevices = computed(() => devices.value.filter((d) => d.laboratoryId === selectedLabId.value))

const SEVERITIES: RepairSeverity[] = ['LOW', 'MEDIUM', 'HIGH']

onMounted(async () => {
  const [labs, devs] = await Promise.all([listLaboratories(), listDevices()])
  laboratories.value = labs
  devices.value = devs

  const qDev = typeof route.query.deviceId === 'string' ? route.query.deviceId : ''
  const target = devs.find((d) => d.id === qDev)
  if (target) {
    selectedLabId.value = target.laboratoryId
    selectedDeviceId.value = target.id
  } else {
    selectedLabId.value = labs[0]?.id ?? 'lab-a201'
    selectedDeviceId.value = devs.find((d) => d.laboratoryId === selectedLabId.value)?.id ?? ''
  }
})

function onLabChange() {
  selectedDeviceId.value = labDevices.value[0]?.id ?? ''
}

function onFilesPicked(e: Event) {
  const input = e.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  if (
    files.length + attachments.value.length > 3 ||
    files.some((f) => f.size > 5 * 1024 * 1024 || !/\.(png|jpe?g)$/i.test(f.name))
  ) {
    errorMsg.value = '请选择 PNG 或 JPEG 图片，每张至多 5 MB，一次最多三张。'
    input.value = ''
    return
  }
  errorMsg.value = null
  for (const f of files) {
    attachments.value.push({
      name: f.name,
      file: f,
      size: `${Math.max(1, Math.round(f.size / 1024))} KB`,
      url: URL.createObjectURL(f),
    })
  }
  input.value = ''
}

function removeAttachment(idx: number) {
  const [removed] = attachments.value.splice(idx, 1)
  if (removed) URL.revokeObjectURL(removed.url)
}

onBeforeUnmount(() => {
  for (const a of attachments.value) URL.revokeObjectURL(a.url)
})

async function onSubmit() {
  if (submitting.value) return
  if (!title.value.trim()) {
    errorMsg.value = '请填写故障标题。'
    return
  }
  if (!selectedDeviceId.value) {
    errorMsg.value = '请选择出现故障的设备。'
    return
  }
  if (description.value.trim().length < 6) {
    errorMsg.value = '请描述故障现象（不少于 6 个字），方便管理员判断处理方式。'
    return
  }
  errorMsg.value = null
  submitting.value = true
  try {
    const urls: string[] = []
    for (const attachment of attachments.value) {
      attachment.uploaded ??= await upload(attachment.file)
      urls.push(attachment.uploaded)
    }
    await submitRepair({
      deviceId: selectedDeviceId.value,
      title: title.value.trim(),
      severity: severity.value,
      description: description.value.trim(),
      attachments: urls,
    })
    title.value = ''
    description.value = ''
    while (attachments.value.length) removeAttachment(0)
    toast.show({ kind: 'info', title: '报修已提交' })
    if (page.value === 1) await refresh()
    else page.value = 1
  } catch (e) {
    errorMsg.value = readableError(e)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="repair-grid">
    <!-- 左：报修表单 -->
    <section class="panel">
      <div class="panel__header">
        <div class="panel__title">
          <Wrench aria-hidden="true" />
          <span>提交设备报修</span>
        </div>
      </div>

      <form class="repair-form" @submit.prevent="onSubmit">
        <div class="info-bar entity-glass entity-accent tone-info" role="note">
          <Info aria-hidden="true" />
          <span>提交报修后将生成待确认工单；仅在管理员核实故障并确认维修后，设备才会转为“维护中”。</span>
        </div>

        <div class="form-row">
          <div class="field">
            <label class="field__label" for="repair-lab">所属实验室</label>
            <select id="repair-lab" v-model="selectedLabId" class="select" @change="onLabChange">
              <option v-for="lab in laboratories" :key="lab.id" :value="lab.id">
                {{ lab.name }} {{ lab.room }}
              </option>
            </select>
          </div>

          <div class="field">
            <label class="field__label" for="repair-device">故障设备<span class="req">*</span></label>
            <select id="repair-device" v-model="selectedDeviceId" class="select">
              <option v-for="d in labDevices" :key="d.id" :value="d.id">
                {{ d.name }}（{{ d.code }}）
              </option>
            </select>
          </div>
        </div>

        <div class="field">
          <span class="field__label">影响程度<span class="req">*</span></span>
          <div class="severity-grid" role="radiogroup" aria-label="故障影响程度">
            <button
              v-for="sev in SEVERITIES"
              :key="sev"
              type="button"
              role="radio"
              class="sev-card" data-glass="card"
              :aria-checked="severity === sev"
              @click="severity = sev"
            >
              <StatusBadge :view="REPAIR_SEVERITY[sev]" size="sm" />
              <p>{{ REPAIR_SEVERITY[sev].description }}</p>
            </button>
          </div>
        </div>

        <div class="field">
          <label class="field__label" for="repair-title">故障标题 *</label><input id="repair-title" v-model="title" class="input" required maxlength="160">
          <label class="field__label" for="repair-desc">故障现象描述<span class="req">*</span></label>
          <textarea
            id="repair-desc"
            v-model="description"
            class="textarea"
            :class="{ 'is-invalid': errorMsg }"
            rows="4"
            maxlength="300"
            placeholder="请说明异常现象、报错信息或复现步骤（例如：开机后屏幕无信号、报错代码 E-12 等）"
            @input="errorMsg = null"
          ></textarea>
          <div class="desc-foot">
            <span v-if="errorMsg" class="field__error" role="alert">
              <CircleExclamationPoint aria-hidden="true" />{{ errorMsg }}
            </span>
            <span v-else class="field__hint">尽量具体，有助于管理员提前准备耗材或备件</span>
            <span class="field__hint num">{{ description.length }}/300</span>
          </div>
        </div>

        <div class="field">
          <span class="field__label">现场照片（可选，PNG / JPEG）</span>
          <div class="upload-row">
            <label v-if="attachments.length < 3" class="upload-box">
              <ImagePlus aria-hidden="true" />
              <span>添加图片</span>
              <small>最多 3 张 · 每张至多 5 MB</small>
              <input type="file" accept="image/png,image/jpeg" multiple class="sr-only" @change="onFilesPicked" />
            </label>

            <div v-for="(file, idx) in attachments" :key="file.url" class="thumb">
              <img :src="file.url" :alt="file.name" />
              <div class="thumb__meta">
                <span>{{ file.name }}</span>
                <small>{{ file.size }}</small>
              </div>
              <button
                type="button"
                class="thumb__remove"
                aria-label="移除图片"
                @click="removeAttachment(idx)"
              >
                <X />
              </button>
            </div>
          </div>
        </div>



        <div class="form-actions">
          <button type="submit" class="btn action-sweep btn--primary" :disabled="submitting">
            <LoaderCircle v-if="submitting" class="spin" aria-hidden="true" />
            {{ submitting ? '提交中…' : '提交报修单' }}
          </button>
        </div>
      </form>
    </section>

    <!-- 右：我的报修记录与进度 -->
    <section class="panel">
      <div class="panel__header">
        <div class="panel__title">
          <ClipboardList aria-hidden="true" />
          <span>我的报修进度</span>
        </div>
        <span class="muted num" style="font-size: 12px">{{ total }} 条</span>
      </div>

      <div v-if="listError" class="panel__body" role="alert">{{ listError }} <button class="btn" @click="refresh">重新加载报修记录</button></div>
      <div v-else-if="loading" class="panel__body" aria-busy="true">
        <div v-for="i in 2" :key="i" class="skeleton" style="height: 120px; margin-bottom: 12px"></div>
      </div>

      <EmptyState
        v-else-if="myTickets.length === 0"
        :icon="ClipboardList"
        title="暂无报修记录"
        description="您提交的故障工单会显示在这里并同步处理进度。"
        compact
      />

      <div v-else v-spring-list class="ticket-list">
        <article v-for="item in myTickets" :key="item.ticket.id" class="ticket-card">
          <div class="ticket-card__head">
            <div>
              <span class="mono muted" style="font-size: 11px">{{ item.ticket.id }}</span>
              <h3>{{ item.ticket.title ?? item.device.name }}</h3>
              <p class="ticket-card__dev">
                {{ item.device.name }} · {{ item.laboratory.room }}
              </p>
            </div>
            <StatusBadge :view="REPAIR_STATUS[item.ticket.status]" />
          </div>

          <p class="ticket-card__desc">{{ item.ticket.description }}</p><a v-for="url in item.ticket.attachments" :key="url" :href="url" target="_blank" rel="noopener"><img :src="url" width="96" alt="故障现场照片"></a>

          <ol v-if="item.ticket.timeline?.length" class="timeline entity-glass entity-accent tone-neutral">
            <li v-for="(step, idx) in item.ticket.timeline" :key="idx">
              <span class="timeline__dot" aria-hidden="true"></span>
              <div class="timeline__body">
                <div class="timeline__top">
                  <strong>{{ step.label }}</strong>
                  <span class="num muted">{{ step.at }}</span>
                </div>
                <p v-if="step.note">{{ step.note }}</p>
              </div>
            </li>
          </ol>
        </article>
      </div>
    <PageControls :page="page" :pages="pages" :total="total" @change="page=$event" />
    </section>
  </div>
</template>

<style scoped>
.repair-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(320px, 0.9fr);
  gap: 16px;
  align-items: start;
}
.repair-form {
  padding: 18px 20px 22px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.info-bar {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid var(--tone-blue-bd);
  border-radius: var(--r-sm);
  background: var(--tone-blue-bg);
  color: var(--tone-blue);
  font-size: var(--fs-xs);
}
.info-bar svg {
  width: 15px;
  height: 15px;
  flex: none;
  margin-top: 2px;
}
.form-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.severity-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}
.sev-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  padding: 10px 12px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-sm);
  background: var(--c-surface-2);
  text-align: left;
  transition:
    border-color var(--dur-fast) var(--ease),
    background-color var(--dur-fast) var(--ease);
}
.sev-card:hover {
  border-color: var(--c-border-strong);
}
.sev-card[aria-checked='true'] {
  border-color: var(--c-primary);
  background: var(--c-primary-softer);
}
.sev-card p {
  font-size: 11px;
  color: var(--c-text-3);
}
.desc-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.upload-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.upload-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  width: 132px;
  height: 92px;
  border: 1px dashed var(--control-edge);
  border-radius: var(--r-sm);
  background: var(--c-surface-2);
  color: var(--c-text-2);
  font-size: var(--fs-xs);
  cursor: pointer;
}
.upload-box:hover {
  border-color: var(--c-primary);
  color: var(--c-primary);
}
.upload-box svg {
  width: 18px;
  height: 18px;
}
.upload-box small {
  font-size: 10px;
  color: var(--c-text-3);
}
.thumb {
  position: relative;
  display: flex;
  flex-direction: column;
  width: 132px;
  height: 92px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-sm);
  overflow: hidden;
  background: var(--c-surface-2);
}
.thumb img {
  width: 100%;
  height: 58px;
  object-fit: cover;
}
.thumb__meta {
  padding: 3px 6px;
  font-size: 10px;
  line-height: 1.25;
}
.thumb__meta span {
  display: block;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.thumb__meta small {
  color: var(--c-text-3);
}
.thumb__remove {
  position: absolute;
  top: 4px;
  right: 4px;
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border: 0;
  border-radius: 50%;
  background: rgba(34, 39, 43, 0.72);
  color: #fff;
}
.thumb__remove svg {
  width: 12px;
  height: 12px;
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
.form-actions {
  display: flex;
  justify-content: flex-end;
}
.ticket-list {
  display: flex;
  flex-direction: column;
}
.ticket-card {
  padding: 16px 18px;
  border-bottom: 1px solid var(--c-border);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.ticket-card:last-child {
  border-bottom: 0;
}
.ticket-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}
.ticket-card__head h3 {
  font-size: var(--fs-md);
}
.ticket-card__dev {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
.ticket-card__desc {
  font-size: var(--fs-xs);
  color: var(--c-text-2);
}
.timeline {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px 12px 10px 14px;
  border-radius: var(--r-sm);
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
.timeline__body p {
  font-size: 11px;
  color: var(--c-text-3);
}
.spin {
  animation: spin 0.9s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
@media (max-width: 1120px) {
  .repair-grid {
    grid-template-columns: 1fr;
  }
}
</style>
