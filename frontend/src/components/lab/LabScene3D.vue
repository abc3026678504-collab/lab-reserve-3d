<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { RotateCcw, MousePointerClick } from '@lucide/vue'
import type { Device, LabLayout, SlotStatus } from '@/types/domain'
import { SCENE_STATUS, toSceneStatus } from '@/constants/status'
import {
  buildDevice,
  buildRoom,
  createSharedMaterials,
  disposeObject,
  type DeviceVisual,
} from './scene/labSceneBuilder'

const props = defineProps<{
  layout: LabLayout
  devices: Device[]
  occupancy: Record<string, SlotStatus>
  selectedId: string | null
  activeCategory: string
}>()

const emit = defineEmits<{
  select: [deviceId: string]
  webglFailed: [reason: string]
}>()

const containerRef = ref<HTMLElement | null>(null)

interface FloatingTag {
  deviceId: string
  name: string
  code: string
  statusLabel: string
  statusColor: string
  x: number
  y: number
  isSelected: boolean
}

const tags = ref<FloatingTag[]>([])
const hoveredId = ref<string | null>(null)

// Three.js 运行时引用（非响应式，避免 Vue Proxy 干扰渲染性能）
let renderer: THREE.WebGLRenderer | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let controls: OrbitControls | null = null
let roomGroup: THREE.Group | null = null
let devicesGroup: THREE.Group | null = null
let visuals = new Map<string, DeviceVisual>()
let hitMeshes: THREE.Mesh[] = []
let resizeObserver: ResizeObserver | null = null
let rafId = 0
let needsRender = true
let cameraAnim: {
  startPos: THREE.Vector3
  endPos: THREE.Vector3
  startTarget: THREE.Vector3
  endTarget: THREE.Vector3
  startTime: number
  duration: number
} | null = null

const raycaster = new THREE.Raycaster()
const pointer = new THREE.Vector2()
const tempVec = new THREE.Vector3()
let pointerDownPos = { x: 0, y: 0 }

const reducedMotion = () =>
  typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

function defaultCameraPose(layout: LabLayout) {
  const aspect = camera?.aspect ?? 1.5
  const span = Math.max(layout.width, layout.depth) * Math.max(1.35, 1.9 / aspect)
  return {
    pos: new THREE.Vector3(span * 0.72, span * 0.68, span * 0.86),
    target: new THREE.Vector3(0, 0.45, -0.35),
  }
}

function requestRender() {
  needsRender = true
  if (!rafId) rafId = window.requestAnimationFrame(tick)
}

function updateTags() {
  if (!camera || !containerRef.value) return
  const rect = containerRef.value.getBoundingClientRect()
  const next: FloatingTag[] = []
  const idsToShow = new Set<string>()
  if (props.selectedId) idsToShow.add(props.selectedId)
  if (hoveredId.value) idsToShow.add(hoveredId.value)

  for (const id of idsToShow) {
    const vis = visuals.get(id)
    const dev = props.devices.find((d) => d.id === id)
    if (!vis || !dev) continue
    tempVec.set(dev.position.x, dev.position.y + vis.anchorY, dev.position.z)
    tempVec.project(camera)
    if (tempVec.z > 1) continue
    const x = (tempVec.x * 0.5 + 0.5) * rect.width
    const y = (-tempVec.y * 0.5 + 0.5) * rect.height
    const st = SCENE_STATUS[toSceneStatus(dev.status, props.occupancy[dev.id])]
    next.push({
      deviceId: dev.id,
      name: dev.name,
      code: dev.code,
      statusLabel: st.label,
      statusColor: st.color,
      x,
      y,
      isSelected: id === props.selectedId,
    })
  }
  tags.value = next
}

function tick(now: number) {
  rafId = 0
  if (!renderer || !scene || !camera || !controls) return

  let animating = false
  if (cameraAnim) {
    const t = Math.min(1, (now - cameraAnim.startTime) / cameraAnim.duration)
    const ease = 1 - Math.pow(1 - t, 3)
    camera.position.lerpVectors(cameraAnim.startPos, cameraAnim.endPos, ease)
    controls.target.lerpVectors(cameraAnim.startTarget, cameraAnim.endTarget, ease)
    if (t >= 1) cameraAnim = null
    else animating = true
    needsRender = true
  }

  const controlsChanged = controls.update()
  if (controlsChanged) needsRender = true

  if (needsRender) {
    renderer.render(scene, camera)
    updateTags()
    needsRender = false
  }

  if (animating || controlsChanged) {
    rafId = window.requestAnimationFrame(tick)
  }
}

