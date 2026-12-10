/**
 * 领域类型。与 docs/FRONTEND-CONTRACT.md 保持一致。
 * 标注「可选扩展」的字段是视觉阶段为展示补充的，已在约定文件中登记。
 */

export type DeviceStatus = 'AVAILABLE' | 'MAINTENANCE' | 'DISABLED'
export type SlotStatus = 'AVAILABLE' | 'RESERVED' | 'IN_USE' | 'UNAVAILABLE'
export type ReservationStatus =
  | 'PENDING'
  | 'APPROVED'
  | 'IN_USE'
  | 'COMPLETED'
  | 'CANCELLED'
  | 'REJECTED'
  | 'EXPIRED'
export type RepairStatus = 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED'

/** 可选扩展：报修影响程度 */
export type RepairSeverity = 'LOW' | 'MEDIUM' | 'HIGH'

/** 可选扩展：3D 外观类型，仅决定场景中用哪种几何模型，不代表业务分类 */
export type DeviceModelKind =
  | 'PRINTER'
  | 'RESIN_PRINTER'
  | 'WORKSTATION'
  | 'LASER_CUTTER'
  | 'SCANNER'
  | 'CNC'
  | 'OSCILLOSCOPE'
  | 'SOLDERING'
  | 'SIGNAL_GENERATOR'
  | 'POWER_SUPPLY'
  | 'LOGIC_ANALYZER'
  | 'MICROSCOPE'
  | 'STEREOSCOPE'
  | 'BALANCE'
  | 'PH_METER'
  | 'STIRRER'
  | 'REFRACTOMETER'
  | 'COLORIMETER'
  | 'OPTICAL_BENCH'
  | 'LUX_METER'

export interface Laboratory {
  id: string
  name: string
  building: string
  room: string
  description: string
  /** 可选扩展：开放时间说明 */
  openHours?: string
  /** 可选扩展：实验室管理员显示名 */
  managerName?: string
}

export interface Device {
  id: string
  laboratoryId: string
  code: string
  name: string
  category: string
  model: string
  description: string
  specifications: { label: string; value: string }[]
  instructions: string[]
  status: DeviceStatus
  /** 场景坐标，单位米，原点为房间中心；rotationY 为弧度 */
  position: { x: number; y: number; z: number; rotationY: number }
  /** 可选扩展：3D 外观 */
  modelKind?: DeviceModelKind
  /** 可选扩展：人可读的位置描述 */
  locationLabel?: string
  /** 已收纳的设备保留台账与历史记录。 */
  stored?: boolean
  /** 可选扩展：维护/停用原因说明 */
  statusNote?: string
}

export interface TimeSlot {
  id: string
  startTime: string
  endTime: string
}

export interface DeviceAvailability {
  deviceId: string
  date: string
  slots: { slotId: string; status: SlotStatus; /** 可选扩展：不可用原因 */ note?: string }[]
}

export interface Reservation {
  id: string
  deviceId: string
  applicantName: string
  date: string
  slotId: string
  purpose: string
  status: ReservationStatus
  /** 可选扩展：演示用户标识，用于区分“我的预约” */
  applicantId?: string
  /** 可选扩展：提交时间 YYYY-MM-DD HH:mm */
  createdAt?: string
  /** 可选扩展：审批/拒绝说明 */
  reviewNote?: string
  cancelReason?: string
}

export interface RepairTicket {
  id: string
  deviceId: string
  attachments?: string[]
  reporterName: string
  description: string
  status: RepairStatus
  createdAt: string
  /** 可选扩展 */
  reporterId?: string
  severity?: RepairSeverity
  title?: string
  updatedAt?: string
  timeline?: { at: string; label: string; note?: string }[]
  /** 受影响的预约 ID（维修涉及已有预约时展示） */
  affectedReservationIds?: string[]
}

/* ---------- 视图辅助类型（服务层组装，非后端 DTO） ---------- */

export interface DemoUser {
  id: string
  name: string
  role: 'STUDENT' | 'ADMIN'
  /** 显示用的组织信息，虚构 */
  affiliation: string
}

export interface DemoClock {
  date: string
  time: string
  timezone: 'Asia/Shanghai'
}

export interface LabLayoutItem {
  id?: string
  kind: 'BENCH' | 'DESK' | 'CHAIR' | 'CABINET' | 'PLANT' | 'WHITEBOARD' | 'SINK' | 'SHELF'
  x: number
  z: number
  rotationY?: number
  /** 长宽（米），用于桌面类 */
  w?: number
  d?: number
}

export interface LabLayout {
  laboratoryId: string
  width: number
  depth: number
  /** 后墙窗户中心 x 坐标 */
  windows: number[]
  /** 门所在左墙的 z 坐标 */
  doorZ: number
  items: LabLayoutItem[]
}

export interface DashboardSummary {
  date: string
  utilization: { reserved: number; capacity: number; rate: number }
  pendingReservations: number
  activeRepairs: { open: number; inProgress: number }
  deviceStatus: Record<DeviceStatus, number>
  inUseNow: number
  labs: {
    laboratoryId: string
    name: string
    deviceCount: number
    reserved: number
    capacity: number
    status: Record<DeviceStatus, number>
  }[]
}

export interface DemoActionResult {
  demo: true
  message: string
}
