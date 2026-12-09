import type { DemoActionResult, RepairSeverity } from '@/types/domain'
import type { RepairRecord } from '@/types/view'
import { DEMO_USERS } from '@/mocks/clock'
import { publishedDevices } from './roomStore'
import { LABORATORIES } from '@/mocks/laboratories'
import { REPAIR_TICKETS } from '@/mocks/repairs'
import { mockResponse, requireFound } from './mockTransport'

function toRecord(ticketId: string): RepairRecord {
  const ticket = requireFound(REPAIR_TICKETS.find((t) => t.id === ticketId), ticketId)
  const device = requireFound(publishedDevices().find((d) => d.id === ticket.deviceId), ticket.deviceId)
  const laboratory = requireFound(
    LABORATORIES.find((l) => l.id === device.laboratoryId),
    device.laboratoryId,
  )
  return { ticket, device, laboratory }
}

const byCreatedDesc = (a: RepairRecord, b: RepairRecord) =>
  a.ticket.createdAt < b.ticket.createdAt ? 1 : -1

export function listRepairTickets(): Promise<RepairRecord[]> {
  return mockResponse(REPAIR_TICKETS.map((t) => toRecord(t.id)).sort(byCreatedDesc), 320)
}

export function listMyRepairTickets(): Promise<RepairRecord[]> {
  const me = DEMO_USERS.STUDENT.id
  return mockResponse(
    REPAIR_TICKETS.filter((t) => t.reporterId === me)
      .map((t) => toRecord(t.id))
      .sort(byCreatedDesc),
    280,
  )
}

/* ---------------- 演示动作 ---------------- */

export function submitRepairDemo(input: {
  deviceId: string
  severity: RepairSeverity
  description: string
  attachmentCount: number
}): Promise<DemoActionResult> {
  const files = input.attachmentCount ? `，${input.attachmentCount} 个附件仅在本地预览、未上传` : ''
  return mockResponse(
    { demo: true as const, message: `演示提交：报修未发送${files}。尚未连接后端，设备状态不会改变。` },
    700,
  )
}

const ACTION_LABEL = { confirm: '确认故障并转入维修', resolve: '标记维修完成', close: '关闭工单' }

export function repairActionDemo(
  action: keyof typeof ACTION_LABEL,
  ticketId: string,
): Promise<DemoActionResult> {
  return mockResponse(
    { demo: true as const, message: `演示操作「${ACTION_LABEL[action]}」（${ticketId}）：尚未连接后端，数据未发生变化。` },
    400,
  )
}
