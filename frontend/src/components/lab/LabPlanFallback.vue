<script setup lang="ts">
import { computed } from 'vue'
import FloorPlanFrame from './FloorPlanFrame.vue'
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

const visibleDevices = computed(() => props.devices.filter(matchesFilter))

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
    <div v-if="fallbackReason" class="plan__banner entity-glass entity-accent tone-warning" role="status">
      <Info aria-hidden="true" />
      <span>{{ fallbackReason }}</span>
    </div>

    <FloorPlanFrame :layout="layout" :devices="visibleDevices" :selected-id="selectedId"
      :status-label="deviceStatusLabel" :status-color="deviceColor" @select="emit('select',$event)">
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

      <text :x="layout.windows[0]" :y="-layout.depth / 2 - 0.15" class="plan-caption" text-anchor="middle">窗户</text>
      <text :x="layout.width/2" :y="-layout.depth/2 - 0.15" text-anchor="end" class="plan-caption">↑ 北</text>
      <!-- 入口门（西墙） -->
      <line
        :x1="-layout.width / 2"
        :y1="layout.doorZ - 0.55"
        :x2="-layout.width / 2"
        :y2="layout.doorZ + 0.55"
        stroke="#faf9f6"
        stroke-width="0.18"
      />
      <path :d="`M ${-layout.width / 2} ${layout.doorZ - 0.55} h 1.1 a 1.1 1.1 0 0 1 -1.1 1.1`"
        stroke="#678379" fill="none" stroke-width=".035"/>
      <text :x="-layout.width/2 + 0.16" :y="layout.doorZ+0.99" class="plan-caption">入口 →</text>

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

      <g v-for="(item, index) in layout.items.filter(i => i.kind === 'BENCH' || i.kind === 'DESK')" :key="'bench'+index" aria-hidden="true">
        <text :x="item.x" :y="item.z + (item.d ?? 0.8) / 2 - 0.05" text-anchor="middle" class="bench-caption">{{ item.kind === 'BENCH' ? '实验台' : '电脑桌' }}</text>
      </g>

    </FloorPlanFrame>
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
.plan { padding: 66px 8px 44px; box-sizing: border-box; }
.plan-caption { font-size: .33px; font-weight: 650; fill: #405d57; }
.bench-caption { font-size: .24px; fill: #696558; }
@media (max-width: 600px) {
  .plan { padding: 49px 4px 43px; }
}
</style>