function applyVisualStates() {
  for (const dev of props.devices) {
    const vis = visuals.get(dev.id)
    if (!vis) continue
    const sceneSt = toSceneStatus(dev.status, props.occupancy[dev.id])
    const colorHex = SCENE_STATUS[sceneSt].color
    const isSelected = dev.id === props.selectedId
    const isHovered = dev.id === hoveredId.value
    const matchesCategory =
      !props.activeCategory || props.activeCategory === 'ALL' || dev.category === props.activeCategory

    const ringMat = vis.ring.material as THREE.MeshBasicMaterial
    const fillMat = vis.fill.material as THREE.MeshBasicMaterial
    ringMat.color.set(colorHex)
    ringMat.opacity = matchesCategory ? 0.95 : 0.25
    fillMat.color.set(colorHex)
    fillMat.opacity = isSelected ? 0.22 : isHovered ? 0.16 : matchesCategory ? 0.09 : 0.02

    vis.halo.visible = isSelected || isHovered
    const haloMat = vis.halo.material as THREE.MeshBasicMaterial
    haloMat.color.set(isSelected ? '#1f7a70' : '#22272b')
    haloMat.opacity = isSelected ? 0.9 : 0.45

    // 悬停/筛选时的轻微材质反馈
    for (const mat of vis.materials) {
      if (mat.transparent) continue
      if (isHovered || isSelected) {
        mat.emissive.set(isSelected ? '#153a35' : '#1e2428')
        mat.emissiveIntensity = isSelected ? 0.14 : 0.08
      } else {
        // 保留屏幕与 LED 自身的发光色，只重置普通材质
        if (mat.emissiveIntensity < 0.3) {
          mat.emissive.set('#000000')
          mat.emissiveIntensity = 0
        }
      }
      mat.opacity = matchesCategory ? 1 : 0.45
    }
  }
  requestRender()
}

function rebuildLabContent() {
  if (!scene) return
  if (roomGroup) {
    scene.remove(roomGroup)
    disposeObject(roomGroup)
    roomGroup = null
  }
  if (devicesGroup) {
    scene.remove(devicesGroup)
    disposeObject(devicesGroup)
    devicesGroup = null
  }
  visuals.clear()
  hitMeshes = []

  const mats = createSharedMaterials()
  roomGroup = buildRoom(props.layout, mats)
  scene.add(roomGroup)

  devicesGroup = new THREE.Group()
  devicesGroup.name = 'devices'
  for (const dev of props.devices) {
    const vis = buildDevice(dev)
    visuals.set(dev.id, vis)
    hitMeshes.push(vis.hit)
    devicesGroup.add(vis.group)
  }
  scene.add(devicesGroup)

  applyVisualStates()
  resetCamera(true)
}

function resetCamera(instant = false) {
  if (!camera || !controls) return
  const { pos, target } = defaultCameraPose(props.layout)
  if (instant || reducedMotion()) {
    cameraAnim = null
    camera.position.copy(pos)
    controls.target.copy(target)
    controls.update()
    requestRender()
  } else {
    cameraAnim = {
      startPos: camera.position.clone(),
      endPos: pos,
      startTarget: controls.target.clone(),
      endTarget: target,
      startTime: performance.now(),
      duration: 240,
    }
    requestRender()
  }
}

defineExpose({ resetCamera })

function pickDevice(clientX: number, clientY: number): string | null {
  if (!camera || !renderer) return null
  const rect = renderer.domElement.getBoundingClientRect()
  pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1
  pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1
  raycaster.setFromCamera(pointer, camera)
  const hits = raycaster.intersectObjects(hitMeshes, false)
  return (hits[0]?.object.userData.deviceId as string | undefined) ?? null
}

function onPointerMove(e: PointerEvent) {
  const id = pickDevice(e.clientX, e.clientY)
  if (id !== hoveredId.value) {
    hoveredId.value = id
    if (renderer) renderer.domElement.style.cursor = id ? 'pointer' : 'grab'
    applyVisualStates()
  }
}

