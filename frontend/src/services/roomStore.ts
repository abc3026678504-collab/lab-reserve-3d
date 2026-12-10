import type { Device, LabLayout } from '@/types/domain'
import { api } from './http'
export interface Room {
  layout: LabLayout
  devices: Device[]
  stored: string[]
}
export interface Edition {
  revision: number
  published: Room
  draft?: Room
}
export const readEdition = (id: string) =>
  api<Edition>('/admin/laboratories/' + encodeURIComponent(id) + '/edition')
export const writeEdition = (room: Room, revision: number, publish: boolean) =>
  api<number>(
    '/admin/laboratories/' + encodeURIComponent(room.layout.laboratoryId) + '/edition',
    'PUT',
    { room, revision, publish },
  )
