import * as THREE from 'three'
import type { Device, DeviceModelKind, LabLayout, LabLayoutItem } from '@/types/domain'

/**
 * 实验室场景几何构建（纯 Three.js，原创几何模型，无外部素材）。
 * 约定：设备组原点位于设备底面中心，正面朝 +z；房间原点位于地面中心。
 */

/* ------------------------------------------------------------------ */
/* 基础工具                                                            */
/* ------------------------------------------------------------------ */

type MatOpts = Partial<THREE.MeshStandardMaterialParameters>

function std(color: THREE.ColorRepresentation, opts: MatOpts = {}): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.75, metalness: 0.05, ...opts })
}

function mesh(
  geometry: THREE.BufferGeometry,
  material: THREE.Material,
  x = 0,
  y = 0,
  z = 0,
  { cast = true, receive = false } = {},
): THREE.Mesh {
  const m = new THREE.Mesh(geometry, material)
  m.position.set(x, y, z)
  m.castShadow = cast
  m.receiveShadow = receive
  return m
}

/** 以底面为基准放置的立方体：y 为底面高度 */
function boxAt(
  parent: THREE.Object3D,
  w: number,
  h: number,
  d: number,
  material: THREE.Material,
  x: number,
  yBottom: number,
  z: number,
  opts?: { cast?: boolean; receive?: boolean },
): THREE.Mesh {
  const m = mesh(new THREE.BoxGeometry(w, h, d), material, x, yBottom + h / 2, z, opts)
  parent.add(m)
  return m
}

function cylAt(
  parent: THREE.Object3D,
  rTop: number,
  rBottom: number,
  h: number,
  material: THREE.Material,
  x: number,
  yBottom: number,
  z: number,
  segments = 24,
): THREE.Mesh {
  const m = mesh(new THREE.CylinderGeometry(rTop, rBottom, h, segments), material, x, yBottom + h / 2, z)
  parent.add(m)
  return m
}

/* ------------------------------------------------------------------ */
/* 共享材质（房间与家具）                                               */
/* ------------------------------------------------------------------ */

function makeFloorTexture(): THREE.CanvasTexture {
  const size = 256
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const ctx = canvas.getContext('2d')!
  ctx.fillStyle = '#d9d7cf'
  ctx.fillRect(0, 0, size, size)
  // 轻微的水磨石颗粒
  for (let i = 0; i < 900; i++) {
    const v = 200 + ((i * 37) % 30)
    ctx.fillStyle = `rgba(${v - 40},${v - 42},${v - 48},0.18)`
    const x = (i * 97) % size
    const y = (i * 61 + (i >> 3) * 13) % size
    ctx.fillRect(x, y, 1.6, 1.6)
  }
  ctx.strokeStyle = 'rgba(120,116,104,0.35)'
  ctx.lineWidth = 2
  ctx.strokeRect(0, 0, size, size)
  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  tex.wrapS = THREE.RepeatWrapping
  tex.wrapT = THREE.RepeatWrapping
  tex.anisotropy = 4
  return tex
}

export function createSharedMaterials() {
  return {
    floor: std('#ffffff', { map: makeFloorTexture(), roughness: 0.9 }),
    slabSide: std('#b9b5aa', { roughness: 1 }),
    wall: std('#ecebe6', { roughness: 0.95 }),
    wallEdge: std('#d6d3ca', { roughness: 0.95 }),
    skirting: std('#9aa09f', { roughness: 0.8 }),
    windowFrame: std('#5c6368', { roughness: 0.5, metalness: 0.3 }),
    glass: new THREE.MeshStandardMaterial({
      color: '#cfe3e6',
      emissive: '#dbecee',
      emissiveIntensity: 0.55,
      roughness: 0.1,
      metalness: 0,
      transparent: true,
      opacity: 0.72,
    }),
    deskTop: std('#cdb995', { roughness: 0.6 }),
    benchTop: std('#f2f1ec', { roughness: 0.55 }),
    benchEdge: std('#3d4348', { roughness: 0.5, metalness: 0.2 }),
    metal: std('#4a5157', { roughness: 0.45, metalness: 0.55 }),
    cabinet: std('#e4e2dc', { roughness: 0.7 }),
    cabinetDark: std('#8e969b', { roughness: 0.6 }),
    chairSeat: std('#3f6f69', { roughness: 0.8 }),
    chairFrame: std('#2f3438', { roughness: 0.5, metalness: 0.4 }),
    whiteboard: std('#fbfbf8', { roughness: 0.3 }),
    pot: std('#d8cbb6', { roughness: 0.9 }),
    leaf: std('#5f8a5a', { roughness: 0.85, flatShading: true }),
    leafLight: std('#7ea56f', { roughness: 0.85, flatShading: true }),
    door: std('#b79f7c', { roughness: 0.7 }),
    sink: std('#cfd4d6', { roughness: 0.3, metalness: 0.6 }),
    book1: std('#3d6a96'),
    book2: std('#c7862a'),
    book3: std('#1f7a70'),
  }
}

export type SharedMaterials = ReturnType<typeof createSharedMaterials>

/* ------------------------------------------------------------------ */
/* 房间                                                                */
/* ------------------------------------------------------------------ */

const WALL_H = 2.9
const WALL_T = 0.14
const SLAB_T = 0.24
const WIN_BOTTOM = 0.95
const WIN_TOP = 2.45
const WIN_W = 2.2

