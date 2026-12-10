<script setup lang="ts">
import { readableError } from '@/services/http'
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import {
  Armchair,
  Box,
  Check,
  CircuitBoard,
  Columns3,
  Grid2x2,
  Monitor,
  Package,
  PanelTop,
  RotateCw,
  Scan,
  ShelvingUnit,
  Sprout,
  Undo2,
  Waves,
  X,
} from '@lucide/vue'
import { listLaboratories, listDevices } from '@/services'
import { type Edition, readEdition, writeEdition, type Room } from '@/services/roomStore'
import type { Device, LabLayoutItem, Laboratory } from '@/types/domain'
import { useToast } from '@/composables/useToast'
import {
  equipment,
  furniture,
  furnishing,
  onTable,
  pieces,
  placement,
  put,
  type Piece,
} from '@/components/lab/placement'
import PlacementScene from '@/components/lab/PlacementScene.vue'
import PlacementPlan from '@/components/lab/PlacementPlan.vue'

const icons = {
  BENCH: PanelTop,
  DESK: Monitor,
  CHAIR: Armchair,
  CABINET: Columns3,
  PLANT: Sprout,
  WHITEBOARD: PanelTop,
  SINK: Waves,
  SHELF: ShelvingUnit,
}
const labs = ref<Laboratory[]>([])
const labId = ref('')
const edition = shallowRef<Edition>()
const room = shallowRef<Room>()
const catalog = ref<Device[]>([])
const loadError = ref('')
const deviceTemplates = computed(() => {
  const templates = new Map<string, Device>()
  for (const device of catalog.value) {
    const name = device.name.replace(/\s*\d+\s*号$/, '')
    if (!templates.has(name)) templates.set(name, device)
  }
  return [...templates.values()]
})
const pending = shallowRef<Piece | null>(null)
const catalogSelection = ref('')
const history = shallowRef<Room[]>([])
const notice = ref('')
const mode = ref<'3D' | '平面'>('3D')
const available3D = ref(true)
const snap = ref(true)
const tab = ref<'家具' | '设备' | '已收纳'>('家具')
const scene = ref<InstanceType<typeof PlacementScene>>()
const toast = useToast()
const objects = computed(() => pieces(room.value!))
const selected = computed(() => pending.value && placement(room.value!, objects.value, pending.value))
const preview = computed(() => {
  const group = selected.value?.group ?? []
  return [...objects.value.filter((o) => !group.some((p) => p.id === o.id)), ...group].sort(
    (a, b) => Number(!!a.device) - Number(!!b.device),
  )
})
const active = computed(() => selected.value?.group[0] ?? null)
const stored = computed(() => room.value!.devices.filter((d) => room.value!.stored.includes(d.id)))
const dirty = computed(() => JSON.stringify(room.value!) !== JSON.stringify(edition.value!.published))
const selectedInRoom = computed(() => objects.value.find((o) => o.id === pending.value?.id))
const error = computed(() => {
  if (selected.value?.reason) return selected.value.reason
  if (pending.value?.device && !pending.value.name.trim()) return '请输入设备名称'
  return ''
})
let switchRequest = 0
async function switchLab(id: string) {
  const version = ++switchRequest
  loadError.value = ''
  try {
    const next = await readEdition(id)
    if (version !== switchRequest) return
    labId.value = id
    edition.value = next
    room.value = edition.value!.draft ?? edition.value!.published
    history.value = []
    cancel()
  } catch (cause) {
    if (version === switchRequest) loadError.value = readableError(cause)
  }
}
function cancel() {
  catalogSelection.value = ''
  pending.value = null
  notice.value = ''
}
function begin(piece: Piece, catalogKey = '') {
  catalogSelection.value = catalogKey
  pending.value = { ...piece }
  notice.value = ''
}
function select(id: string) {
  const p = objects.value.find((o) => o.id === id)
  if (p) begin(p)
}
function newId() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) =>
    byte.toString(16).padStart(2, '0'),
  ).join('')
}
function addFurniture(kind: LabLayoutItem['kind']) {
  begin(furnishing({ id: newId(), kind, x: 0, z: 0 }), kind)
}
function addDevice(template: Device) {
  const id = newId()
  const code = labId.value.slice(4).toUpperCase() + '-' + id.slice(0, 8).toUpperCase()
  begin(
    equipment({
      ...template,
      id,
      code,
      laboratoryId: labId.value,
      name: template.name.replace(/\s*\d+\s*号$/, ''),
      status: 'AVAILABLE',
      statusNote: undefined,
      position: { ...template.position, x: 0, z: 0, rotationY: 0 },
    }),
    template.id,
  )
}
function move(x: number, z: number) {
  if (!pending.value) return
  const step = snap.value ? 0.25 : 0.01
  const quantize = (n: number) => Number((Math.round(n / step) * step).toFixed(2))
  pending.value = { ...pending.value, x: quantize(x), z: quantize(z) }
  notice.value = ''
}
function rotate() {
  if (pending.value)
    pending.value = { ...pending.value, angle: (pending.value.angle + Math.PI / 4) % (2 * Math.PI) }
}
function updateDevice(field: 'name' | 'model', e: Event) {
  if (!pending.value?.device) return
  const value = (e.target as HTMLInputElement).value
  pending.value = {
    ...pending.value,
    name: field === 'name' ? value : pending.value.name,
    device: { ...pending.value.device, [field]: value },
  }
}
function updateSpec(index: number, e: Event) {
  const p = pending.value
  if (!p?.device) return
  const value = (e.target as HTMLInputElement).value
  const specifications = p.device.specifications.map((s, i) => (i === index ? { ...s, value } : s))
  pending.value = { ...p, device: { ...p.device, specifications } }
}
async function save(next: Room, publish = false) {
  try {
    const revision = await writeEdition(next, edition.value!.revision, publish)
    if (next.layout.laboratoryId !== labId.value) return false
    edition.value = publish
      ? { revision, published: next }
      : { ...edition.value!, revision, draft: next }
    room.value = next
    cancel()
    return true
  } catch (e) {
    notice.value = readableError(e)
    return false
  }
}
async function commit(next: Room) {
  const before = room.value!
  if (await save(next)) history.value = [...history.value.slice(-29), before]
}
function confirm() {
  if (!selected.value || error.value) return
  commit(put(room.value!, selected.value.group))
}
function remove() {
  const p = selectedInRoom.value
  if (!p) return
  if (onTable(p, objects.value).length) {
    notice.value = '请先移走台面上的设备。'
    return
  }
  if (p.device) {
    commit({ ...room.value!, stored: [...room.value!.stored, p.id] })
  } else
    commit({
      ...room.value!,
      layout: { ...room.value!.layout, items: room.value!.layout.items.filter((i) => i.id !== p.id) },
    })
}
async function undo() {
  const previous = history.value.at(-1)
  if (previous && (await save(previous))) history.value = history.value.slice(0, -1)
}
async function publish() {
  if (!dirty.value || pending.value) return
  if (await save(room.value!, true)) {
    history.value = []
    toast.show({ kind: 'info', title: '布局已发布' })
  }
}
function fallback() {
  mode.value = '平面'
  available3D.value = false
  notice.value = '当前浏览器无法显示三维画布，可继续在平面图中布置。'
}
function key(e: KeyboardEvent) {
  if (
    !pending.value ||
    (e.target as Element).closest('input,select,textarea') ||
    e.ctrlKey ||
    e.metaKey ||
    e.altKey
  )
    return
  const p = pending.value
  if (e.key === 'Escape') cancel()
  else if (e.key.toLowerCase() === 'r') rotate()
  else if (e.key.startsWith('Arrow')) {
    const step = snap.value ? 0.25 : 0.05
    move(
      p.x + (e.key === 'ArrowRight' ? step : e.key === 'ArrowLeft' ? -step : 0),
      p.z + (e.key === 'ArrowDown' ? step : e.key === 'ArrowUp' ? -step : 0),
    )
  } else return
  e.preventDefault()
}
async function initialize() {
  loadError.value = ''
  try {
    const [rooms, devices] = await Promise.all([listLaboratories(), listDevices()])
    labs.value = rooms
    catalog.value = devices
    if (rooms.length) await switchLab(labId.value || rooms[0].id)
    else loadError.value = '暂时没有可布置的实验室。'
  } catch (cause) {
    loadError.value = readableError(cause)
  }
}
onMounted(() => {
  window.addEventListener('keydown', key)
  initialize()
})
onBeforeUnmount(() => window.removeEventListener('keydown', key))
</script>

