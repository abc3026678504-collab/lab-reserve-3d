import type { Component } from 'vue'
import {
  Ban,
  CalendarCheck,
  CalendarX,
  CircleCheck,
  CircleDot,
  CircleSlash,
  CircleX,
  Clock,
  Hourglass,
  Play,
  Timer,
  Wrench,
  Archive,
  TriangleExclamationPoint,
  CircleExclamationPoint,
  Info,
} from '@lucide/vue'
import type {
  DeviceStatus,
  RepairSeverity,
  RepairStatus,
  ReservationStatus,
  SlotStatus,
} from '@/types/domain'

/**
 * 语义状态码 → 展示（文案 + 色调 + 图标）的唯一映射处。
 * 组件只根据状态码取展示信息，不反向从颜色或中文推断业务状态。
 */
export type Tone = 'teal' | 'blue' | 'violet' | 'amber' | 'red' | 'gray'

export interface StatusView {
  label: string
  tone: Tone
  icon: Component
  hint?: string
}

export const DEVICE_STATUS: Record<DeviceStatus, StatusView> = {
  AVAILABLE: { label: '正常', tone: 'teal', icon: CircleCheck, hint: '设备运行正常，可选择空闲时段预约' },
  MAINTENANCE: { label: '维护中', tone: 'amber', icon: Wrench, hint: '已确认维修，暂停新预约' },
  DISABLED: { label: '已停用', tone: 'gray', icon: Ban, hint: '设备停用，不接受预约' },
}

export const SLOT_STATUS: Record<SlotStatus, StatusView> = {
  AVAILABLE: { label: '可预约', tone: 'teal', icon: CircleCheck },
  RESERVED: { label: '已被预约', tone: 'blue', icon: CalendarCheck },
  IN_USE: { label: '使用中', tone: 'violet', icon: Play },
  UNAVAILABLE: { label: '不可用', tone: 'gray', icon: CircleSlash },
}

export const RESERVATION_STATUS: Record<ReservationStatus, StatusView> = {
  PENDING: { label: '待审批', tone: 'amber', icon: Hourglass },
  APPROVED: { label: '已批准', tone: 'blue', icon: CalendarCheck },
  IN_USE: { label: '使用中', tone: 'violet', icon: Play },
  COMPLETED: { label: '已完成', tone: 'teal', icon: CircleCheck },
  CANCELLED: { label: '已取消', tone: 'gray', icon: CircleX },
  REJECTED: { label: '已拒绝', tone: 'red', icon: Ban },
  EXPIRED: { label: '已过期', tone: 'gray', icon: CalendarX },
}

export const REPAIR_STATUS: Record<RepairStatus, StatusView> = {
  OPEN: { label: '待确认', tone: 'amber', icon: CircleDot, hint: '已提交，管理员尚未确认故障' },
  IN_PROGRESS: { label: '维修中', tone: 'blue', icon: Timer, hint: '已确认故障，设备转为维护中' },
  RESOLVED: { label: '已修复', tone: 'teal', icon: CircleCheck },
  CLOSED: { label: '已关闭', tone: 'gray', icon: Archive },
}

export const REPAIR_SEVERITY: Record<RepairSeverity, StatusView & { description: string }> = {
  LOW: { label: '轻微', tone: 'gray', icon: Info, description: '不影响主要功能，可继续使用' },
  MEDIUM: { label: '一般', tone: 'amber', icon: CircleExclamationPoint, description: '部分功能异常，影响使用效果' },
  HIGH: { label: '严重', tone: 'red', icon: TriangleExclamationPoint, description: '无法使用或存在安全隐患' },
}

/**
 * 场景显示状态：设备本体状态优先，其次是所选时段占用。
 */
export type SceneStatus = 'AVAILABLE' | 'RESERVED' | 'IN_USE' | 'UNAVAILABLE' | 'MAINTENANCE' | 'DISABLED'

export function toSceneStatus(device: DeviceStatus, slot: SlotStatus | undefined): SceneStatus {
  if (device === 'MAINTENANCE') return 'MAINTENANCE'
  if (device === 'DISABLED') return 'DISABLED'
  return slot ?? 'UNAVAILABLE'
}

export const SCENE_STATUS: Record<SceneStatus, StatusView & { color: string }> = {
  AVAILABLE: { ...SLOT_STATUS.AVAILABLE, color: '#1F8A7D' },
  RESERVED: { ...SLOT_STATUS.RESERVED, color: '#3D6A96' },
  IN_USE: { ...SLOT_STATUS.IN_USE, color: '#6C5BA8' },
  UNAVAILABLE: { label: '时段不可约', tone: 'gray', icon: Clock, color: '#8C9297' },
  MAINTENANCE: { ...DEVICE_STATUS.MAINTENANCE, color: '#C7862A' },
  DISABLED: { ...DEVICE_STATUS.DISABLED, color: '#5F666C' },
}

export const SCENE_LEGEND_ORDER: SceneStatus[] = [
  'AVAILABLE',
  'RESERVED',
  'IN_USE',
  'UNAVAILABLE',
  'MAINTENANCE',
  'DISABLED',
]

/** 旧记录中的系统说明带有关联工单号，用户在工单页仍可查看完整编号。 */
export function displayNote(note?: string) {
  if (!note) return ''
  if (/^维修工单 [\w-]+$/.test(note)) return '管理员已确认故障，设备正在维修。'
  return note.replace(/^设备转入维修，工单 [\w-]+，管理员已(取消|拒绝)该预约$/,
    '设备正在维修，管理员已$1这条预约。')
}
