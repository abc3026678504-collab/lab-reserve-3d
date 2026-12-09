import type { DemoClock, DemoUser, TimeSlot } from '@/types/domain'

/**
 * 演示时钟：所有页面的“今天/现在”都来自这里，避免依赖真实系统日期造成页面互相矛盾。
 * 接入后端后应改为服务端返回的业务时间（Asia/Shanghai）。
 */
export const DEMO_CLOCK: DemoClock = {
  date: '2026-12-10',
  time: '10:20',
  timezone: 'Asia/Shanghai',
}

/** 演示可预约的日期窗口（含今天） */
export const BOOKING_WINDOW_DAYS = 7

export const TIME_SLOTS: TimeSlot[] = [
  { id: 'slot-1', startTime: '08:00', endTime: '10:00' },
  { id: 'slot-2', startTime: '10:00', endTime: '12:00' },
  { id: 'slot-3', startTime: '14:00', endTime: '16:00' },
  { id: 'slot-4', startTime: '16:00', endTime: '18:00' },
  { id: 'slot-5', startTime: '19:00', endTime: '21:00' },
]

/** 虚构演示用户，不对应任何真实人员 */
export const DEMO_USERS: Record<'STUDENT' | 'ADMIN', DemoUser> = {
  STUDENT: {
    id: 'stu-demo-01',
    name: '林晓舟',
    role: 'STUDENT',
    affiliation: '机械工程学院 · 演示学生',
  },
  ADMIN: {
    id: 'adm-demo-01',
    name: '周老师',
    role: 'ADMIN',
    affiliation: '实验教学中心 · 演示管理员',
  },
}