function onPointerDown(e: PointerEvent) {
  cameraAnim = null
  pointerDownPos = { x: e.clientX, y: e.clientY }
}

function onPointerUp(e: PointerEvent) {
  const dx = e.clientX - pointerDownPos.x
  const dy = e.clientY - pointerDownPos.y
  // 拖拽旋转不触发选中
  if (Math.hypot(dx, dy) > 5) return
  const id = pickDevice(e.clientX, e.clientY)
  if (id) emit('select', id)
}

function onPointerLeave() {
  if (hoveredId.value) {
    hoveredId.value = null
    applyVisualStates()
  }
}

function handleContextLost(e: Event) {
  e.preventDefault()
  emit('webglFailed', '浏览器 WebGL 上下文已丢失，已切换至二维平面图。')
}

onMounted(() => {
  const el = containerRef.value
  if (!el) return

  try {
    const w = Math.max(el.clientWidth, 320)
    const h = Math.max(el.clientHeight, 320)

    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'default' })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    renderer.setSize(w, h)
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.05
    renderer.outputColorSpace = THREE.SRGBColorSpace
    el.appendChild(renderer.domElement)
    renderer.domElement.style.cursor = 'grab'
    renderer.domElement.addEventListener('webglcontextlost', handleContextLost)
    renderer.domElement.addEventListener('pointermove', onPointerMove)
    renderer.domElement.addEventListener('pointerdown', onPointerDown)
    renderer.domElement.addEventListener('pointerup', onPointerUp)
    renderer.domElement.addEventListener('pointerleave', onPointerLeave)

    scene = new THREE.Scene()

    camera = new THREE.PerspectiveCamera(32, w / h, 0.1, 100)
    controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = !reducedMotion()
    controls.dampingFactor = 0.08
    controls.maxPolarAngle = Math.PI / 2 - 0.14
    controls.minPolarAngle = 0.28
    controls.minDistance = 6.5
    controls.maxDistance = 65
    controls.autoRotate = false
    controls.addEventListener('change', requestRender)

    // 柔和科研自然光：半球光 + 窗侧方向光 + 弱补光
    const hemi = new THREE.HemisphereLight('#f8fbfc', '#c2c7bd', 1.65)
    scene.add(hemi)

    const sun = new THREE.DirectionalLight('#fff1d8', 2.15)
    sun.position.set(5, 11, 6)
    sun.castShadow = true
    sun.shadow.mapSize.set(2048, 2048)
    sun.shadow.camera.near = 1
    sun.shadow.camera.far = 32
    sun.shadow.camera.left = -10
    sun.shadow.camera.right = 10
    sun.shadow.camera.top = 10
    sun.shadow.camera.bottom = -10
    sun.shadow.bias = -0.0005
    scene.add(sun)

    const fill = new THREE.DirectionalLight('#dfeef2', 0.4)
    fill.position.set(-8, 6, -4)
    scene.add(fill)

    rebuildLabContent()

    resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0]
      if (!entry || !renderer || !camera) return
      const nw = Math.max(Math.round(entry.contentRect.width), 200)
      const nh = Math.max(Math.round(entry.contentRect.height), 200)
      camera.aspect = nw / nh
      camera.updateProjectionMatrix()
      renderer.setSize(nw, nh)
      requestRender()
    })
    resizeObserver.observe(el)
  } catch (err) {
    const msg = err instanceof Error ? err.message : 'WebGL 初始化失败'
    emit('webglFailed', `无法创建 3D 渲染上下文（${msg}），已自动切换至平面分布图。`)
  }
})

watch(
  () => [props.layout.laboratoryId, props.devices],
  () => {
    hoveredId.value = null
    rebuildLabContent()
  },
)

watch(
  () => [props.occupancy, props.selectedId, props.activeCategory],
  () => {
    applyVisualStates()
  },
  { deep: true },
)