export function buildRoom(layout: LabLayout, m: SharedMaterials): THREE.Group {
  const room = new THREE.Group()
  room.name = 'room'
  const { width: W, depth: D } = layout

  // 地面：带厚度的楼板，呈现“剖切模型”质感
  const floorTex = m.floor.map!
  floorTex.repeat.set(W / 0.6, D / 0.6)
  const floor = mesh(new THREE.BoxGeometry(W, SLAB_T, D), [
    m.slabSide,
    m.slabSide,
    m.floor,
    m.slabSide,
    m.slabSide,
    m.slabSide,
  ] as unknown as THREE.Material, 0, -SLAB_T / 2, 0, { cast: false, receive: true })
  room.add(floor)

  // 后墙（含窗洞）
  const backZ = -D / 2 - WALL_T / 2
  const back = new THREE.Group()
  const wins = [...layout.windows].sort((a, b) => a - b)
  boxAt(back, W + WALL_T, WIN_BOTTOM, WALL_T, m.wall, WALL_T / 2 * -1, 0, backZ, { receive: true })
  boxAt(back, W + WALL_T, WALL_H - WIN_TOP, WALL_T, m.wall, -WALL_T / 2, WIN_TOP, backZ, { receive: true })
  let cursor = -W / 2 - WALL_T
  for (const cx of wins) {
    const left = cx - WIN_W / 2
    if (left > cursor) {
      boxAt(back, left - cursor, WIN_TOP - WIN_BOTTOM, WALL_T, m.wall, (cursor + left) / 2, WIN_BOTTOM, backZ, { receive: true })
    }
    // 窗框与玻璃
    const frameD = WALL_T + 0.02
    boxAt(back, WIN_W, 0.06, frameD, m.windowFrame, cx, WIN_BOTTOM, backZ)
    boxAt(back, WIN_W, 0.06, frameD, m.windowFrame, cx, WIN_TOP - 0.06, backZ)
    boxAt(back, 0.06, WIN_TOP - WIN_BOTTOM, frameD, m.windowFrame, cx - WIN_W / 2 + 0.03, WIN_BOTTOM, backZ)
    boxAt(back, 0.06, WIN_TOP - WIN_BOTTOM, frameD, m.windowFrame, cx + WIN_W / 2 - 0.03, WIN_BOTTOM, backZ)
    boxAt(back, 0.04, WIN_TOP - WIN_BOTTOM, frameD, m.windowFrame, cx, WIN_BOTTOM, backZ)
    const glass = boxAt(back, WIN_W - 0.08, WIN_TOP - WIN_BOTTOM - 0.1, 0.02, m.glass, cx, WIN_BOTTOM + 0.05, backZ, { cast: false })
    glass.castShadow = false
    // 窗台
    boxAt(back, WIN_W + 0.16, 0.04, 0.22, m.wallEdge, cx, WIN_BOTTOM - 0.04, backZ + 0.08)
    cursor = cx + WIN_W / 2
  }
  if (cursor < W / 2) {
    boxAt(back, W / 2 - cursor, WIN_TOP - WIN_BOTTOM, WALL_T, m.wall, (cursor + W / 2) / 2, WIN_BOTTOM, backZ, { receive: true })
  }
  // 墙顶封边，让剖切面更清晰
  boxAt(back, W + WALL_T, 0.02, WALL_T, m.wallEdge, -WALL_T / 2, WALL_H, backZ, { cast: false })
  boxAt(back, W, 0.1, 0.02, m.skirting, 0, 0, -D / 2 + 0.01, { cast: false })
  room.add(back)

  // 左墙（含门洞）
  const leftX = -W / 2 - WALL_T / 2
  const left = new THREE.Group()
  const doorW = 1.1
  const doorH = 2.15
  const z1 = layout.doorZ - doorW / 2
  const z2 = layout.doorZ + doorW / 2
  boxAt(left, WALL_T, WALL_H, z1 + D / 2, m.wall, leftX, 0, (-D / 2 + z1) / 2, { receive: true })
  boxAt(left, WALL_T, WALL_H, D / 2 - z2, m.wall, leftX, 0, (z2 + D / 2) / 2, { receive: true })
  boxAt(left, WALL_T, WALL_H - doorH, doorW, m.wall, leftX, doorH, layout.doorZ, { receive: true })
  // 门（半开）
  const door = new THREE.Group()
  boxAt(door, 0.05, doorH - 0.02, doorW - 0.06, m.door, 0, 0, -(doorW - 0.06) / 2)
  door.position.set(leftX + WALL_T / 2, 0, z2 - 0.03)
  door.rotation.y = -0.9
  left.add(door)
  boxAt(left, WALL_T, 0.02, D, m.wallEdge, leftX, WALL_H, 0, { cast: false })
  boxAt(left, 0.02, 0.1, z1 + D / 2, m.skirting, -W / 2 + 0.01, 0, (-D / 2 + z1) / 2, { cast: false })
  boxAt(left, 0.02, 0.1, D / 2 - z2, m.skirting, -W / 2 + 0.01, 0, (z2 + D / 2) / 2, { cast: false })
  room.add(left)

  for (const item of layout.items) room.add(buildFurniture(item, m))
  return room
}

/* ------------------------------------------------------------------ */
/* 家具                                                                */
/* ------------------------------------------------------------------ */

