<script setup lang="ts">
import FloorPlanFrame from './FloorPlanFrame.vue'
import { computed, ref } from 'vue'
import type { LabLayout } from '@/types/domain'
import type { Piece } from './placement'
const props = defineProps<{
  layout: LabLayout
  objects: Piece[]
  active: Piece | null
  invalid: boolean
  grid: boolean
}>()
const emit = defineEmits<{ select: [id: string]; move: [x: number, z: number] }>()
const roomLayer = ref<SVGGElement>()
const devices = computed(() =>
  props.objects.flatMap((p) =>
    p.device
      ? [
          {
            ...p.device,
            position: { x: p.x, y: p.y, z: p.z, rotationY: p.angle },
          },
        ]
      : [],
  ),
)
let offset: { id: number; x: number; z: number } | undefined
function point(e: PointerEvent) {
  return new DOMPoint(e.clientX, e.clientY).matrixTransform(roomLayer.value!.getScreenCTM()!.inverse())
}
function down(e: PointerEvent) {
  if (e.button !== 0 || !e.isPrimary) return
  const id = (e.target as Element).closest('[data-id]')?.getAttribute('data-id')
  const obj = props.objects.find((p) => p.id === id)
  const at = point(e)
  if (obj && (!props.active || props.active.id === id)) {
    if (!props.active) emit('select', obj.id)
    offset = { id: e.pointerId, x: obj.x - at.x, z: obj.z - at.y }
  } else if (props.active) {
    emit('move', at.x, at.y)
    offset = { id: e.pointerId, x: 0, z: 0 }
  }
  if (offset) roomLayer.value!.setPointerCapture(e.pointerId)
}
function move(e: PointerEvent) {
  if (offset?.id !== e.pointerId) return
  const at = point(e)
  emit('move', at.x + offset.x, at.y + offset.z)
}
</script>
<template>
  <div class="edit-plan"><FloorPlanFrame :layout="layout" :devices="devices" :selected-id="active?.id" editing @select="emit('select',$event)">
  <g ref="roomLayer"
    @pointerdown="down"
    @pointermove="move"
    @pointerup="offset = undefined"
    @pointercancel="offset = undefined"
  >
    <defs>
      <pattern id="edit-grid" width=".25" height=".25" patternUnits="userSpaceOnUse">
        <path d="M .25 0 H 0 V .25" stroke="#c4d2cd" fill="none" stroke-width=".016" />
      </pattern>
    </defs>
    <rect
      :x="-layout.width / 2"
      :y="-layout.depth / 2"
      :width="layout.width"
      :height="layout.depth"
      fill="#f7f9f4"
      stroke="#62756e"
      stroke-width=".06"
    />
    <rect
      v-if="grid"
      :x="-layout.width / 2"
      :y="-layout.depth / 2"
      :width="layout.width"
      :height="layout.depth"
      fill="url(#edit-grid)"
    />
    <path
      v-for="win in layout.windows"
      :key="win"
      :d="`M ${win - 1.1} ${-layout.depth / 2} h 2.2`"
      stroke="#73acba"
      stroke-width=".1"
    />
    <text :x="-layout.width / 2 + 0.1" :y="layout.doorZ" font-size=".26" fill="#557367">入口</text>
    <text :x="layout.width / 2" :y="-layout.depth / 2 - .15" class="caption" text-anchor="end">↑ 北</text>
    <text :x="layout.windows[0]" :y="-layout.depth / 2 - .15" class="caption" text-anchor="middle">窗户</text>
    <g
      v-for="p in objects"
      :key="p.id"
      :data-id="p.id"
      :transform="`translate(${p.x} ${p.z}) rotate(${(-p.angle * 180) / Math.PI})`"
    >
      <title>{{ p.name }}</title>
      <rect
        :x="-p.w / 2"
        :y="-p.d / 2"
        :width="p.w"
        :height="p.d"
        :rx="p.item?.kind === 'PLANT' ? 0.35 : 0.06"
        :fill="p.device ? '#59877d' : p.item?.kind === 'PLANT' ? '#aac0a5' : '#e4d9c5'"
        :stroke="p.id === active?.id ? (invalid ? '#ae302b' : '#007e63') : '#7b8980'"
        :stroke-width="p.id === active?.id ? 0.1 : 0.035"
      />
      <text v-if="p.item?.kind === 'BENCH' || p.item?.kind === 'DESK'" text-anchor="middle" y=".18" font-size=".21" fill="#655d50">{{ p.name }}</text>
      <path v-else
        :d="`M ${-p.w * 0.23} ${-p.d * 0.29} h ${p.w * 0.46}`"
        :stroke="p.device ? '#fff' : '#918773'"
        stroke-width=".045"
      />
    </g>
    <text v-if="active && !active.device" :x="active.x" :y="active.z + active.d / 2 + .32" class="selection-name" text-anchor="middle">{{ active.name }}</text>
  </g>
  </FloorPlanFrame></div>
</template>
<style scoped>
.edit-plan {
  width: 100%;
  height: 100%;
  display: block;
  background: #e9efeb;
  padding: 50px 6px 45px;
  box-sizing: border-box;
}
.caption { font-size: .27px; fill: #446256; }
.selection-name { font-size: .30px; fill: #153e32; font-weight: 650; stroke: white; stroke-width: .075; paint-order: stroke; pointer-events: none; }
.edit-plan g { touch-action: none;
  cursor: grab;
}
</style>
