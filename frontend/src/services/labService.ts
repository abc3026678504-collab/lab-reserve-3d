import type {
  Device,
  DeviceAvailability,
  LabLayout,
  Laboratory,
  SlotStatus,
  TimeSlot,
} from '@/types/domain'
import { BOOKING_WINDOW_DAYS, DEMO_CLOCK, TIME_SLOTS } from '@/mocks/clock'
import { LABORATORIES } from '@/mocks/laboratories'
import { publishedDevices, readEdition } from './roomStore'

import { RESERVATIONS, SCHEDULE_BLOCKS } from '@/mocks/reservations'
import { addDays, compareDate } from '@/utils/date'
import { mockResponse, requireFound } from './mockTransport'

/* ---------------- 读取 ---------------- */

export function listLaboratories(): Promise<Laboratory[]> {
  return mockResponse(LABORATORIES)
}

export function listDevices(laboratoryId?: string): Promise<Device[]> {
  const list = publishedDevices()
  if (laboratoryId) return mockResponse(list.filter(d => d.laboratoryId === laboratoryId))
  return mockResponse(list)
}

export function listPlacedDevices(laboratoryId: string): Promise<Device[]> {
  return mockResponse(publishedDevices(true).filter(d => d.laboratoryId === laboratoryId))
}

export function getDevice(deviceId: string): Promise<Device> {
  return mockResponse(requireFound(publishedDevices().find((d) => d.id === deviceId), deviceId))
}

export function getLabLayout(laboratoryId: string): Promise<LabLayout> {
  return mockResponse(
    readEdition(laboratoryId).published.layout,
    120,
  )
}

export function listTimeSlots(): Promise<TimeSlot[]> {
  return mockResponse(TIME_SLOTS, 60)
}

/** 演示可预约的日期列表（演示时钟当天起 N 天） */
export function listBookingDates(): string[] {
  return Array.from({ length: BOOKING_WINDOW_DAYS }, (_, i) => addDays(DEMO_CLOCK.date, i))
}

/**
 * 计算单台设备某日的时段占用。
 * 仅为视觉演示的近似规则（设备状态 → 已过时段 → 课程占用 → 已有预约 → 可预约），
 * 正式可约性与冲突判定必须由服务端完成。
 */
function computeAvailability(device: Device, date: string): DeviceAvailability {
  const lastDate = addDays(DEMO_CLOCK.date, BOOKING_WINDOW_DAYS - 1)
  const slots = TIME_SLOTS.map((slot) => {
    const result = (status: SlotStatus, note?: string) => ({ slotId: slot.id, status, note })

    if (device.status === 'MAINTENANCE') return result('UNAVAILABLE', '设备维护中')
    if (device.status === 'DISABLED') return result('UNAVAILABLE', '设备已停用')

    const reservation = RESERVATIONS.find(
      (r) =>
        r.deviceId === device.id &&
        r.date === date &&
        r.slotId === slot.id &&
        ['PENDING', 'APPROVED', 'IN_USE'].includes(r.status),
    )
    if (reservation?.status === 'IN_USE') return result('IN_USE', `${reservation.applicantName} 使用中`)

    const isPast =
      compareDate(date, DEMO_CLOCK.date) < 0 ||
      (date === DEMO_CLOCK.date && slot.endTime <= DEMO_CLOCK.time)
    if (isPast) return result('UNAVAILABLE', '已过时段')
    if (compareDate(date, lastDate) > 0) return result('UNAVAILABLE', '未开放预约')

    const block = SCHEDULE_BLOCKS.find(
      (b) => b.laboratoryId === device.laboratoryId && b.date === date && b.slotId === slot.id,
    )
    if (block) return result('UNAVAILABLE', block.reason)

    if (reservation) {
      return result('RESERVED', reservation.status === 'PENDING' ? '已有待审批申请' : '已被预约')
    }
    return result('AVAILABLE')
  })
  return { deviceId: device.id, date, slots }
}

export function getDeviceAvailability(deviceId: string, date: string): Promise<DeviceAvailability> {
  const device = requireFound(publishedDevices().find((d) => d.id === deviceId), deviceId)
  return mockResponse(computeAvailability(device, date), 180)
}

/** 场景着色用：某实验室全部设备在指定日期、时段的占用状态 */
export function listLabSlotOccupancy(
  laboratoryId: string,
  date: string,
  slotId: string,
): Promise<Record<string, SlotStatus>> {
  const map: Record<string, SlotStatus> = {}
  for (const device of publishedDevices(true).filter((d) => d.laboratoryId === laboratoryId)) {
    const slot = computeAvailability(device, date).slots.find((s) => s.slotId === slotId)
    map[device.id] = slot?.status ?? 'UNAVAILABLE'
  }
  return mockResponse(map, 120)
}

/** 当前演示时刻所在（或下一个）时段，用于场景默认查看时段 */
export function currentOrNextSlotId(): string {
  const now = DEMO_CLOCK.time
  const current = TIME_SLOTS.find((s) => s.startTime <= now && now < s.endTime)
  if (current) return current.id
  return (TIME_SLOTS.find((s) => s.startTime > now) ?? TIME_SLOTS[0]).id
}