export function buildFurniture(item: LabLayoutItem, m: SharedMaterials): THREE.Group {
  const g = new THREE.Group()
  g.position.set(item.x, 0, item.z)
  g.rotation.y = item.rotationY ?? 0

  switch (item.kind) {
    case 'BENCH': {
      // 实验台：白色台面 + 深色封边 + 下方柜体
      const w = item.w ?? 2
      const d = item.d ?? 0.8
      boxAt(g, w, 0.04, d, m.benchTop, 0, 0.86, 0, { receive: true })
      boxAt(g, w, 0.03, d + 0.01, m.benchEdge, 0, 0.83, 0)
      boxAt(g, w - 0.06, 0.78, d - 0.12, m.cabinet, 0, 0.05, -0.03, { receive: true })
      boxAt(g, w - 0.06, 0.05, d - 0.16, m.benchEdge, 0, 0, -0.05)
      // 柜门分缝
      const doors = Math.max(2, Math.round(w / 0.6))
      for (let i = 1; i < doors; i++) {
        const x = -w / 2 + 0.03 + ((w - 0.06) / doors) * i
        boxAt(g, 0.01, 0.7, 0.005, m.cabinetDark, x, 0.09, (d - 0.12) / 2 - 0.03 + 0.003, { cast: false })
      }
      break
    }
    case 'DESK': {
      const w = item.w ?? 1.6
      const d = item.d ?? 0.8
      boxAt(g, w, 0.035, d, m.deskTop, 0, 0.715, 0, { receive: true })
      for (const sx of [-1, 1]) {
        boxAt(g, 0.05, 0.7, d - 0.1, m.metal, sx * (w / 2 - 0.06), 0.015, 0)
        boxAt(g, 0.06, 0.015, d - 0.04, m.metal, sx * (w / 2 - 0.06), 0, 0)
      }
      boxAt(g, w - 0.12, 0.2, 0.02, m.metal, 0, 0.48, -d / 2 + 0.05)
      break
    }
    case 'CHAIR': {
      // 实验凳/转椅：五星脚 + 座垫 + 低靠背，朝向 -z（面向桌子）
      cylAt(g, 0.03, 0.03, 0.4, m.chairFrame, 0, 0.06, 0, 12)
      for (let i = 0; i < 5; i++) {
        const a = (i / 5) * Math.PI * 2
        const leg = mesh(new THREE.BoxGeometry(0.28, 0.03, 0.04), m.chairFrame, Math.cos(a) * 0.13, 0.05, Math.sin(a) * 0.13)
        leg.rotation.y = -a
        g.add(leg)
      }
      const seat = mesh(new THREE.CylinderGeometry(0.21, 0.2, 0.07, 28), m.chairSeat, 0, 0.49, 0)
      g.add(seat)
      boxAt(g, 0.03, 0.26, 0.03, m.chairFrame, 0, 0.52, 0.17)
      const back = mesh(new THREE.BoxGeometry(0.36, 0.2, 0.05), m.chairSeat, 0, 0.84, 0.19)
      back.rotation.x = -0.12
      g.add(back)
      break
    }
    case 'CABINET': {
      // 器材柜：上部玻璃门，下部实门
      boxAt(g, 0.9, 1.9, 0.45, m.cabinet, 0, 0, 0, { receive: true })
      boxAt(g, 0.84, 0.95, 0.01, m.glass, 0, 0.88, 0.226, { cast: false })
      boxAt(g, 0.01, 0.75, 0.01, m.cabinetDark, 0, 0.08, 0.228, { cast: false })
      for (const y of [1.15, 1.45]) boxAt(g, 0.82, 0.02, 0.38, m.cabinetDark, 0, y, 0, { cast: false })
      boxAt(g, 0.12, 0.2, 0.25, m.book1, -0.25, 1.17, 0)
      boxAt(g, 0.18, 0.14, 0.2, m.book2, 0.1, 1.47, 0)
      break
    }
    case 'WHITEBOARD': {
      boxAt(g, 2.2, 1.1, 0.03, m.windowFrame, 0, 1.0, 0, { cast: false })
      boxAt(g, 2.12, 1.02, 0.035, m.whiteboard, 0, 1.04, 0, { cast: false })
      boxAt(g, 2.0, 0.03, 0.08, m.windowFrame, 0, 0.98, 0.04, { cast: false })
      // 板书线条（抽象）
      const ink = std('#3d6a96', { roughness: 0.6 })
      boxAt(g, 0.9, 0.02, 0.04, ink, -0.45, 1.75, 0.003, { cast: false })
      boxAt(g, 1.3, 0.015, 0.04, ink, -0.25, 1.6, 0.003, { cast: false })
      boxAt(g, 0.7, 0.015, 0.04, ink, -0.55, 1.45, 0.003, { cast: false })
      break
    }
    case 'SINK': {
      boxAt(g, 1.0, 0.86, 0.6, m.cabinet, 0, 0, 0, { receive: true })
      boxAt(g, 1.0, 0.04, 0.62, m.benchTop, 0, 0.86, 0, { receive: true })
      boxAt(g, 0.5, 0.02, 0.36, m.sink, 0, 0.89, 0.02, { cast: false })
      cylAt(g, 0.015, 0.015, 0.28, m.sink, 0, 0.9, -0.22, 10)
      break
    }
    case 'SHELF': {
      boxAt(g, 1.4, 0.04, 0.4, m.metal, 0, 0.05, 0)
      for (const y of [0.55, 1.05, 1.55]) boxAt(g, 1.4, 0.03, 0.4, m.cabinet, 0, y, 0, { receive: true })
      for (const sx of [-1, 1]) for (const sz of [-1, 1]) boxAt(g, 0.03, 1.6, 0.03, m.metal, sx * 0.68, 0, sz * 0.18)
      boxAt(g, 0.36, 0.26, 0.3, m.cabinetDark, -0.4, 0.58, 0)
      boxAt(g, 0.3, 0.2, 0.3, m.book3, 0.2, 0.58, 0)
      boxAt(g, 0.5, 0.18, 0.3, m.cabinetDark, 0, 1.08, 0)
      boxAt(g, 0.22, 0.3, 0.26, m.book2, 0.35, 1.58, 0)
      break
    }
    case 'PLANT': {
      cylAt(g, 0.2, 0.15, 0.42, m.pot, 0, 0, 0, 20)
      const foliage = [
        [0, 0.78, 0, 0.32, m.leaf],
        [0.15, 0.62, 0.08, 0.22, m.leafLight],
        [-0.13, 0.66, -0.06, 0.24, m.leaf],
        [0.02, 1.02, 0.03, 0.2, m.leafLight],
      ] as const
      for (const [x, y, z, r, mat] of foliage) {
        g.add(mesh(new THREE.IcosahedronGeometry(r, 0), mat, x, y, z))
      }
      break
    }
  }
  return g
}

