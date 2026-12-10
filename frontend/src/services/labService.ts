import type { Device, DeviceAvailability, Laboratory, SlotStatus, TimeSlot } from '@/types/domain'
import type { Room } from './roomStore'
import { api, params } from './http'

export const listLaboratories = () => api<Laboratory[]>('/laboratories')
export const listDevices = (laboratoryId?: string) =>
  api<Device[]>('/devices?' + params({ laboratoryId }))
export const listPlacedDevices = (laboratoryId: string) =>
  api<Device[]>('/devices?' + params({ laboratoryId, placedOnly: 'true' }))
export const getDevice = (id: string) => api<Device>('/devices/' + encodeURIComponent(id))
export const getLabLayout = async (id: string) =>
  (await api<Room>('/laboratories/' + encodeURIComponent(id) + '/layout')).layout
export const listTimeSlots = () => api<TimeSlot[]>('/time-slots')
export const bookingWindow = () => api<{ dates: string[]; serverTime: string }>('/booking-dates')
export const getDeviceAvailability = (id: string, date: string) =>
  api<DeviceAvailability>('/devices/' + encodeURIComponent(id) + '/availability?' + params({ date }))
export const listLabSlotOccupancy = (id: string, date: string, slotId: string) =>
  api<Record<string, SlotStatus>>(
    '/laboratories/' + encodeURIComponent(id) + '/occupancy?' + params({ date, slotId }),
  )