<template>
  <div v-if="loadError" role="alert" class="panel panel__body">{{ loadError }} <button class="btn" @click="initialize">重新加载布局</button></div>
  <section v-else-if="room && edition" class="studio">
    <header class="studio-bar">
      <select
        class="select"
        aria-label="选择布置的实验室"
        :value="labId"
        @change="switchLab(($event.target as HTMLSelectElement).value)"
      >
        <option v-for="lab in labs" :key="lab.id" :value="lab.id">{{ lab.room }} · {{ lab.name }}</option>
      </select>
      <span class="edition-state">{{ dirty ? '草稿已保存' : '当前发布版本' }}</span>
      <div class="actions">
        <button class="btn" :disabled="!history.length || !!pending" @click="undo"><Undo2 />撤销</button>
        <button class="btn btn--primary" :disabled="!dirty || !!pending" @click="publish">发布布局</button>
      </div>
    </header>
    <div class="workbench">
      <div class="workspace">
        <div class="viewport">
          <PlacementScene
            v-if="mode === '3D'"
            :key="labId"
            ref="scene"
            :layout="room.layout"
            :objects="preview"
            :active="active"
            :invalid="!!error"
            :grid="snap"
            @select="select"
            @move="move"
            @failed="fallback"
          />
          <PlacementPlan
            v-else
            :layout="room.layout"
            :objects="preview"
            :active="active"
            :invalid="!!error"
            :grid="snap"
            @select="select"
            @move="move"
          />
          <div class="view-tools">
            <div class="segmented">
              <button
                class="segmented__item"
                :aria-pressed="mode === '3D'"
                :disabled="!available3D"
                @click="mode = '3D'"
              >
                <Box />三维
              </button>
              <button class="segmented__item" :aria-pressed="mode === '平面'" @click="mode = '平面'">
                <Grid2x2 />平面
              </button>
            </div>
            <button v-if="mode === '3D'" class="btn btn--icon" aria-label="复位视角" @click="scene?.reset()">
              <Scan />
            </button>
          </div>
          <label class="snap"><input v-model="snap" type="checkbox" />吸附网格 · 0.25 m</label>
        </div>
        <div class="inspector entity-glass entity-accent"
          :class="{ 'tone-warning': notice || error }">
          <template v-if="pending && active">
            <div class="selection">
              <strong>{{ pending.name || '设备' }}</strong>
              <span class="coords"
                >X {{ active.x.toFixed(2) }} · Z {{ active.z.toFixed(2) }} m ·
                {{ Math.round((active.angle * 180) / Math.PI) }}°</span
              >
            </div>
            <label v-if="pending.device" class="device-field"
              >设备名称<input
                class="input"
                maxlength="50"
                :value="pending.name"
                @input="updateDevice('name', $event)"
              /><small>{{ pending.device.code }}</small></label
            >
            <details v-if="pending.device" class="asset-details">
              <summary>型号与规格</summary>
              <label
                >型号<input
                  class="input"
                  :value="pending.device.model"
                  maxlength="80"
                  @input="updateDevice('model', $event)"
              /></label>
              <label v-for="(s, i) in pending.device.specifications" :key="i"
                >{{ s.label
                }}<input class="input" :value="s.value" maxlength="100" @input="updateSpec(i, $event)"
              /></label>
            </details>
            <p :class="{ warning: error }" role="status">
              {{ error || (selected!.group.length > 1 ? '台面设备将随桌台一起移动' : '可以放置') }}
            </p>
            <div class="buttons">
              <button class="btn btn--primary" :disabled="!!error" @click="confirm"><Check />确认摆放</button>
              <button class="btn" @click="rotate"><RotateCw />旋转 45°</button>
              <button class="btn" @click="cancel"><X />取消</button>
              <button v-if="selectedInRoom" class="btn btn--ghost" @click="remove">
                <Package />{{ pending.device ? '收纳设备' : '移除家具' }}
              </button>
            </div>
          </template>
          <template v-else
            ><strong>选择物件开始布置</strong>
            <p>
              拖动物件调整位置。{{
                mode === '3D' ? '拖动空白处环视，滚轮缩放。' : '点选目录，再点地面或台面定位。'
              }}
            </p></template
          >
          <p v-if="pending" class="hint">点选位置或拖动物件，方向键微调，R 旋转，Esc 取消。</p>
          <p v-if="notice" class="warning" role="alert">{{ notice }}</p>
        </div>
      </div>
      <aside class="catalog">
        <h2>物件目录</h2>
        <div class="tabs" aria-label="物件分类">
          <button
            v-for="t in ['家具', '设备', '已收纳'] as const"
            :key="t"
            :aria-pressed="tab === t"
            @click="tab = t"
          >
            {{ t }}<small v-if="t === '已收纳'"> {{ stored.length }}</small>
          </button>
        </div>
        <div v-if="tab === '家具'" class="tile-grid">
          <button v-for="(v, k) in furniture" :key="k" class="tile entity-glass"
            :aria-pressed="catalogSelection === k" @click="addFurniture(k)">
            <component :is="icons[k]" /><b>{{ v[0] }}</b
            ><small>{{ v[1] }} × {{ v[2] }} m</small>
          </button>
        </div>
        <div v-else-if="tab === '设备'" class="tile-grid">
          <button v-for="d in deviceTemplates" :key="d.id" class="tile entity-glass"
            :aria-pressed="catalogSelection === d.id" @click="addDevice(d)">
            <CircuitBoard /><b>{{ d.name.replace(/\s*\d+\s*号$/, '') }}</b
            ><small>{{ d.position.y ? '台面设备' : '落地设备' }}</small>
          </button>
        </div>
        <div v-else-if="stored.length" class="tile-grid">
          <button v-for="d in stored" :key="d.id" class="tile entity-glass"
            :aria-pressed="pending?.id === d.id" @click="begin(equipment(d))">
            <Package /><b>{{ d.name }}</b
            ><small>{{ d.code }}</small>
          </button>
        </div>
        <p v-else class="empty">库房里暂时没有收纳的设备。</p>
        <label class="object-picker"
          >已摆放物件<select
            class="select entity-glass"
            :class="{ 'is-selected': !!selectedInRoom }"
            aria-label="选中场内物件"
            :value="selectedInRoom?.id ?? ''"
            @change="select(($event.target as HTMLSelectElement).value)"
          >
            <option value="" disabled>按名称选择…</option>
            <option v-for="(p, i) in objects" :key="p.id" :value="p.id">
              {{ p.name }} · {{ p.device?.code ?? i + 1 }}
            </option>
          </select></label
        >
      </aside>
    </div>
  </section>
  <p v-else class="panel panel__body" aria-busy="true">正在加载实验室布局…</p>
