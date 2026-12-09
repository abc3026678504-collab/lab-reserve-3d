import type { Laboratory } from '@/types/domain'

export const LABORATORIES: Laboratory[] = [
  {
    id: 'lab-a201',
    name: '智能制造实验室',
    building: '工程训练中心',
    room: 'A201',
    description: '面向课程设计与创新项目的快速成型空间，配备增材制造、激光加工、三维扫描与仿真工作站。',
    openHours: '周一至周日 08:00–21:00（12:00–14:00 午间关闭）',
    managerName: '周老师',
  },
  {
    id: 'lab-b302',
    name: '电子创新实验室',
    building: '信息楼',
    room: 'B302',
    description: '电路调试与嵌入式开发实验室，提供示波器、信号源、电源、焊接工位与 EDA 工作站。',
    openHours: '周一至周日 08:00–21:00（12:00–14:00 午间关闭）',
    managerName: '周老师',
  },
]