onBeforeUnmount(() => {
  if (rafId) window.cancelAnimationFrame(rafId)
  resizeObserver?.disconnect()
  if (controls) {
    controls.removeEventListener('change', requestRender)
    controls.dispose()
  }
  if (renderer) {
    const dom = renderer.domElement
    dom.removeEventListener('webglcontextlost', handleContextLost)
    dom.removeEventListener('pointermove', onPointerMove)
    dom.removeEventListener('pointerdown', onPointerDown)
    dom.removeEventListener('pointerup', onPointerUp)
    dom.removeEventListener('pointerleave', onPointerLeave)
  }
  if (scene) disposeObject(scene)
  renderer?.dispose()
  renderer?.domElement.remove()
  visuals.clear()
  hitMeshes = []
  renderer = null
  scene = null
  camera = null
  controls = null
})
</script>

<template>
  <div class="scene-host">
    <div ref="containerRef" class="scene-canvas" aria-label="实验室三维空间场景"></div>

    <!-- 悬浮标注：仅展示选中设备与悬停设备，避免遮挡画面 -->
    <div class="scene-tags" aria-hidden="true">
      <div
        v-for="tag in tags"
        :key="tag.deviceId"
        class="scene-tag"
        :class="{ 'is-selected': tag.isSelected }"
        :style="{ left: `${tag.x}px`, top: `${tag.y}px` }"
      >
        <span class="scene-tag__dot" :style="{ background: tag.statusColor }"></span>
        <span class="scene-tag__name">{{ tag.name }}</span>
        <span class="scene-tag__status">{{ tag.statusLabel }}</span>
      </div>
    </div>

    <!-- 右上角视角控制 -->
    <div class="scene-controls">
      <button type="button" class="btn btn--sm scene-btn" data-glass="rim" v-glass-light title="恢复默认视角" @click="resetCamera(false)">
        <RotateCcw aria-hidden="true" />
        视角复位
      </button>
    </div>

    <!-- 右下角极简操作提示 -->
    <div class="scene-hint">
      <MousePointerClick aria-hidden="true" />
      <span>拖拽旋转 · 滚轮缩放 · 点击设备查看详情</span>
    </div>
  </div>
</template>

<style scoped>
.scene-host {
  position: relative;
  width: 100%;
  height: 100%;
  background: linear-gradient(180deg, var(--c-scene-top) 0%, var(--c-scene-bottom) 100%);
  overflow: hidden;
  user-select: none;
}
.scene-canvas {
  width: 100%;
  height: 100%;
}
.scene-tags {
  position: absolute;
  inset: 0;
  pointer-events: none;
  overflow: hidden;
}
.scene-tag {
  position: absolute;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px 4px 8px;
  border: 1px solid var(--c-border-strong);
  border-radius: var(--r-pill);
  background: rgba(255, 255, 255, 0.94);
  box-shadow: var(--shadow-1);
  font-size: var(--fs-xs);
  white-space: nowrap;
  transform: translate(-50%, calc(-100% - 8px));
}
.scene-tag.is-selected {
  border-color: var(--c-primary);
  box-shadow: 0 4px 12px rgba(31, 122, 112, 0.18);
}
.scene-tag__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: none;
}
.scene-tag__name {
  font-weight: var(--fw-semibold);
  color: var(--c-text);
}
.scene-tag__status {
  color: var(--c-text-3);
  padding-left: 4px;
  border-left: 1px solid var(--c-border);
}
.scene-controls {
  position: absolute;
  top: 12px;
  right: 12px;
  display: flex;
  gap: 6px;
}
.scene-btn {
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(4px);
}
.scene-hint {
  position: absolute;
  right: 12px;
  bottom: 12px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border: 1px solid var(--c-border);
  border-radius: var(--r-pill);
  background: rgba(255, 255, 255, 0.84);
  font-size: 11px;
  color: var(--c-text-3);
  pointer-events: none;
}
.scene-hint svg {
  width: 13px;
  height: 13px;
}
@media(max-width:1399px){.scene-hint{top:52px;bottom:auto;right:12px}}@media(max-width:650px){.scene-hint{display:none}}
.scene-btn{position:relative;border-radius:999px;height:34px;padding-inline:14px}.scene-host{background:radial-gradient(ellipse at 88% 12%,#fbf5e4,transparent 65%),linear-gradient(145deg,#e0eeea,#a9c8bf)}
.scene-controls{top:62px;right:14px}.scene-hint{top:auto;bottom:12px}@media(max-width:1399px){.scene-hint{display:none}}
</style>