/* ------------------------------------------------------------------ */
/* 设备                                                                */
/* ------------------------------------------------------------------ */

export interface DeviceVisual {
  deviceId: string
  group: THREE.Group
  /** 不可见的拾取体，扩大点击范围 */
  hit: THREE.Mesh
  ring: THREE.Mesh
  fill: THREE.Mesh
  halo: THREE.Mesh
  /** 该设备独占材质，用于悬停提亮与筛选淡化 */
  materials: THREE.MeshStandardMaterial[]
  /** 浮标锚点（局部坐标转世界坐标后使用） */
  anchorY: number
  footprint: number
}

interface KindSpec {
  footprint: number
  height: number
}

const KIND_SPEC: Record<DeviceModelKind, KindSpec> = {
  PRINTER: { footprint: 0.4, height: 0.62 },
  RESIN_PRINTER: { footprint: 0.27, height: 0.54 },
  WORKSTATION: { footprint: 0.55, height: 0.5 },
  LASER_CUTTER: { footprint: 0.9, height: 1.1 },
  CNC: { footprint: 0.45, height: 0.6 },
  SCANNER: { footprint: 0.42, height: 0.62 },
  OSCILLOSCOPE: { footprint: 0.3, height: 0.24 },
  SIGNAL_GENERATOR: { footprint: 0.24, height: 0.16 },
  POWER_SUPPLY: { footprint: 0.24, height: 0.18 },
  LOGIC_ANALYZER: { footprint: 0.32, height: 0.24 },
  SOLDERING: { footprint: 0.46, height: 0.5 },
  MICROSCOPE: { footprint: 0.38, height: 0.66 },
  STEREOSCOPE: { footprint: 0.38, height: 0.57 },
  BALANCE: { footprint: 0.37, height: 0.45 },
  PH_METER: { footprint: 0.36, height: 0.55 },
  STIRRER: { footprint: 0.32, height: 0.35 },
  REFRACTOMETER: { footprint: 0.28, height: 0.19 },
  COLORIMETER: { footprint: 0.3, height: 0.32 },
  OPTICAL_BENCH: { footprint: 0.82, height: 0.53 },
  LUX_METER: { footprint: 0.28, height: 0.14 },
}

/** 设备材质工厂：每台设备独立材质，便于单独调整 */
function deviceMats(list: THREE.MeshStandardMaterial[]) {
  const make = (color: THREE.ColorRepresentation, opts: MatOpts = {}) => {
    const mat = std(color, opts)
    list.push(mat)
    return mat
  }
  return {
    body: make('#e8e7e2', { roughness: 0.55 }),
    bodyDark: make('#353a3f', { roughness: 0.5, metalness: 0.2 }),
    metal: make('#8d959a', { roughness: 0.35, metalness: 0.7 }),
    screen: make('#14202a', { emissive: '#2a6f7a', emissiveIntensity: 0.55, roughness: 0.25 }),
    accent: make('#1f7a70', { roughness: 0.5 }),
    glass: make('#bcd2d6', { transparent: true, opacity: 0.32, roughness: 0.1, depthWrite: false }),
    amberGlass: make('#e38a2a', { transparent: true, opacity: 0.5, roughness: 0.15, depthWrite: false }),
    filament: make('#d9822b', { roughness: 0.6 }),
    rubber: make('#22262a', { roughness: 0.9 }),
    led: make('#ffffff', { emissive: '#8fe0c8', emissiveIntensity: 1.1 }),
    ledRed: make('#ffffff', { emissive: '#ff8a5b', emissiveIntensity: 1.1 }),
    mat: make('#4c6b80', { roughness: 0.9 }),
    make,
  }
}

type DM = ReturnType<typeof deviceMats>

function buildPrinter(g: THREE.Group, d: DM) {
  const W = 0.5
  const D = 0.5
  boxAt(g, W, 0.1, D, d.bodyDark, 0, 0, 0)
  boxAt(g, W, 0.06, D, d.bodyDark, 0, 0.56, 0)
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) boxAt(g, 0.04, 0.46, 0.04, d.bodyDark, sx * (W / 2 - 0.02), 0.1, sz * (D / 2 - 0.02))
  boxAt(g, W - 0.04, 0.46, 0.01, d.bodyDark, 0, 0.1, -D / 2 + 0.01)
  boxAt(g, 0.01, 0.46, D - 0.04, d.glass, -W / 2 + 0.01, 0.1, 0, { cast: false })
  boxAt(g, W - 0.08, 0.44, 0.01, d.glass, 0, 0.11, D / 2 - 0.005, { cast: false })
  boxAt(g, 0.38, 0.015, 0.38, d.metal, 0, 0.17, 0)
  // 打印中的模型（抽象齿轮块）
  cylAt(g, 0.07, 0.07, 0.06, d.filament, 0.02, 0.185, 0.02, 8)
  boxAt(g, W - 0.08, 0.03, 0.04, d.metal, 0, 0.42, 0)
  boxAt(g, 0.07, 0.07, 0.07, d.accent, 0.05, 0.38, 0)
  // 线材盘
  const spool = mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.06, 28), d.filament, W / 2 + 0.05, 0.36, -0.05)
  spool.rotation.z = Math.PI / 2
  g.add(spool)
  boxAt(g, 0.02, 0.18, 0.04, d.bodyDark, W / 2 + 0.02, 0.24, -0.05)
  // 触摸屏
  boxAt(g, 0.14, 0.06, 0.01, d.screen, -0.12, 0.02, D / 2 + 0.002, { cast: false })
}

