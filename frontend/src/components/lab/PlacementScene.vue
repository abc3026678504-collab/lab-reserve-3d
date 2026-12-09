<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import {
  buildDevice,
  buildFurniture,
  buildRoom,
  createSharedMaterials,
  disposeObject,
} from './scene/labSceneBuilder'
import type { LabLayout } from '@/types/domain'
import type { Piece } from './placement'

const props = defineProps<{
  layout: LabLayout
  objects: Piece[]
  active: Piece | null
  invalid: boolean
  grid: boolean
}>()
const emit = defineEmits<{ select: [id: string]; move: [x: number, z: number]; failed: [] }>()
const host = ref<HTMLDivElement>()
const scene = new THREE.Scene()
const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 160)
const ray = new THREE.Raycaster()
const nodes = new Map<string, THREE.Group>()
let renderer: THREE.WebGLRenderer | undefined
let controls: OrbitControls | undefined
let observer: ResizeObserver | undefined
let mats: ReturnType<typeof createSharedMaterials>
let marker: THREE.Mesh
let outline: THREE.LineLoop
let grid: THREE.LineSegments
let frame = 0
let gesture: {
  id: number
  startX: number
  startY: number
  dx: number
  dz: number
  y: number
  drag: boolean
} | null = null

function render() {
  if (frame || !renderer) return
  frame = requestAnimationFrame(() => {
    frame = 0
    renderer?.render(scene, camera)
  })
}
function reset() {
  const span = Math.max(props.layout.depth * 1.25, (props.layout.width * 1.22) / camera.aspect)
  camera.position.set(span * 0.78, span * 1.36, span * 1.28)
  controls?.target.set(0, 0.32, 0)
  controls?.update()
  render()
}
defineExpose({ reset })
function sync() {
  if (!renderer || !marker) return
  const ids = new Set(props.objects.map((p) => p.id))
  for (const [id, node] of nodes) {
    if (ids.has(id)) continue
    scene.remove(node)
    disposeObject(node)
    nodes.delete(id)
  }
  for (const p of props.objects) {
    let node = nodes.get(p.id)
    if (!node) {
      node = p.item ? buildFurniture(p.item, mats) : buildDevice(p.device!).group
      node.userData.piece = p.id
      scene.add(node)
      nodes.set(p.id, node)
    }
    node.position.set(p.x, p.y, p.z)
    node.rotation.y = p.angle
  }
  const p = props.active
  marker.visible = !!p
  if (p) {
    marker.position.set(p.x, p.y + 0.024, p.z)
    marker.rotation.set(-Math.PI / 2, 0, p.angle, 'YXZ')
    marker.scale.set(p.w + 0.16, p.d + 0.16, 1)
    const color = props.invalid ? '#cb423b' : '#00836b'
    const fill = marker.material as THREE.MeshBasicMaterial
    const line = outline.material as THREE.LineBasicMaterial
    fill.color.set(color)
    line.color.set(color)
  }
  grid.visible = props.grid
  render()
}
function setRay(e: PointerEvent) {
  const rect = renderer!.domElement.getBoundingClientRect()
  ray.setFromCamera(
    new THREE.Vector2(
      ((e.clientX - rect.left) / rect.width) * 2 - 1,
      1 - ((e.clientY - rect.top) / rect.height) * 2,
    ),
    camera,
  )
}
function point(y: number) {
  return ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), -y), new THREE.Vector3())
}
function pick() {
  let hit: THREE.Object3D | undefined = ray.intersectObjects([...nodes.values()], true)[0]?.object
  while (hit && !hit.userData.piece) hit = hit.parent ?? undefined
  return props.objects.find((p) => p.id === hit?.userData.piece)
}
function down(e: PointerEvent) {
  if (!e.isPrimary || e.button !== 0 || gesture) return
  setRay(e)
  const target = pick()
  const dragging = target && (!props.active || props.active.id === target.id)
  const y = dragging ? target.y : (props.active?.y ?? 0)
  const at = point(y)
  if (!at) return
  gesture = {
    id: e.pointerId,
    startX: e.clientX,
    startY: e.clientY,
    y,
    dx: dragging ? target.x - at.x : 0,
    dz: dragging ? target.z - at.z : 0,
    drag: !!dragging,
  }
  if (dragging) {
    if (!props.active) emit('select', target.id)
    e.stopImmediatePropagation()
    renderer!.domElement.setPointerCapture(e.pointerId)
  }
}
function move(e: PointerEvent) {
  if (!gesture?.drag || gesture.id !== e.pointerId) return
  if (Math.hypot(e.clientX - gesture.startX, e.clientY - gesture.startY) < 3) return
  setRay(e)
  const at = point(gesture.y)
  if (at) emit('move', at.x + gesture.dx, at.z + gesture.dz)
}
function up(e: PointerEvent) {
  if (!gesture || gesture.id !== e.pointerId) return
  if (
    !gesture.drag &&
    props.active &&
    Math.hypot(e.clientX - gesture.startX, e.clientY - gesture.startY) < 5
  ) {
    setRay(e)
    const support = pick()
    const y =
      props.active.device && props.active.device.modelKind !== 'LASER_CUTTER' && support?.item
        ? support.item.kind === 'BENCH'
          ? 0.9
          : support.item.kind === 'DESK'
            ? 0.75
            : props.active.y
        : props.active.y
    const at = point(y)
    if (at) emit('move', at.x, at.z)
  }
  gesture = null
}
function cancel() {
  gesture = null
}
function lost(e: Event) {
  e.preventDefault()
  emit('failed')
}

