import type { Device, LabLayout } from '@/types/domain'
import { DEVICES } from '@/mocks/devices'
import { LAB_LAYOUTS } from '@/mocks/layouts'
import { RESERVATIONS } from '@/mocks/reservations'
import { REPAIR_TICKETS } from '@/mocks/repairs'

export interface Room {
  layout: LabLayout
  devices: Device[]
  stored: string[]
}
interface Edition {
  revision: number
  published: Room
  draft?: Room
}
export const roomKey = (id: string) => 'labspace.layout.v1.' + id
export const roomOptions = LAB_LAYOUTS.map((layout) => layout.laboratoryId)
export const deviceTemplates = DEVICES.filter(
  (d, i) => DEVICES.findIndex((other) => other.modelKind === d.modelKind) === i,
)

export function readEdition(id: string): Edition {
  let raw: string | null = null
  try {
    raw = localStorage.getItem(roomKey(id))
  } catch {
    /* Private browsing may permit only the default layout. */
  }
  if (raw) return JSON.parse(raw) as Edition
  const layout = structuredClone(LAB_LAYOUTS.find((l) => l.laboratoryId === id)!)
  layout.items.forEach((f, i) => {
    f.id = id + '-f' + i
  })
  return {
    revision: 0,
    published: { layout, devices: structuredClone(DEVICES.filter((d) => d.laboratoryId === id)), stored: [] },
  }
}

export async function writeEdition(room: Room, revision: number, publish: boolean) {
  const id = room.layout.laboratoryId
  const commit = () => {
    const latest = readEdition(id)
    if (latest.revision !== revision) throw Error('此实验室已在其他标签页修改，请刷新后继续。')
    const next = publish ? { published: room } : { published: latest.published, draft: room }
    localStorage.setItem(roomKey(id), JSON.stringify({ ...next, revision: revision + 1 }))
    return revision + 1
  }
  return navigator.locks ? navigator.locks.request(roomKey(id), commit) : commit()
}

export function publishedDevices(placedOnly = false): Device[] {
  return roomOptions.flatMap((id) => {
    const room = readEdition(id).published
    return room.devices.flatMap((d) => {
      if (!room.stored.includes(d.id)) return [d]
      return placedOnly
        ? []
        : [
            {
              ...d,
              stored: true,
              status: 'DISABLED' as const,
              statusNote: '设备已收纳',
              locationLabel: '库房',
            },
          ]
    })
  })
}

export function storageRestriction(id: string) {
  if (RESERVATIONS.some((r) => r.deviceId === id && ['PENDING', 'APPROVED', 'IN_USE'].includes(r.status)))
    return '设备有关联的待处理或使用中预约，暂时无法收纳。'
  if (REPAIR_TICKETS.some((t) => t.deviceId === id && ['OPEN', 'IN_PROGRESS'].includes(t.status)))
    return '设备有未结报修工单，暂时无法收纳。'
  return ''
}
