<script setup lang="ts">
import { computed } from 'vue'
import { Info } from '@lucide/vue'
import type { Device, LabLayout, SlotStatus } from '@/types/domain'
import { SCENE_STATUS, toSceneStatus } from '@/constants/status'

/**
 * 实验室二维平面分布图。
 * 既作为 WebGL 不可用时的自动降级视图，也可供用户手动切换查看平面布局。
 */
const props = defineProps<{
  layout: LabLayout
  devices: Device[]
  occupancy: Record<string, SlotStatus>
  selectedId: string | null
  activeCategory: string
  fallbackReason?: string | null
}>()

const emit = defineEmits<{ select: [deviceId: string] }>()

const PAD = 1.2
const viewBox = computed(() => {
  const { width: w, depth: d } = props.layout
  return `${-w / 2 - PAD} ${-d / 2 - PAD} ${w + PAD * 2} ${d + PAD * 2}`
})

function deviceColor(dev: Device): string {
  return SCENE_STATUS[toSceneStatus(dev.status, props.occupancy[dev.id])].color
}

function deviceStatusLabel(dev: Device): string {
  return SCENE_STATUS[toSceneStatus(dev.status, props.occupancy[dev.id])].label
}

function matchesFilter(dev: Device): boolean {
  return !props.activeCategory || props.activeCategory === 'ALL' || dev.category === props.activeCategory
}
</script>

<template>
  <div class="plan">
    <div v-if="fallbackReason" class="plan__banner" role="status">
      <Info aria-hidden="true" />
      <span>{{ fallbackReason }}</span>
    </div>

    <svg class="plan__svg" :viewBox="viewBox" role="img" aria-label="实验室平面设备分布图">
      <!-- 房间地板与网格 -->
      <defs>
        <pattern id="plan-grid" width="1" height="1" patternUnits="userSpaceOnUse">
          <path d="M 1 0 L 0 0 0 1" fill="none" stroke="#e3e1da" stroke-width="0.03" />
        </pattern>
      </defs>

      <rect
        :x="-layout.width / 2"
        :y="-layout.depth / 2"
        :width="layout.width"
        :height="layout.depth"
        fill="#faf9f6"
        stroke="#8d9398"
        stroke-width="0.12"
        rx="0.08"
      />
      <rect
        :x="-layout.width / 2"
        :y="-layout.depth / 2"
        :width="layout.width"
        :height="layout.depth"
        fill="url(#plan-grid)"
      />

      <!-- 窗户（北墙） -->
      <g v-for="wx in layout.windows" :key="`win-${wx}`">
        <line
          :x1="wx - 1.1"
          :y1="-layout.depth / 2"
          :x2="wx + 1.1"
          :y2="-layout.depth / 2"
          stroke="#7eb2bd"
          stroke-width="0.18"
        />
      </g>

      <!-- 入口门（西墙） -->
      <line
        :x1="-layout.width / 2"
        :y1="layout.doorZ - 0.55"
        :x2="-layout.width / 2"
        :y2="layout.doorZ + 0.55"
        stroke="#faf9f6"
        stroke-width="0.18"
      />
      <text
        :x="-layout.width / 2 - 0.25"
        :y="layout.doorZ + 0.1"
        text-anchor="end"
        font-size="0.34"
        fill="#848a8f"
      >
        入口
      </text>

      <!-- 家具轮廓 -->
      <g v-for="(item, idx) in layout.items" :key="idx" :transform="`translate(${item.x}, ${item.z}) rotate(${-((item.rotationY ?? 0) * 180) / Math.PI})`">
        <rect
          v-if="item.kind === 'BENCH' || item.kind === 'DESK'"
          :x="-(item.w ?? 1.6) / 2"
          :y="-(item.d ?? 0.8) / 2"
          :width="item.w ?? 1.6"
          :height="item.d ?? 0.8"
          :fill="item.kind === 'BENCH' ? '#eceae4' : '#efe7d8'"
          stroke="#c9c5ba"
          stroke-width="0.04"
          rx="0.06"
        />
        <rect
          v-else-if="item.kind === 'CABINET' || item.kind === 'SHELF' || item.kind === 'SINK'"
          x="-0.45"
          y="-0.22"
          width="0.9"
          height="0.44"
          fill="#e7e5df"
          stroke="#c9c5ba"
          stroke-width="0.04"
          rx="0.04"
        />
        <rect v-else-if="item.kind === 'WHITEBOARD'" x="-1.1" y="-0.05" width="2.2" height="0.1" fill="#bdcccd" />
        <circle v-else-if="item.kind === 'CHAIR'" r="0.25" fill="#dddfd9" stroke="#a4ada9" stroke-width=".04"/>
        <circle v-else-if="item.kind === 'PLANT'" r="0.28" fill="#d5e4d1" stroke="#9ab894" stroke-width="0.04" />
      </g>

      <!-- 设备节点 -->
      <g
        v-for="dev in devices"
        :key="dev.id"
        class="plan-node"
        :class="{ 'is-selected': dev.id === selectedId, 'is-dimmed': !matchesFilter(dev) }"
        :transform="`translate(${dev.position.x}, ${dev.position.z})`"
        tabindex="0"
        role="button"
        :aria-label="`${dev.name}（${dev.code}），${deviceStatusLabel(dev)}`"
        :aria-pressed="dev.id === selectedId"
        @click="emit('select', dev.id)"
        @keydown.enter.prevent="emit('select', dev.id)"
        @keydown.space.prevent="emit('select', dev.id)"
      >
        <circle
          v-if="dev.id === selectedId"
          r="0.62"
          fill="none"
          stroke="#1f7a70"
          stroke-width="0.08"
          stroke-dasharray="0.18 0.1"
        />
        <circle r="0.44" :fill="deviceColor(dev)" fill-opacity="0.16" :stroke="deviceColor(dev)" stroke-width="0.08" />
        <circle r="0.14" :fill="deviceColor(dev)" />
        <text y="0.78" text-anchor="middle" font-size="0.32" font-weight="600" fill="#22272b">
          {{ dev.code.split('-').slice(1).join('-') }}
        </text>
        <title>{{ dev.name }} · {{ dev.code }}（{{ deviceStatusLabel(dev) }}）</title>
      </g>
    </svg>
  </div>
</template>

<style scoped>
.plan {
  position: relative;
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  background: var(--c-scene-top);
}
.plan__banner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-bottom: 1px solid var(--tone-amber-bd);
  background: var(--tone-amber-bg);
  color: var(--tone-amber);
  font-size: var(--fs-xs);
}
.plan__banner svg {
  width: 15px;
  height: 15px;
  flex: none;
}
.plan__svg {
  flex: 1;
  width: 100%;
  height: 100%;
  padding: 12px 16px 48px;
}
.plan-node {
  cursor: pointer;
  outline: none;
  transition: opacity var(--dur-fast) var(--ease);
}
.plan-node.is-dimmed {
  opacity: 0.28;
}
.plan-node:hover circle:nth-of-type(1) {
  fill-opacity: 0.28;
}
.plan-node:focus-visible circle {
  stroke-width: 0.12;
}
</style>
