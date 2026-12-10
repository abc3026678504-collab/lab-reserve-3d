import type { DeviceStatus } from '@/types/domain'
import { api, params, type Page } from './http'

interface Context {
  deviceId: string
  deviceName: string
  deviceCode: string
  deviceStatus: DeviceStatus
  deviceDeleted: boolean
  deviceStored: boolean
  laboratoryId: string
  laboratoryName: string
  laboratoryRoom: string
}
export interface ListOptions {
  page?: number
  size?: number
  status?: string
  statuses?: string
  inUseNow?: boolean
  keyword?: string
}
export async function workflowPage<T, R>(
  path: string,
  options: ListOptions,
  convert: (row: T & Context) => R,
) {
  const result = await api<Page<T & Context>>(path + '?' + params({ ...options }))
  return { ...result, records: result.records.map(convert) }
}
export function context(row: Context) {
  return {
    device: {
      id: row.deviceId,
      name: row.deviceName,
      code: row.deviceCode,
      status: row.deviceStatus,
      stored: !!row.deviceStored,
      deleted: !!row.deviceDeleted,
    },
    laboratory: { id: row.laboratoryId, name: row.laboratoryName, room: row.laboratoryRoom },
  }
}