function buildResinPrinter(g: THREE.Group, d: DM) {
  boxAt(g, 0.3, 0.17, 0.3, d.body, 0, 0, 0)
  boxAt(g, 0.1, 0.05, 0.01, d.screen, 0, 0.06, 0.152, { cast: false })
  boxAt(g, 0.28, 0.34, 0.28, d.amberGlass, 0, 0.17, 0, { cast: false })
  boxAt(g, 0.03, 0.3, 0.03, d.metal, 0, 0.18, -0.11)
  boxAt(g, 0.16, 0.015, 0.14, d.metal, 0, 0.36, -0.02)
}

function buildWorkstation(g: THREE.Group, d: DM) {
  // 显示器
  boxAt(g, 0.22, 0.012, 0.16, d.bodyDark, 0, 0, -0.12)
  boxAt(g, 0.04, 0.2, 0.03, d.bodyDark, 0, 0.012, -0.15)
  const monitor = new THREE.Group()
  boxAt(monitor, 0.66, 0.4, 0.035, d.bodyDark, 0, 0, 0)
  boxAt(monitor, 0.62, 0.36, 0.005, d.screen, 0, 0.02, 0.019, { cast: false })
  monitor.position.set(0, 0.17, -0.12)
  monitor.rotation.x = -0.06
  g.add(monitor)
  // 键盘、鼠标
  boxAt(g, 0.44, 0.02, 0.14, d.body, -0.04, 0, 0.14)
  boxAt(g, 0.06, 0.02, 0.1, d.body, 0.28, 0, 0.15)
  // 主机（放在桌下）
  boxAt(g, 0.21, 0.44, 0.46, d.bodyDark, 0.55, -0.75, -0.05)
  boxAt(g, 0.012, 0.012, 0.012, d.led, 0.55, -0.4, 0.185, { cast: false })
  boxAt(g, 0.15, 0.3, 0.005, d.metal, 0.55, -0.68, 0.181, { cast: false })
}

function buildLaser(g: THREE.Group, d: DM) {
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) boxAt(g, 0.06, 0.12, 0.06, d.rubber, sx * 0.6, 0, sz * 0.36)
  boxAt(g, 1.36, 0.7, 0.86, d.body, 0, 0.12, 0, { receive: true })
  boxAt(g, 1.36, 0.04, 0.86, d.bodyDark, 0, 0.82, 0)
  // 斜面上盖 + 观察窗
  const lid = new THREE.Group()
  boxAt(lid, 1.1, 0.05, 0.7, d.bodyDark, 0, 0, 0)
  boxAt(lid, 0.82, 0.01, 0.46, d.amberGlass, -0.04, 0.05, 0.02, { cast: false })
  lid.position.set(-0.1, 0.9, 0.04)
  lid.rotation.x = -0.08
  g.add(lid)
  boxAt(g, 1.36, 0.14, 0.12, d.bodyDark, 0, 0.86, -0.37)
  // 控制面板
  boxAt(g, 0.18, 0.22, 0.02, d.bodyDark, 0.55, 0.52, 0.435)
  boxAt(g, 0.12, 0.07, 0.005, d.screen, 0.55, 0.63, 0.447, { cast: false })
  cylAt(g, 0.025, 0.025, 0.02, d.ledRed, 0.55, 0.55, 0.447, 16).rotation.x = Math.PI / 2
  // 排风管
  cylAt(g, 0.07, 0.07, 0.9, d.metal, -0.5, 0.86, -0.38, 16)
}

function buildCnc(g: THREE.Group, d: DM) {
  boxAt(g, 0.62, 0.1, 0.52, d.bodyDark, 0, 0, 0)
  for (const sx of [-1, 1]) boxAt(g, 0.04, 0.46, 0.52, d.body, sx * 0.29, 0.1, 0)
  boxAt(g, 0.62, 0.05, 0.52, d.body, 0, 0.56, 0)
  boxAt(g, 0.54, 0.46, 0.01, d.body, 0, 0.1, -0.25)
  boxAt(g, 0.54, 0.44, 0.01, d.glass, 0, 0.11, 0.255, { cast: false })
  boxAt(g, 0.4, 0.04, 0.3, d.metal, 0, 0.1, 0.02)
  boxAt(g, 0.12, 0.06, 0.08, d.filament, 0, 0.14, 0.04)
  boxAt(g, 0.54, 0.05, 0.06, d.metal, 0, 0.46, -0.04)
  cylAt(g, 0.035, 0.035, 0.18, d.accent, 0, 0.3, -0.01, 16)
  cylAt(g, 0.008, 0.003, 0.05, d.metal, 0, 0.25, -0.01, 8)
}

