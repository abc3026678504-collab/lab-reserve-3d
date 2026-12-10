import type { Reservation, ReservationStatus } from '@/types/domain'
import type { ReservationRecord } from '@/types/view'
import { api } from './http'
import { context, workflowPage, type ListOptions } from './workflow'

export function listReservations(mine: boolean, options: ListOptions = {}) {
  return workflowPage<Reservation & { startTime: string; endTime: string }, ReservationRecord>(
    mine ? '/my/reservations' : '/admin/reservations',
    options,
    (row) => ({
      ...context(row),
      reservation: row,
      slot: { id: row.slotId, startTime: row.startTime, endTime: row.endTime },
    }),
  )
}
export function submitReservation(input: {
  deviceId: string
  date: string
  slotIds: string[]
  purpose: string
}) {
  return api<Reservation[]>('/reservations', 'POST', input)
}
export const STUDENT_ACTIONS: Partial<Record<ReservationStatus, ('cancel' | 'checkIn')[]>> = {
  PENDING: ['cancel'],
  APPROVED: ['checkIn', 'cancel'],
}
export function studentAction(id: string, action: 'cancel' | 'checkIn') {
  return api(
    '/reservations/' + encodeURIComponent(id) + '/' + (action === 'checkIn' ? 'check-in' : 'cancel'),
    'POST',
  )
}
export interface BookingPolicy {
  earlyCheckInMinutes: number
  lateCheckInMinutes: number
  cancellationMinutes: number
}
export function checkInRestriction(row: ReservationRecord, now: number, policy: BookingPolicy | null) {
  if (!policy) return '正在读取签到时间'
  if (row.device.deleted || row.device.stored || row.device.status !== 'AVAILABLE')
    return '设备当前不可用'
  const start = Date.parse(row.reservation.date + 'T' + row.slot.startTime + ':00+08:00')
  const end = Date.parse(row.reservation.date + 'T' + row.slot.endTime + ':00+08:00')
  const opens = start - policy.earlyCheckInMinutes * 60000
  if (now < opens)
    return (
      new Intl.DateTimeFormat('zh-CN', {
        timeZone: 'Asia/Shanghai',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
      }).format(opens) + ' 开放签到'
    )
  return now >= end || now > start + policy.lateCheckInMinutes * 60000 ? '签到时间已过' : ''
}