onMounted(() => {
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true })
  } catch {
    emit('failed')
    return
  }
  const canvas = renderer.domElement
  host.value!.appendChild(canvas)
  canvas.setAttribute('aria-label', '实验室三维布置画布')
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75))
  scene.background = new THREE.Color('#e4ebe9')
  scene.add(new THREE.HemisphereLight(0xffffff, 0xc5c6ba, 2))
  const light = new THREE.DirectionalLight(0xfff5df, 2)
  light.position.set(3, 9, 5)
  scene.add(light)
  mats = createSharedMaterials()
  scene.add(buildRoom({ ...props.layout, items: [] }, mats))
  const { width, depth } = props.layout
  const lines: number[] = []
  for (let x = -width / 2; x <= width / 2; x += 0.25) lines.push(x, 0.009, -depth / 2, x, 0.009, depth / 2)
  for (let z = -depth / 2; z <= depth / 2; z += 0.25) lines.push(-width / 2, 0.009, z, width / 2, 0.009, z)
  const geometry = new THREE.BufferGeometry()
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(lines, 3))
  grid = new THREE.LineSegments(
    geometry,
    new THREE.LineBasicMaterial({ color: '#607e78', opacity: 0.2, transparent: true }),
  )
  scene.add(grid)
  marker = new THREE.Mesh(
    new THREE.PlaneGeometry(),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.42, depthWrite: false }),
  )
  const corners = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(-0.5, -0.5, 0),
    new THREE.Vector3(0.5, -0.5, 0),
    new THREE.Vector3(0.5, 0.5, 0),
    new THREE.Vector3(-0.5, 0.5, 0),
  ])
  outline = new THREE.LineLoop(corners, new THREE.LineBasicMaterial({ depthTest: false, transparent: true }))
  outline.renderOrder = 5
  marker.add(outline)
  scene.add(marker)
  canvas.addEventListener('pointerdown', down, true)
  canvas.addEventListener('pointermove', move)
  canvas.addEventListener('pointerup', up)
  canvas.addEventListener('pointercancel', cancel)
  canvas.addEventListener('webglcontextlost', lost)
  controls = new OrbitControls(camera, canvas)
  controls.minDistance = 3
  controls.maxDistance = 65
  controls.maxPolarAngle = Math.PI / 2.3
  controls.addEventListener('change', render)
  const resize = () => {
    const { clientWidth: w, clientHeight: h } = host.value!
    if (!w || !h) return
    renderer!.setSize(w, h)
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    reset()
  }
  observer = new ResizeObserver(resize)
  observer.observe(host.value!)
  resize()
  sync()
})
watch(() => [props.objects, props.invalid, props.active, props.grid], sync)
onBeforeUnmount(() => {
  observer?.disconnect()
  controls?.dispose()
  cancelAnimationFrame(frame)
  renderer?.domElement.removeEventListener('webglcontextlost', lost)
  disposeObject(scene)
  renderer?.dispose()
})
</script>

<template><div ref="host" class="placement-scene"></div></template>
<style scoped>
.placement-scene {
  width: 100%;
  height: 100%;
  overflow: hidden;
  touch-action: none;
}
.placement-scene :deep(canvas) {
  display: block;
}
</style>