</template>

<style scoped>
.studio {
  display: grid;
  gap: 14px;
}
.studio-bar,
.actions,
.view-tools,
.buttons,
.selection,
.tabs {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.studio-bar {
  gap: 12px;
}
.studio-bar > .select {
  width: auto;
  max-width: 100%;
}
.actions {
  margin-left: auto;
}
.edition-state,
.coords,
.hint,
.empty,
.object-picker,
.device-field small,
.inspector p {
  font-size: 13px;
  color: var(--c-text-2);
}
.workbench {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(210px, 24%);
  gap: 14px;
  align-items: start;
}
.workspace,
.catalog {
  min-width: 0;
  border: 1px solid var(--c-border);
  border-radius: 16px;
  background: var(--c-surface);
  overflow: hidden;
}
.viewport {
  position: relative;
  height: clamp(330px, 52vh, 620px);
}
.view-tools {
  position: absolute;
  left: 12px;
  top: 12px;
}
.view-tools .segmented,
.view-tools .btn,
.snap {
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(12px);
}
.snap {
  position: absolute;
  bottom: 12px;
  left: 12px;
  padding: 6px 10px;
  border-radius: 8px;
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.snap input {
  accent-color: var(--c-primary);
}
.inspector,
.catalog {
  padding: 16px;
}
.inspector {
  display: grid;
  gap: 9px;
  border-top: 1px solid var(--c-border);
}
.selection {
  justify-content: space-between;
}
.coords {
  font-variant-numeric: tabular-nums;
}
.inspector .warning {
  color: #a03a29;
}
.device-field {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 13px;
}
.device-field input {
  max-width: 220px;
}
.asset-details {
  font-size: 13px;
}
.asset-details summary {
  cursor: pointer;
  color: var(--c-primary-active);
}
.asset-details label {
  display: grid;
  grid-template-columns: 5em minmax(0, 1fr);
  align-items: center;
  gap: 8px;
  margin-top: 6px;
  max-width: 420px;
}
.catalog h2 {
  font-size: 18px;
}
.tabs {
  margin: 10px 0 14px;
  border-bottom: 1px solid var(--c-border);
  gap: 10px;
}
.tabs button {
  appearance: none;
  cursor: pointer;
  background: var(--control-fill);
  color: var(--control-ink);
  border: 1px solid var(--control-edge);
  border-radius: 6px;
  padding: 6px 8px;
  font-size: 13px;
}
.tabs button[aria-pressed='true'] {
  font-weight: 600;
  border-color: var(--c-primary-active);
  background: var(--c-primary-active);
  color: white;
}
.tile-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 7px;
  max-height: 52vh;
  overflow: auto;
}
.tile {
  min-height: 78px;
  padding: 9px 6px;
  display: grid;
  justify-items: center;
  align-content: center;
  gap: 3px;
  background-color: var(--control-fill);
  border: 1px solid var(--control-edge);
  border-radius: 9px;
}
.tile:hover,
.tile:focus-visible {
  border-color: var(--c-primary);
}
.tile svg {
  width: 22px;
  height: 22px;
  color: var(--c-primary-active);
  stroke-width: 1.5;
}
.tile b {
  font-size: 13px;
}
.tile small {
  font-size: 11px;
  color: var(--c-text-2);
}
.object-picker {
  display: grid;
  gap: 5px;
  margin-top: 16px;
}
.object-picker select {
  max-width: 100%;
}
@media (max-width: 980px) {
  .workbench {
    grid-template-columns: minmax(0, 1fr) 200px;
  }
  .catalog {
    padding: 10px;
  }
}
@media (max-width: 700px) {
  .workbench {
    grid-template-columns: minmax(0, 1fr);
  }
  .viewport {
    height: 340px;
  }
  .actions {
    margin-left: 0;
  }
  .tile-grid {
    grid-template-columns: repeat(auto-fit, minmax(86px, 1fr));
    max-height: 260px;
  }
  .coords {
    font-size: 11px;
  }
  .inspector {
    padding: 12px;
  }
}
</style>
