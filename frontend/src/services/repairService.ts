import type { RepairTicket, RepairSeverity } from '@/types/domain'
import type { RepairRecord } from '@/types/view'
import { api } from './http'
import { context, workflowPage, type ListOptions } from './workflow'
export function listRepairs(mine: boolean, options: ListOptions = {}) {
  return workflowPage<RepairTicket, RepairRecord>(
    mine ? '/my/repairs' : '/admin/repairs',
    options,
    (row) => ({ ...context(row), ticket: row }),
  )
}
export function submitRepair(input: {
  deviceId: string
  title: string
  description: string
  severity: RepairSeverity
  attachments: string[]
}) {
  return api<RepairTicket>('/repairs', 'POST', input)
}
export async function upload(file: File) {
  const data = new FormData()
  data.append('file', file)
  return (await api<{ url: string }>('/files/upload', 'POST', data)).url
}
