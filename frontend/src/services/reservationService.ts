import type { DemoActionResult, ReservationStatus } from '@/types/domain'
import type { ReservationRecord } from '@/types/view'
import { DEMO_CLOCK, DEMO_USERS, TIME_SLOTS } from '@/mocks/clock'
import { publishedDevices } from './roomStore'
import { LABORATORIES } from '@/mocks/laboratories'
import { RESERVATIONS } from '@/mocks/reservations'
import { mockResponse, requireFound } from './mockTransport'

function toRecord(reservationId: string): ReservationRecord {
  const reservation = requireFound(RESERVATIONS.find((r) => r.id === reservationId), reservationId)
  const device = requireFound(publishedDevices().find((d) => d.id === reservation.deviceId), reservation.deviceId)
  const laboratory = requireFound(
    LABORATORIES.find((l) => l.id === device.laboratoryId),
    device.laboratoryId,
  )
  const slot = requireFound(TIME_SLOTS.find((s) => s.id === reservation.slotId), reservation.slotId)
  return { reservation, device, laboratory, slot }
}

/** 日期倒序、同日按时段倒序 */
function byDateDesc(a: ReservationRecord, b: ReservationRecord): number {
  const ka = `${a.reservation.date} ${a.slot.startTime}`
  const kb = `${b.reservation.date} ${b.slot.startTime}`
  return ka < kb ? 1 : ka > kb ? -1 : 0
}

export function listMyReservations(): Promise<ReservationRecord[]> {
  const me = DEMO_USERS.STUDENT.id
  const records = RESERVATIONS.filter((r) => r.applicantId === me).map((r) => toRecord(r.id))
  return mockResponse(records.sort(byDateDesc), 320)
}

export function listAdminReservations(): Promise<ReservationRecord[]> {
  const records = RESERVATIONS.map((r) => toRecord(r.id))
  return mockResponse(records.sort(byDateDesc), 320)
}

/* ---------------- 演示动作：只返回反馈，不修改任何数据 ---------------- */

const NOT_CONNECTED = '尚未连接后端，数据未发生变化。'

export function submitReservationDemo(input: {
  deviceId: string
  date: string
  slotIds: string[]
  purpose: string
}): Promise<DemoActionResult> {
  return mockResponse(
    {
      demo: true as const,
      message: `演示提交：${input.slotIds.length} 个时段的预约申请未发送。${NOT_CONNECTED}`,
    },
    700,
  )
}

const ACTION_LABEL: Record<string, string> = {
  cancel: '取消预约',
  checkIn: '签到',
  approve: '批准预约',
  reject: '拒绝预约',
}

export function reservationActionDemo(
  action: 'cancel' | 'checkIn' | 'approve' | 'reject',
  reservationId: string,
): Promise<DemoActionResult> {
  return mockResponse(
    { demo: true as const, message: `演示操作「${ACTION_LABEL[action]}」（${reservationId}）：${NOT_CONNECTED}` },
    400,
  )
}

/** 演示界面中哪些状态展示哪些按钮——仅控制显示，正式校验由服务端负责 */
export const DEMO_STUDENT_ACTIONS: Partial<Record<ReservationStatus, ('cancel' | 'checkIn')[]>> = {
  PENDING: ['cancel'],
  APPROVED: ['checkIn', 'cancel'],
}

/** 演示时钟与默认签到窗口；正式联调时取服务端给出的操作窗口。 */
export function checkInRestriction({ reservation, device, slot }: ReservationRecord): string {
  if (device.status !== 'AVAILABLE') return '设备当前不可用'
  const now = Date.parse(`${DEMO_CLOCK.date}T${DEMO_CLOCK.time}:00+08:00`)
  const start = Date.parse(`${reservation.date}T${slot.startTime}:00+08:00`)
  const end = Date.parse(`${reservation.date}T${slot.endTime}:00+08:00`)
  const windowMs = 15 * 60_000
  if (now < start - windowMs) {
    const opens = new Intl.DateTimeFormat('zh-CN', {
      timeZone: 'Asia/Shanghai', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false,
    }).format(start - windowMs)
    return `${opens} 开放签到`
  }
  return now > start + windowMs || now >= end ? '签到时间已过' : ''
}