function buildScanner(g: THREE.Group, d: DM) {
  cylAt(g, 0.15, 0.16, 0.04, d.bodyDark, 0.05, 0, 0.08, 32)
  cylAt(g, 0.13, 0.13, 0.01, d.body, 0.05, 0.04, 0.08, 32)
  cylAt(g, 0.04, 0.05, 0.1, d.filament, 0.05, 0.05, 0.08, 6)
  // 支架
  boxAt(g, 0.16, 0.012, 0.12, d.bodyDark, -0.18, 0, -0.18)
  cylAt(g, 0.012, 0.012, 0.46, d.metal, -0.18, 0.012, -0.18, 10)
  const head = new THREE.Group()
  boxAt(head, 0.34, 0.07, 0.08, d.body, 0, -0.035, 0)
  for (const x of [-0.12, 0, 0.12]) {
    const lens = mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.02, 16), x === 0 ? d.led : d.bodyDark, x, 0, 0.045)
    lens.rotation.x = Math.PI / 2
    head.add(lens)
  }
  head.position.set(-0.13, 0.5, -0.14)
  head.rotation.set(-0.55, 0.35, 0)
  g.add(head)
  // 标定板
  boxAt(g, 0.12, 0.004, 0.09, d.make('#f6f6f2'), 0.25, 0, -0.12, { cast: false })
}

function buildOscilloscope(g: THREE.Group, d: DM) {
  const body = new THREE.Group()
  boxAt(body, 0.38, 0.2, 0.15, d.body, 0, 0, 0)
  boxAt(body, 0.38, 0.2, 0.01, d.bodyDark, 0, 0, 0.078)
  boxAt(body, 0.22, 0.14, 0.004, d.screen, -0.06, 0.035, 0.084, { cast: false })
  for (let r = 0; r < 3; r++) {
    for (let c = 0; c < 3; c++) {
      const k = mesh(new THREE.CylinderGeometry(0.011, 0.011, 0.012, 12), d.metal, 0.08 + c * 0.035, 0.05 + r * 0.045, 0.088)
      k.rotation.x = Math.PI / 2
      body.add(k)
    }
  }
  for (let i = 0; i < 4; i++) {
    boxAt(body, 0.018, 0.012, 0.006, i === 1 ? d.make('#d9b43a') : d.make(['#d9b43a', '#4fa3c9', '#c7578d', '#4f9d6b'][i]), -0.15 + i * 0.05, 0.012, 0.085, { cast: false })
  }
  body.rotation.x = -0.12
  body.position.set(0, 0.02, 0)
  g.add(body)
  boxAt(g, 0.36, 0.02, 0.12, d.rubber, 0, 0, -0.01)
  // 探头线
  const curve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-0.15, 0.04, 0.09),
    new THREE.Vector3(-0.17, 0.0, 0.2),
    new THREE.Vector3(-0.05, 0.0, 0.26),
  ])
  g.add(mesh(new THREE.TubeGeometry(curve, 16, 0.004, 6), d.rubber, 0, 0.006, 0, { cast: false }))
}

function buildSignalGenerator(g: THREE.Group, d: DM) {
  boxAt(g, 0.3, 0.13, 0.25, d.body, 0, 0, 0)
  boxAt(g, 0.3, 0.13, 0.01, d.bodyDark, 0, 0, 0.13)
  boxAt(g, 0.12, 0.06, 0.004, d.screen, -0.06, 0.05, 0.137, { cast: false })
  for (let i = 0; i < 4; i++) boxAt(g, 0.02, 0.015, 0.006, d.metal, 0.04 + (i % 2) * 0.03, 0.03 + Math.floor(i / 2) * 0.035, 0.137, { cast: false })
  const k = mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.015, 16), d.metal, 0.11, 0.065, 0.14)
  k.rotation.x = Math.PI / 2
  g.add(k)
}

function buildPowerSupply(g: THREE.Group, d: DM) {
  boxAt(g, 0.26, 0.16, 0.28, d.body, 0, 0, 0)
  boxAt(g, 0.26, 0.16, 0.01, d.bodyDark, 0, 0, 0.145)
  boxAt(g, 0.08, 0.035, 0.004, d.ledRed, -0.06, 0.1, 0.152, { cast: false })
  boxAt(g, 0.08, 0.035, 0.004, d.led, 0.06, 0.1, 0.152, { cast: false })
  const colors = ['#c23a2f', '#22262a', '#c23a2f', '#22262a']
  colors.forEach((c, i) => {
    const t = mesh(new THREE.CylinderGeometry(0.01, 0.01, 0.02, 10), d.make(c), -0.09 + i * 0.06, 0.035, 0.155)
    t.rotation.x = Math.PI / 2
    g.add(t)
  })
}

function buildLogicAnalyzer(g: THREE.Group, d: DM) {
  // 笔记本电脑 + 分析仪本体
  boxAt(g, 0.34, 0.018, 0.24, d.bodyDark, 0.02, 0, 0.02)
  const lid = new THREE.Group()
  boxAt(lid, 0.34, 0.24, 0.012, d.bodyDark, 0, 0, 0)
  boxAt(lid, 0.31, 0.2, 0.004, d.screen, 0, 0.02, 0.008, { cast: false })
  lid.position.set(0.02, 0.018, -0.1)
  lid.rotation.x = -0.25
  g.add(lid)
  boxAt(g, 0.14, 0.035, 0.1, d.accent, -0.28, 0, 0.06)
  for (let i = 0; i < 6; i++) {
    boxAt(g, 0.006, 0.004, 0.16, d.make(['#c23a2f', '#d9822b', '#d9b43a', '#4f9d6b', '#3d6a96', '#22262a'][i]), -0.31 + i * 0.012, 0, 0.18, { cast: false })
  }
}

