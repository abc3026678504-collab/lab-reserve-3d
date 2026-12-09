/** 服务适配层统一出口。页面只从这里读取数据。 */
export * from './labService'
export * from './reservationService'
export * from './repairService'
export * from './dashboardService'
export { DEMO_CLOCK, DEMO_USERS, TIME_SLOTS } from '@/mocks/clock'
