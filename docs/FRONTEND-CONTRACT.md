# 前端与后续开发衔接约定 v0.1

本文件固定视觉阶段的语义与数据边界。它不是已经实现的后端 API；正式路由、DTO、分页结构将在后端阶段补充。

## 原则

- 组件 → 服务适配层 → 模拟数据。后续替换适配层，不重写页面布局。
- 组件不直接读写 localStorage 充当数据库，不硬编码真实服务地址。
- 日期使用 `YYYY-MM-DD`，时刻使用 `HH:mm`，业务时区为 Asia/Shanghai。
- ID 使用字符串；显示名称、颜色与内部状态码分离。
- 视图可保留筛选、排序、选中设备、弹窗开关等本地状态。
- 正式业务动作暂不落地：预约、审批、取消、签到、报修提交、维修确认等只返回明确的演示反馈。

## 建议类型

```ts
type DeviceStatus = 'AVAILABLE' | 'MAINTENANCE' | 'DISABLED'
type SlotStatus = 'AVAILABLE' | 'RESERVED' | 'IN_USE' | 'UNAVAILABLE'
type ReservationStatus =
  | 'PENDING' | 'APPROVED' | 'IN_USE' | 'COMPLETED'
  | 'CANCELLED' | 'REJECTED' | 'EXPIRED'
type RepairStatus = 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED'

interface Laboratory {
  id: string
  name: string
  building: string
  room: string
  description: string
}

interface Device {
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
  position: { x: number; y: number; z: number; rotationY: number }
}

interface TimeSlot {
  id: string
  startTime: string
  endTime: string
}

interface DeviceAvailability {
  deviceId: string
  date: string
  slots: { slotId: string; status: SlotStatus }[]
}

interface Reservation {
  id: string
  deviceId: string
  applicantName: string
  date: string
  slotId: string
  purpose: string
  status: ReservationStatus
}

interface RepairTicket {
  id: string
  deviceId: string
  reporterName: string
  description: string
  status: RepairStatus
  createdAt: string
}
```

## 重要区别

`Device.status` 描述设备本体是否正常、维修或停用；预约占用属于某个日期与时段的 `SlotStatus`。不要把“已预约”永久写成设备状态，否则换日期后展示会出错。

场景可根据选定日期、时段把设备本体状态与时段占用组合为展示颜色。此阶段仅依据模拟数据展示，不实现服务端可约性判定。

## 建议服务读取方法

`listLaboratories()`、`listDevices(laboratoryId)`、`getDeviceAvailability(deviceId, date)`、`listMyReservations()`、`listAdminReservations()`、`listRepairTickets()`、`getDashboardSummary()`。

这些名称是本地适配层的建议，不是 HTTP 接口承诺。采用 Promise 返回数据，便于后续接入真实 API 和加载状态。

## 演示一致性

- 同一设备在场景、详情、预约记录和管理表格中必须使用相同 ID、名称和编号。
- 使用统一的演示日期或明确的模拟时钟，避免不同页面展示相互矛盾的“今天”。不要依赖文档创建日长期充当今天。
- 看板数字应能对应模拟数据，统计口径说明清楚；不能随机生成每次刷新变化的数字。
- 如需扩展类型以支持设计，可添加可选字段并更新本文件；不自行扩展产品业务范围。

## 视觉阶段已登记的可选扩展字段

以下字段已作为可选属性加入 `frontend/src/types/domain.ts`，仅用于界面呈现，不代表正式后端必须字段：

- `Laboratory`：`openHours?`、`managerName?`
- `Device`：`modelKind?`（决定 3D 几何模型外观）、`locationLabel?`、`statusNote?`、`stored?`（已收纳设备在台账中显示停用）
- `DeviceAvailability.slots[]`：`note?`（不可用/占用原因说明）
- `Reservation`：`applicantId?`、`createdAt?`、`reviewNote?`
- `RepairTicket`：`reporterId?`、`severity?`（`'LOW' | 'MEDIUM' | 'HIGH'`）、`title?`、`updatedAt?`、`timeline?`、`affectedReservationIds?`

## 空间布置

`LabLayoutItem.id` 标识同一家具，默认布局按房间和序号生成稳定标识。设备沿用台账 ID。每间实验室独立保存发布版本与编辑草稿，包含家具、设备和已收纳设备 ID。学生端和工作台只读取发布版本。当前适配层使用同源浏览器存储，后续接后端时应将发布版本和台账变更一并写入，并在服务端校验权限、版本及预约和报修约束。
