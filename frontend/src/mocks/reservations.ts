import type { Reservation } from '@/types/domain'

/**
 * 演示预约记录（含演示学生“林晓舟”与其他虚构同学）。
 * 统计、时段占用与列表均由此派生，不在页面中重复书写。
 */
const ME = { applicantId: 'stu-demo-01', applicantName: '林晓舟' }

export const RESERVATIONS: Reservation[] = [
  /* ---------- 演示学生本人 ---------- */
  { id: 'r-1001', ...ME, deviceId: 'dev-a201-p01', date: '2026-12-10', slotId: 'slot-2', purpose: '课程设计：减速器外壳打样', status: 'IN_USE', createdAt: '2026-12-07 21:14' },
  { id: 'r-1002', ...ME, deviceId: 'dev-a201-w01', date: '2026-12-11', slotId: 'slot-3', purpose: '机械设计课程：轴系有限元分析', status: 'APPROVED', createdAt: '2026-12-08 13:02', reviewNote: '已批准，请提前 10 分钟到场签到。' },
  { id: 'r-1003', ...ME, deviceId: 'dev-b302-o01', date: '2026-12-12', slotId: 'slot-1', purpose: '创新项目：电机驱动板 PWM 波形测试', status: 'PENDING', createdAt: '2026-12-09 22:40' },
  { id: 'r-1004', ...ME, deviceId: 'dev-a201-l01', date: '2026-12-14', slotId: 'slot-4', purpose: '结构设计竞赛：亚克力底板切割', status: 'PENDING', createdAt: '2026-12-10 08:55' },
  { id: 'r-0991', ...ME, deviceId: 'dev-a201-s01', date: '2026-12-08', slotId: 'slot-3', purpose: '逆向建模：叶轮三维扫描', status: 'COMPLETED', createdAt: '2026-12-05 10:21' },
  { id: 'r-0985', ...ME, deviceId: 'dev-a201-p02', date: '2026-12-05', slotId: 'slot-1', purpose: '夹具样件打印', status: 'COMPLETED', createdAt: '2026-12-03 19:30' },
  { id: 'r-0979', ...ME, deviceId: 'dev-b302-s01', date: '2026-12-04', slotId: 'slot-4', purpose: '传感器模块焊接', status: 'CANCELLED', createdAt: '2026-12-02 16:48' },
  { id: 'r-0970', ...ME, deviceId: 'dev-a201-c01', date: '2026-12-03', slotId: 'slot-2', purpose: '铝合金连接件加工', status: 'REJECTED', createdAt: '2026-12-01 09:12', reviewNote: '该时段已安排课程教学，请改选其他时段。' },
  { id: 'r-0962', ...ME, deviceId: 'dev-a201-w02', date: '2026-12-01', slotId: 'slot-5', purpose: '毕业设计建模', status: 'EXPIRED', createdAt: '2026-11-29 20:05', reviewNote: '超过签到时间未到场，系统标记为已过期。' },

  /* ---------- 其他虚构同学 ---------- */
  { id: 'r-1010', applicantId: 'stu-demo-02', applicantName: '王一凡', deviceId: 'dev-a201-p02', date: '2026-12-10', slotId: 'slot-2', purpose: '机器人底盘支架打印', status: 'IN_USE', createdAt: '2026-12-08 11:20' },
  { id: 'r-1011', applicantId: 'stu-demo-03', applicantName: '陈思远', deviceId: 'dev-a201-w02', date: '2026-12-10', slotId: 'slot-3', purpose: '流体仿真课程作业', status: 'APPROVED', createdAt: '2026-12-08 15:45' },
  { id: 'r-1012', applicantId: 'stu-demo-04', applicantName: '赵可欣', deviceId: 'dev-a201-l01', date: '2026-12-10', slotId: 'slot-3', purpose: '建筑模型椴木板切割', status: 'APPROVED', createdAt: '2026-12-07 18:03' },
  { id: 'r-1013', applicantId: 'stu-demo-05', applicantName: '何嘉言', deviceId: 'dev-b302-o01', date: '2026-12-10', slotId: 'slot-2', purpose: '开关电源纹波测量', status: 'IN_USE', createdAt: '2026-12-08 09:30' },
  { id: 'r-1014', applicantId: 'stu-demo-06', applicantName: '孙若溪', deviceId: 'dev-b302-s01', date: '2026-12-10', slotId: 'slot-4', purpose: '智能车主控板焊接', status: 'APPROVED', createdAt: '2026-12-09 10:12' },
  { id: 'r-1015', applicantId: 'stu-demo-07', applicantName: '唐亦衡', deviceId: 'dev-a201-p01', date: '2026-12-10', slotId: 'slot-3', purpose: '无人机机臂打印', status: 'PENDING', createdAt: '2026-12-10 07:58' },
  { id: 'r-1016', applicantId: 'stu-demo-08', applicantName: '宋知夏', deviceId: 'dev-a201-s01', date: '2026-12-10', slotId: 'slot-4', purpose: '文物复制品扫描建模', status: 'PENDING', createdAt: '2026-12-10 09:05' },
  { id: 'r-1017', applicantId: 'stu-demo-09', applicantName: '许明川', deviceId: 'dev-b302-g01', date: '2026-12-11', slotId: 'slot-1', purpose: '滤波器频响测试', status: 'PENDING', createdAt: '2026-12-09 20:16' },
  { id: 'r-1018', applicantId: 'stu-demo-10', applicantName: '林一诺', deviceId: 'dev-b302-w01', date: '2026-12-11', slotId: 'slot-2', purpose: 'PCB 布线与 DRC 检查', status: 'PENDING', createdAt: '2026-12-10 08:31' },
  { id: 'r-1019', applicantId: 'stu-demo-05', applicantName: '何嘉言', deviceId: 'dev-a201-c01', date: '2026-12-10', slotId: 'slot-1', purpose: '电机座铣削', status: 'COMPLETED', createdAt: '2026-12-06 14:22' },
  { id: 'r-1020', applicantId: 'stu-demo-03', applicantName: '陈思远', deviceId: 'dev-a201-w01', date: '2026-12-10', slotId: 'slot-1', purpose: '网格划分与求解', status: 'COMPLETED', createdAt: '2026-12-07 22:10' },
  { id: 'r-1021', applicantId: 'stu-demo-02', applicantName: '王一凡', deviceId: 'dev-b302-a01', date: '2026-12-12', slotId: 'slot-3', purpose: 'CAN 总线通信调试', status: 'APPROVED', createdAt: '2026-12-09 12:40' },
  { id: 'r-1022', applicantId: 'stu-demo-04', applicantName: '赵可欣', deviceId: 'dev-a201-p02', date: '2026-12-11', slotId: 'slot-4', purpose: '模型连接件打印', status: 'APPROVED', createdAt: '2026-12-09 17:26' },
  { id: 'r-1023', applicantId: 'stu-demo-07', applicantName: '唐亦衡', deviceId: 'dev-b302-o02', date: '2026-12-10', slotId: 'slot-5', purpose: '飞控 IMU 信号观测', status: 'APPROVED', createdAt: '2026-12-08 21:50' },
  { id: 'r-1024', applicantId: 'stu-demo-08', applicantName: '宋知夏', deviceId: 'dev-a201-w02', date: '2026-12-13', slotId: 'slot-2', purpose: '渲染输出', status: 'REJECTED', createdAt: '2026-12-09 08:15', reviewNote: '用途与设备开放范围不符，请改用公共机房。' },
  { id: 'r-1025', applicantId: 'stu-demo-04', applicantName: '赵可欣', deviceId: 'dev-b302-u01', date: '2026-12-10', slotId: 'slot-1', purpose: '运放电路供电测试', status: 'COMPLETED', createdAt: '2026-12-08 19:00' },
  { id: 'r-1026', applicantId: 'stu-demo-10', applicantName: '林一诺', deviceId: 'dev-a201-c01', date: '2026-12-10', slotId: 'slot-3', purpose: '轴承座精加工', status: 'APPROVED', createdAt: '2026-12-08 16:34' },
  { id: 'r-1027', applicantId: 'stu-demo-09', applicantName: '许明川', deviceId: 'dev-b302-o02', date: '2026-12-10', slotId: 'slot-3', purpose: '运放带宽测量', status: 'APPROVED', createdAt: '2026-12-09 11:08' },
  { id: 'r-1009', applicantId: 'stu-demo-09', applicantName: '许明川', deviceId: 'dev-b302-s02', date: '2026-12-12', slotId: 'slot-2', purpose: '电源模块返修焊接', status: 'APPROVED', createdAt: '2026-12-06 15:12', reviewNote: '设备已转入维修，此预约受影响，待管理员联系调整。' },
]

/**
 * 课程教学等占用（非个人预约），使相关时段在演示中不可预约。
 */
export const SCHEDULE_BLOCKS: { laboratoryId: string; date: string; slotId: string; reason: string }[] = [
  { laboratoryId: 'lab-a201', date: '2026-12-12', slotId: 'slot-1', reason: '课程教学占用' },
  { laboratoryId: 'lab-b302', date: '2026-12-11', slotId: 'slot-3', reason: '课程教学占用' },
  { laboratoryId: 'lab-b302', date: '2026-12-11', slotId: 'slot-4', reason: '课程教学占用' },
  { laboratoryId: 'lab-a201', date: '2026-12-13', slotId: 'slot-5', reason: '周日晚间闭馆' },
  { laboratoryId: 'lab-b302', date: '2026-12-13', slotId: 'slot-5', reason: '周日晚间闭馆' },
]
