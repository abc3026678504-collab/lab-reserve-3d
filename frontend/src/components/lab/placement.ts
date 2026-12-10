import type { Device, DeviceModelKind, LabLayoutItem } from '@/types/domain'
import type { Room } from '@/services/roomStore'

export const furniture = {
  BENCH: ['实验台', 2, 0.8],
  DESK: ['电脑桌', 1.6, 0.8],
  CHAIR: ['转椅', 0.54, 0.54],
  CABINET: ['器材柜', 0.9, 0.46],
  PLANT: ['盆栽', 0.7, 0.7],
  WHITEBOARD: ['白板', 2.2, 0.1],
  SINK: ['洗手台', 1, 0.62],
  SHELF: ['置物架', 1.4, 0.4],
} as const
const sizes: Record<DeviceModelKind, [number, number]> = {
  PRINTER: [0.54, 0.52],
  RESIN_PRINTER: [0.4, 0.45],
  WORKSTATION: [0.84, 0.55],
  LASER_CUTTER: [1.4, 0.9],
  CNC: [0.64, 0.54],
  SCANNER: [0.68, 0.54],
  OSCILLOSCOPE: [0.47, 0.4],
  SOLDERING: [0.7, 0.48],
  SIGNAL_GENERATOR: [0.48, 0.4],
  POWER_SUPPLY: [0.4, 0.4],
  LOGIC_ANALYZER: [0.46, 0.4],
  MICROSCOPE: [0.48, 0.45],
  STEREOSCOPE: [0.48, 0.45],
  BALANCE: [0.52, 0.44],
  PH_METER: [0.56, 0.4],
  STIRRER: [0.42, 0.42],
  REFRACTOMETER: [0.4, 0.32],
  COLORIMETER: [0.42, 0.38],
  OPTICAL_BENCH: [1.5, 0.42],
  LUX_METER: [0.4, 0.3],
}
export interface Piece {
  id: string
  name: string
  x: number
  y: number
  z: number
  angle: number
  w: number
  d: number
  item?: LabLayoutItem
  device?: Device
}
export function furnishing(item: LabLayoutItem): Piece {
  const [name, w, d] = furniture[item.kind]
  return {
    id: item.id!,
    name,
    x: item.x,
    y: 0,
    z: item.z,
    angle: item.rotationY ?? 0,
    w: item.w ?? w,
    d: item.d ?? d,
    item,
  }
}
export function equipment(device: Device): Piece {
  const [w, d] = sizes[device.modelKind ?? 'WORKSTATION']
  return {
    ...device.position,
    id: device.id,
    name: device.name,
    angle: device.position.rotationY,
    w,
    d,
    device,
  }
}
export function pieces(room: Room) {
  return [
    ...room.layout.items.map(furnishing),
    ...room.devices.filter((d) => !room.stored.includes(d.id)).map(equipment),
  ]
}
function rotate(x: number, z: number, angle: number) {
  return { x: x * Math.cos(angle) + z * Math.sin(angle), z: -x * Math.sin(angle) + z * Math.cos(angle) }
}
type Box = Pick<Piece, 'x' | 'z' | 'angle' | 'w' | 'd'>
function halfSpan(box: Box, axis: number) {
  return (Math.abs(Math.cos(box.angle - axis)) * box.w + Math.abs(Math.sin(box.angle - axis)) * box.d) / 2
}
function contains(outer: Box, inner: Box) {
  const p = rotate(inner.x - outer.x, inner.z - outer.z, -outer.angle)
  return (
    Math.abs(p.x) + halfSpan(inner, outer.angle) <= outer.w / 2 + 0.001 &&
    Math.abs(p.z) + halfSpan(inner, outer.angle + Math.PI / 2) <= outer.d / 2 + 0.001
  )
}
function overlaps(a: Box, b: Box) {
  return [a.angle, b.angle, a.angle + Math.PI / 2, b.angle + Math.PI / 2].every(
    (axis) =>
      Math.abs((a.x - b.x) * Math.cos(axis) - (a.z - b.z) * Math.sin(axis)) <
      halfSpan(a, axis) + halfSpan(b, axis) - 0.001,
  )
}
const table = (p: Piece) => p.item?.kind === 'DESK' || p.item?.kind === 'BENCH'
export function onTable(top: Piece, all: Piece[]) {
  if (!table(top)) return []
  return all.filter((p) => p.device && p.y > 0 && contains(top, { ...p, w: 0, d: 0 }))
}
export function placement(room: Room, all: Piece[], moving: Piece) {
  const p = { ...moving }
  const old = all.find((o) => o.id === p.id)
  const group = [p]
  for (const child of old ? onTable(old, all) : []) {
    const delta = p.angle - old!.angle
    const v = rotate(child.x - old!.x, child.z - old!.z, delta)
    group.push({ ...child, x: p.x + v.x, z: p.z + v.z, angle: child.angle + delta })
  }
  const rest = all.filter((o) => !group.some((g) => g.id === o.id))
  const floor = { x: 0, z: 0, angle: 0, w: room.layout.width, d: room.layout.depth }
  const door = { x: -floor.w / 2 + 0.5, z: room.layout.doorZ, angle: 0, w: 1, d: 1.1 }
  let reason = ''
  if (!group.every((g) => contains(floor, g))) reason = '物件超出房间边界'
  else if (overlaps(p, door)) reason = '请留出入口通道'
  else if (p.device && p.device.modelKind !== 'LASER_CUTTER') {
    const surface = rest.find((o) => table(o) && contains(o, p))
    if (!surface) reason = '请将设备完整放在实验台或电脑桌上'
    else p.y = surface.item!.kind === 'BENCH' ? 0.9 : 0.75
  } else if (p.item?.kind === 'WHITEBOARD') {
    const north = Math.abs(Math.sin(p.angle)) < 0.01 && p.z < -floor.d / 2 + 0.28
    const west = Math.abs(Math.cos(p.angle)) < 0.01 && p.x < -floor.w / 2 + 0.28
    if (!north && !west) reason = '请将白板平行贴近北墙或西墙'
  }
  if (!reason && group.some((g) => rest.some((o) => g.y > 0 === o.y > 0 && overlaps(g, o))))
    reason = '摆放区域已被占用'
  return { group, reason }
}

export function put(room: Room, group: Piece[]): Room {
  const items = [...room.layout.items]
  const devices = [...room.devices]
  for (const p of group) {
    if (p.item) {
      const item = { ...p.item, x: p.x, z: p.z, rotationY: p.angle }
      const i = items.findIndex((o) => o.id === p.id)
      if (i < 0) items.push(item)
      else items[i] = item
    } else if (p.device) {
      const label = (p.z < -1 ? '北侧' : p.z > 1 ? '南侧' : '中央') + (p.y ? '台面' : '地面')
      const device = {
        ...p.device,
        locationLabel: label,
        position: { x: p.x, y: p.y, z: p.z, rotationY: p.angle },
      }
      const i = devices.findIndex((d) => d.id === p.id)
      if (i < 0) devices.push(device)
      else devices[i] = device
    }
  }
  return {
    layout: { ...room.layout, items },
    devices,
    stored: room.stored.filter((id) => !group.some((p) => p.id === id)),
  }
}