function buildSoldering(g: THREE.Group, d: DM) {
  boxAt(g, 0.62, 0.004, 0.42, d.mat, 0, 0, 0.02, { cast: false })
  // 焊台
  boxAt(g, 0.16, 0.1, 0.14, d.bodyDark, -0.18, 0.004, -0.08)
  boxAt(g, 0.08, 0.035, 0.004, d.ledRed, -0.18, 0.05, -0.008, { cast: false })
  // 烙铁架
  const holder = mesh(new THREE.CylinderGeometry(0.025, 0.02, 0.12, 12), d.metal, -0.02, 0.07, -0.08)
  holder.rotation.z = 0.7
  g.add(holder)
  // 烟雾净化器
  boxAt(g, 0.16, 0.18, 0.06, d.body, 0.2, 0.004, -0.14)
  const fan = mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.005, 20), d.bodyDark, 0.2, 0.1, -0.108)
  fan.rotation.x = Math.PI / 2
  g.add(fan)
  // 放大镜灯
  boxAt(g, 0.08, 0.02, 0.08, d.bodyDark, 0.05, 0.004, -0.17)
  const arm1 = mesh(new THREE.BoxGeometry(0.018, 0.34, 0.018), d.metal, 0.05, 0.19, -0.13)
  arm1.rotation.x = 0.3
  g.add(arm1)
  const arm2 = mesh(new THREE.BoxGeometry(0.016, 0.016, 0.24), d.metal, 0.05, 0.35, -0.0)
  g.add(arm2)
  const ring = mesh(new THREE.TorusGeometry(0.07, 0.014, 10, 28), d.body, 0.05, 0.33, 0.13)
  ring.rotation.x = Math.PI / 2 - 0.5
  g.add(ring)
  const lens = mesh(new THREE.CircleGeometry(0.065, 24), d.glass, 0.05, 0.33, 0.13, { cast: false })
  lens.rotation.x = -Math.PI / 2 + 0.5
  g.add(lens)
  // 电路板
  boxAt(g, 0.12, 0.006, 0.09, d.make('#2f6b4a'), 0.0, 0.004, 0.1)
}

function microscopeStand(g: THREE.Group, d: DM) {
  boxAt(g, 0.42, 0.06, 0.38, d.body, 0, 0, 0)
  cylAt(g, 0.032, 0.042, 0.44, d.metal, 0, 0.06, -0.12)
  boxAt(g, 0.28, 0.025, 0.22, d.bodyDark, 0, 0.17, 0.03)
}

function buildMicroscope(g: THREE.Group, d: DM) {
  microscopeStand(g, d)
  boxAt(g, 0.14, 0.12, 0.28, d.body, 0, 0.41, -0.02)
  for (const x of [-0.05, 0.05]) {
    cylAt(g, 0.032, 0.035, 0.12, d.bodyDark, x, 0.5, 0.02).rotation.x = 0.35
    cylAt(g, 0.023, 0.021, 0.1, d.metal, x, 0.32, 0.06)
  }
}

function buildStereoscope(g: THREE.Group, d: DM) {
  microscopeStand(g, d)
  boxAt(g, 0.24, 0.09, 0.28, d.accent, 0, 0.35, -0.02)
  for (const x of [-0.075, 0.075]) {
    cylAt(g, 0.045, 0.036, 0.14, d.bodyDark, x, 0.42, 0.06).rotation.x = 0.45
  }
  cylAt(g, 0.055, 0.05, 0.075, d.metal, 0, 0.28, 0.06)
}

function buildBalance(g: THREE.Group, d: DM) {
  boxAt(g, 0.46, 0.09, 0.42, d.body, 0, 0, 0)
  boxAt(g, 0.18, 0.01, 0.06, d.screen, 0, 0.09, 0.16)
  cylAt(g, 0.11, 0.11, 0.025, d.metal, 0, 0.09, -0.035)
  boxAt(g, 0.34, 0.31, 0.29, d.glass, 0, 0.09, -0.035)
  boxAt(g, 0.35, 0.022, 0.3, d.bodyDark, 0, 0.4, -0.035)
}

function buildPhMeter(g: THREE.Group, d: DM) {
  boxAt(g, 0.27, 0.12, 0.29, d.body, -0.105, 0, 0)
  boxAt(g, 0.19, 0.015, 0.1, d.screen, -0.105, 0.12, 0)
  cylAt(g, 0.105, 0.11, 0.025, d.bodyDark, 0.15, 0, -0.06)
  cylAt(g, 0.014, 0.014, 0.46, d.metal, 0.17, 0.025, -0.12)
  boxAt(g, 0.055, 0.036, 0.2, d.accent, 0.17, 0.44, -0.035)
  cylAt(g, 0.018, 0.014, 0.28, d.bodyDark, 0.17, 0.19, 0.055)
}

function buildStirrer(g: THREE.Group, d: DM) {
  boxAt(g, 0.38, 0.1, 0.34, d.accent, 0, 0, 0)
  cylAt(g, 0.145, 0.145, 0.02, d.body, 0, 0.1, -0.015)
  cylAt(g, 0.09, 0.08, 0.18, d.glass, 0, 0.12, -0.015)
  cylAt(g, 0.029, 0.029, 0.018, d.bodyDark, 0.11, 0.038, 0.17).rotation.x = Math.PI / 2
}

function buildRefractometer(g: THREE.Group, d: DM) {
  boxAt(g, 0.32, 0.125, 0.29, d.accent, 0, 0, 0)
  cylAt(g, 0.071, 0.075, 0.023, d.metal, 0, 0.125, -0.056)
  cylAt(g, 0.043, 0.043, 0.005, d.glass, 0, 0.148, -0.056)
  boxAt(g, 0.17, 0.008, 0.063, d.screen, 0, 0.125, 0.075)
}

