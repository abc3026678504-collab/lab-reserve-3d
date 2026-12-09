import type { Device, Laboratory, RepairTicket, Reservation, TimeSlot } from './domain'

/**
 * 页面使用的组合视图（由服务适配层拼装）。
 * 接入后端时可由接口直接返回，或在适配层用多个接口组合，页面无需改动。
 */
export interface ReservationRecord {
  reservation: Reservation
  device: Device
  laboratory: Laboratory
  slot: TimeSlot
}

export interface RepairRecord {
  ticket: RepairTicket
  device: Device
  laboratory: Laboratory
}
