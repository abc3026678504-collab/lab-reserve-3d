<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { Minus, Plus } from '@lucide/vue'
import type { Device, LabLayout } from '@/types/domain'
import { arrangePlan, cardHeight, cardWidth, planIcon } from './planLabels'

const props = defineProps<{
  layout: LabLayout
  devices: Device[]
  selectedId?: string | null
  statusLabel?: (device: Device) => string
  statusColor?: (device: Device) => string
  editing?: boolean
}>()
const emit = defineEmits<{ select: [id: string] }>()
const viewport = ref<HTMLElement>()
const width = ref(760),
  height = ref(380),
  zoom = ref(1),
  groupIndex = ref(0)
let observer: ResizeObserver | undefined
onMounted(() => {
  observer = new ResizeObserver(([entry]) => {
    width.value = Math.max(680, Math.floor(entry.contentRect.width))
    height.value = Math.max(280, Math.floor(entry.contentRect.height))
  })
  observer.observe(viewport.value!)
})
onBeforeUnmount(() => observer?.disconnect())
const plan = computed(() => arrangePlan(props.layout, props.devices, width.value, height.value))
const labels = computed(() => plan.value.groups[groupIndex.value] ?? [])
watch(
  [plan, () => props.selectedId],
  () => {
    const match = plan.value.groups.findIndex((group) =>
      group.some((label) => label.device.id === props.selectedId),
    )
    groupIndex.value = match < 0 ? 0 : match
  },
  { immediate: true },
)
function changeGroup(step: number) {
  const group = plan.value.groups[groupIndex.value + step]
  if (group) emit('select', group[0].device.id)
}
function nameSize(value: string) {
  const units = Array.from(shortName(value)).reduce(
    (sum, c) => sum + (c.charCodeAt(0) < 128 ? 0.58 : 1),
    0,
  )
  return Math.min(13, 118 / Math.max(1, units))
}
function shortName(value: string) {
  let units = 0,
    prefix = ''
  for (const glyph of value) {
    units += glyph.charCodeAt(0) < 128 ? 0.58 : 1
    if (units > 10.4) return prefix + '…'
    prefix += glyph
  }
  return prefix
}
</script>
<template>
  <div class="frame">
    <div class="scroll horizontal-scroll" ref="viewport">
      <svg
        class="drawing"
        :width="width * zoom"
        :height="height * zoom"
        :viewBox="`0 0 ${width} ${height}`"
        role="group"
        aria-label="实验室平面图，点击设备查看详情"
      >
        <g :transform="`translate(${width / 2} ${height / 2}) scale(${plan.scale})`"><slot /></g>
        <g aria-hidden="true" pointer-events="none">
          <line
            v-for="tag in labels"
            :key="tag.device.id"
            :x1="tag.start.x"
            :y1="tag.start.y"
            :x2="tag.end.x"
            :y2="tag.end.y"
            :class="['leader', { chosen: tag.device.id === selectedId }]"
          />
        </g>
        <g
          v-for="tag in labels"
          :key="'pin' + tag.device.id"
          aria-hidden="true"
          class="pin"
          :pointer-events="editing ? 'none' : 'auto'"
          :transform="`translate(${tag.start.x} ${tag.start.y})`"
          @click="emit('select', tag.device.id)"
        >
          <circle
            r="9"
            :fill="tag.device.id === selectedId ? 'var(--c-primary-active)' : '#fff'"
            stroke="#666b97"
            stroke-width="1.2"
          />
          <component
            :is="planIcon(tag.device.modelKind)"
            x="-6.3"
            y="-6.3"
            width="12.6"
            height="12.6"
            :color="tag.device.id === selectedId ? 'white' : '#414a72'"
          />
        </g>
        <g
          v-for="tag in labels"
          :key="tag.device.id"
          class="tag"
          :class="{ chosen: tag.device.id === selectedId }"
          tabindex="0"
          :transform="`translate(${tag.center.x} ${tag.center.y})`"
          role="button"
          :aria-label="
            [tag.device.name, tag.device.code, statusLabel?.(tag.device)].filter(Boolean).join('，')
          "
          :aria-pressed="selectedId === tag.device.id"
          @click="emit('select', tag.device.id)"
          @keydown.enter.prevent="emit('select', tag.device.id)"
          @keydown.space.prevent="emit('select', tag.device.id)"
        >
          <title>{{ tag.device.name }} · {{ tag.device.code }}</title>
          <rect
            :x="-cardWidth / 2"
            :y="-cardHeight / 2"
            :width="cardWidth"
            :height="cardHeight"
            rx="7"
          />
          <text x="-58" y="-3" class="name" :style="{ fontSize: nameSize(tag.device.name) + 'px' }">
            {{ shortName(tag.device.name) }}
          </text>
          <circle cx="-55" cy="10" r="3" :fill="statusColor?.(tag.device) || '#66857b'" />
          <text x="-47" y="13" class="state">{{ statusLabel?.(tag.device) || tag.device.code }}</text>
        </g>
      </svg>
    </div>
    <div class="controls" aria-label="平面图显示设置">
      <template v-if="plan.groups.length > 1">
        <button :disabled="!groupIndex" @click="changeGroup(-1)" aria-label="上一组设备">‹</button>
        <span>{{ groupIndex + 1 }}/{{ plan.groups.length }} 组</span>
        <button
          :disabled="groupIndex === plan.groups.length - 1"
          @click="changeGroup(1)"
          aria-label="下一组设备"
        >
          ›
        </button>
      </template>
      <button :disabled="zoom <= 1" aria-label="缩小平面图" title="缩小平面图" @click="zoom -= 0.25">
        <Minus />
      </button>
      <span>{{ Math.round(zoom * 100) }}%</span>
      <button :disabled="zoom >= 2" aria-label="放大平面图" title="放大平面图" @click="zoom += 0.25">
        <Plus />
      </button>
    </div>
  </div>
</template>
<style scoped>
.frame {
  width: 100%;
  height: 100%;
  min-height: 0;
  position: relative;
}
.scroll {
  width: 100%;
  height: 100%;
  overflow: auto;
  overscroll-behavior: contain;
}
.drawing {
  display: block;
}
.leader {
  stroke: #8a90a3;
  stroke-width: 1.25;
}
.leader.chosen {
  stroke: var(--c-primary);
  stroke-width: 2;
}
.tag,
.pin {
  cursor: pointer;
}
.tag rect {
  fill: #fffefa;
  stroke: var(--control-edge);
}
.tag .name {
  font-size: 13px;
  font-weight: 650;
  fill: var(--c-text);
}
.tag .state {
  font-size: 11px;
  fill: var(--c-text-2);
}
.tag.chosen rect,
.tag:hover rect,
.tag:focus-visible rect {
  fill: var(--c-primary-soft);
  stroke: var(--c-primary);
  stroke-width: 1.8;
}
.controls {
  position: absolute;
  right: 4px;
  bottom: -34px;
  display: flex;
  align-items: center;
  gap: 2px;
  font-size: 11px;
  background: #fffefa;
  border: 1px solid var(--c-border-strong);
  border-radius: 8px;
}
.controls button {
  display: grid;
  place-items: center;
  width: 28px;
  height: 26px;
  cursor: pointer;
  background: var(--control-fill);
  border: 1px solid var(--control-edge);
  border-radius: 6px;
  color: var(--control-ink);
}
.controls svg {
  width: 14px;
  height: 14px;
}
.controls button:disabled {
  background: var(--control-muted-fill);
  color: var(--control-muted-ink);
  border-color: #adb7b0;
}
</style>
