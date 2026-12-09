import type { LabLayout } from '@/types/domain'

/**
 * 实验室家具布局（固定场景配置）。两间实验室共用同一配置格式与场景生成器。
 * 坐标单位为米，原点为房间中心；z 负方向为后墙（窗户一侧），x 负方向为左墙（门一侧）。
 */
export const LAB_LAYOUTS: LabLayout[] = [
  {
    laboratoryId: 'lab-a201',
    width: 14,
    depth: 9,
    windows: [-4, 0, 4],
    doorZ: 3,
    items: [
      { kind: 'BENCH', x: -2.9, z: -3.55, w: 4.6, d: 0.8 },
      { kind: 'BENCH', x: 4.6, z: -3.55, w: 1.6, d: 0.8 },
      { kind: 'DESK', x: -2.5, z: 0.2, w: 5.2, d: 0.8 },
      { kind: 'CHAIR', x: -4.1, z: 0.95 },
      { kind: 'CHAIR', x: -2.5, z: 0.95 },
      { kind: 'CHAIR', x: -0.9, z: 0.95, rotationY: 0.35 },
      { kind: 'DESK', x: -2.5, z: 2.5, w: 5.2, d: 0.8 },
      { kind: 'CHAIR', x: -4.1, z: 3.2 },
      { kind: 'CHAIR', x: -2.5, z: 3.25, rotationY: -0.2 },
      { kind: 'CHAIR', x: -0.9, z: 3.2 },
      { kind: 'DESK', x: 3.4, z: 0.5, w: 1.4, d: 0.9, rotationY: -0.3 },
      { kind: 'CHAIR', x: 3.65, z: 1.35, rotationY: -0.3 },
      { kind: 'CABINET', x: -6.65, z: -2.2, rotationY: Math.PI / 2 },
      { kind: 'CABINET', x: -6.65, z: -1.2, rotationY: Math.PI / 2 },
      { kind: 'WHITEBOARD', x: -6.94, z: 0.9, rotationY: Math.PI / 2 },
      { kind: 'SINK', x: -6.6, z: -3.7, rotationY: Math.PI / 2 },
      { kind: 'SHELF', x: 6.5, z: -1.0, rotationY: -Math.PI / 2 },
      { kind: 'PLANT', x: 6.2, z: -4.0 },
      { kind: 'PLANT', x: 6.2, z: 3.9 },
      { kind: 'PLANT', x: -6.4, z: 2.0 },
    ],
  },
  {
    laboratoryId: 'lab-b302',
    width: 12,
    depth: 8,
    windows: [-3, 1, 4.4],
    doorZ: 2.6,
    items: [
      { kind: 'BENCH', x: -1.6, z: -3.05, w: 6.6, d: 0.8 },
      { kind: 'CHAIR', x: -4.1, z: -2.3 },
      { kind: 'CHAIR', x: -2.4, z: -2.3, rotationY: 0.2 },
      { kind: 'CHAIR', x: -0.2, z: -2.3 },
      { kind: 'CHAIR', x: 1.1, z: -2.25, rotationY: -0.25 },
      { kind: 'BENCH', x: -2.3, z: 0.65, w: 4.4, d: 0.9 },
      { kind: 'CHAIR', x: -3.4, z: 1.5 },
      { kind: 'CHAIR', x: -1.2, z: 1.5 },
      { kind: 'DESK', x: 3.2, z: 0.6, w: 1.6, d: 0.8 },
      { kind: 'CHAIR', x: 3.2, z: 1.35 },
      { kind: 'CABINET', x: -5.65, z: -1.6, rotationY: Math.PI / 2 },
      { kind: 'CABINET', x: -5.65, z: -0.6, rotationY: Math.PI / 2 },
      { kind: 'WHITEBOARD', x: -5.94, z: 1.2, rotationY: Math.PI / 2 },
      { kind: 'SHELF', x: 5.5, z: -1.6, rotationY: -Math.PI / 2 },
      { kind: 'PLANT', x: 5.3, z: -3.5 },
      { kind: 'PLANT', x: 5.2, z: 3.4 },
      { kind: 'PLANT', x: -5.4, z: -3.5 },
    ],
  },
]
