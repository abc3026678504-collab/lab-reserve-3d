<script setup lang="ts">
import { ref } from 'vue'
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
const svg = ref<SVGSVGElement>()
let offset: { id: number; x: number; z: number } | undefined
function point(e: PointerEvent) {
  return new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.value!.getScreenCTM()!.inverse())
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
  if (offset) svg.value!.setPointerCapture(e.pointerId)
}
function move(e: PointerEvent) {
  if (offset?.id !== e.pointerId) return
  const at = point(e)
  emit('move', at.x + offset.x, at.y + offset.z)
}
</script>
<template>
  <svg
    ref="svg"
    class="edit-plan"
    :viewBox="`${-layout.width / 2 - 0.65} ${-layout.depth / 2 - 0.55} ${layout.width + 1.3} ${layout.depth + 1.1}`"
    aria-label="实验室平面布置画布"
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
      <path
        :d="`M ${-p.w * 0.23} ${-p.d * 0.29} h ${p.w * 0.46}`"
        :stroke="p.device ? '#fff' : '#918773'"
        stroke-width=".045"
      />
    </g>
  </svg>
</template>
<style scoped>
.edit-plan {
  width: 100%;
  height: 100%;
  display: block;
  background: #e9efeb;
  touch-action: none;
}
.edit-plan g {
  cursor: grab;
}
</style>