function buildColorimeter(g: THREE.Group, d: DM) {
  cylAt(g, 0.12, 0.15, 0.085, d.bodyDark, 0, 0, 0)
  boxAt(g, 0.235, 0.22, 0.27, d.body, 0, 0.085, 0)
  boxAt(g, 0.145, 0.008, 0.09, d.screen, 0, 0.305, 0)
}

function buildOpticalBench(g: THREE.Group, d: DM) {
  boxAt(g, 1.45, 0.08, 0.24, d.bodyDark, 0, 0, 0)
  for (const x of [-0.5, 0, 0.5]) {
    boxAt(g, 0.17, 0.04, 0.28, d.accent, x, 0.08, 0)
    cylAt(g, 0.023, 0.023, 0.23, d.metal, x, 0.12, 0)
  }
  boxAt(g, 0.11, 0.15, 0.17, d.bodyDark, -0.5, 0.29, 0)
  const lens = cylAt(g, 0.13, 0.13, 0.025, d.glass, 0, 0.36, 0)
  lens.rotation.z = Math.PI / 2
  const rim = mesh(new THREE.TorusGeometry(0.13, 0.013, 8, 24), d.metal, 0, lens.position.y, 0)
  rim.rotation.y = Math.PI / 2
  g.add(rim)
  boxAt(g, 0.024, 0.25, 0.24, d.body, 0.5, 0.24, 0)
}

function buildLuxMeter(g: THREE.Group, d: DM) {
  boxAt(g, 0.17, 0.075, 0.28, d.accent, -0.09, 0, 0)
  boxAt(g, 0.12, 0.008, 0.09, d.screen, -0.09, 0.075, -0.04)
  cylAt(g, 0.065, 0.075, 0.05, d.bodyDark, 0.105, 0, -0.015)
  g.add(mesh(new THREE.SphereGeometry(0.048, 16, 12), d.body, 0.105, 0.052, -0.015))
}

const BUILDERS: Record<DeviceModelKind, (g: THREE.Group, d: DM) => void> = {
  PRINTER: buildPrinter,
  RESIN_PRINTER: buildResinPrinter,
  WORKSTATION: buildWorkstation,
  LASER_CUTTER: buildLaser,
  CNC: buildCnc,
  SCANNER: buildScanner,
  OSCILLOSCOPE: buildOscilloscope,
  SIGNAL_GENERATOR: buildSignalGenerator,
  POWER_SUPPLY: buildPowerSupply,
  LOGIC_ANALYZER: buildLogicAnalyzer,
  SOLDERING: buildSoldering,
  MICROSCOPE: buildMicroscope,
  STEREOSCOPE: buildStereoscope,
  BALANCE: buildBalance,
  PH_METER: buildPhMeter,
  STIRRER: buildStirrer,
  REFRACTOMETER: buildRefractometer,
  COLORIMETER: buildColorimeter,
  OPTICAL_BENCH: buildOpticalBench,
  LUX_METER: buildLuxMeter,
}

export function buildDevice(device: Device): DeviceVisual {
  const kind = device.modelKind ?? 'WORKSTATION'
  const spec = KIND_SPEC[kind]
  const group = new THREE.Group()
  group.name = `device:${device.id}`
  group.position.set(device.position.x, device.position.y, device.position.z)
  group.rotation.y = device.position.rotationY

  const materials: THREE.MeshStandardMaterial[] = []
  const model = new THREE.Group()
  BUILDERS[kind](model, deviceMats(materials))
  group.add(model)

  // 状态圆环（贴合台面/地面）
  const r = spec.footprint
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(r * 0.9, r, 56),
    new THREE.MeshBasicMaterial({ color: '#1f8a7d', transparent: true, opacity: 0.95, depthWrite: false }),
  )
  ring.rotation.x = -Math.PI / 2
  ring.position.y = 0.006
  ring.renderOrder = 2
  const fill = new THREE.Mesh(
    new THREE.CircleGeometry(r * 0.9, 56),
    new THREE.MeshBasicMaterial({ color: '#1f8a7d', transparent: true, opacity: 0.1, depthWrite: false }),
  )
  fill.rotation.x = -Math.PI / 2
  fill.position.y = 0.005
  fill.renderOrder = 1
  const halo = new THREE.Mesh(
    new THREE.RingGeometry(r * 1.1, r * 1.2, 56),
    new THREE.MeshBasicMaterial({ color: '#22272b', transparent: true, opacity: 0.85, depthWrite: false }),
  )
  halo.rotation.x = -Math.PI / 2
  halo.position.y = 0.007
  halo.visible = false
  halo.renderOrder = 3
  group.add(ring, fill, halo)

  // 拾取体：不渲染颜色，只参与射线检测
  const hit = new THREE.Mesh(
    new THREE.BoxGeometry(r * 2, spec.height + 0.1, r * 2),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, colorWrite: false }),
  )
  hit.position.y = (spec.height + 0.1) / 2
  hit.userData.deviceId = device.id
  group.add(hit)

  return {
    deviceId: device.id,
    group,
    hit,
    ring,
    fill,
    halo,
    materials,
    anchorY: spec.height + 0.12,
    footprint: r,
  }
}

/** 释放对象树中的几何体、材质与纹理 */
export function disposeObject(root: THREE.Object3D) {
  root.traverse((obj) => {
    const m = obj as THREE.Mesh
    if (m.geometry) m.geometry.dispose()
    const mats = Array.isArray(m.material) ? m.material : m.material ? [m.material] : []
    for (const mat of mats) {
      const withMap = mat as THREE.MeshStandardMaterial
      withMap.map?.dispose()
      mat.dispose()
    }
  })
}
