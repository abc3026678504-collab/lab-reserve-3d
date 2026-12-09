import type { DashboardSummary, DeviceStatus } from '@/types/domain'
import { DEMO_CLOCK, TIME_SLOTS } from '@/mocks/clock'
import { publishedDevices } from './roomStore'
import { LABORATORIES } from '@/mocks/laboratories'
import { RESERVATIONS } from '@/mocks/reservations'
import { REPAIR_TICKETS } from '@/mocks/repairs'
import { mockResponse } from './mockTransport'

/**
 * 工作台指标，全部由模拟数据即时计算（不随机）。口径：
 * - 今日预约占用率 = 今日「已批准 / 使用中 / 已完成」预约时段数 ÷（可用设备数 × 每日时段数）
 * - 待审批 = 状态为 PENDING 的预约数
 * - 待处理报修 = OPEN（待确认）+ IN_PROGRESS（维修中）
 */
const OCCUPYING = ['APPROVED', 'IN_USE', 'COMPLETED']

function countStatus(deviceIds: string[]): Record<DeviceStatus, number> {
  const counts: Record<DeviceStatus, number> = { AVAILABLE: 0, MAINTENANCE: 0, DISABLED: 0 }
  for (const d of publishedDevices()) if (deviceIds.includes(d.id)) counts[d.status] += 1
  return counts
}

export function getDashboardSummary(): Promise<DashboardSummary> {
  const today = DEMO_CLOCK.date
  const todayOccupied = RESERVATIONS.filter(
    (r) => r.date === today && OCCUPYING.includes(r.status),
  )

  const labs = LABORATORIES.map((lab) => {
    const devices = publishedDevices().filter((d) => d.laboratoryId === lab.id)
    const available = devices.filter((d) => d.status === 'AVAILABLE')
    const reserved = todayOccupied.filter((r) => available.some((d) => d.id === r.deviceId)).length
    return {
      laboratoryId: lab.id,
      name: `${lab.name} ${lab.room}`,
      deviceCount: devices.length,
      reserved,
      capacity: available.length * TIME_SLOTS.length,
      status: countStatus(devices.map((d) => d.id)),
    }
  })

  const reserved = labs.reduce((s, l) => s + l.reserved, 0)
  const capacity = labs.reduce((s, l) => s + l.capacity, 0)

  const summary: DashboardSummary = {
    date: today,
    utilization: { reserved, capacity, rate: capacity ? reserved / capacity : 0 },
    pendingReservations: RESERVATIONS.filter((r) => r.status === 'PENDING').length,
    activeRepairs: {
      open: REPAIR_TICKETS.filter((t) => t.status === 'OPEN').length,
      inProgress: REPAIR_TICKETS.filter((t) => t.status === 'IN_PROGRESS').length,
    },
    deviceStatus: countStatus(publishedDevices().map((d) => d.id)),
    inUseNow: RESERVATIONS.filter((r) => r.date === today && r.status === 'IN_USE').length,
    labs,
  }
  return mockResponse(summary, 300)
}
