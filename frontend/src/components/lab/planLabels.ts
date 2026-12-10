import {
  Activity,
  Aperture,
  Box,
  Cpu,
  Droplet,
  FlaskConical,
  Gauge,
  LampDesk,
  Lightbulb,
  Microscope,
  Monitor,
  Pipette,
  Printer,
  Ruler,
  Scale,
  ScanLine,
  Waves,
  Zap,
} from '@lucide/vue'
import type { Component } from 'vue'
import type { Device, DeviceModelKind, LabLayout } from '@/types/domain'

const icons: Record<DeviceModelKind, Component> = {
  PRINTER: Printer,
  RESIN_PRINTER: Printer,
  WORKSTATION: Monitor,
  LASER_CUTTER: Box,
  SCANNER: ScanLine,
  CNC: Box,
  OSCILLOSCOPE: Activity,
  SOLDERING: LampDesk,
  SIGNAL_GENERATOR: Waves,
  POWER_SUPPLY: Zap,
  LOGIC_ANALYZER: Cpu,
  MICROSCOPE: Microscope,
  STEREOSCOPE: Microscope,
  BALANCE: Scale,
  PH_METER: Pipette,
  STIRRER: FlaskConical,
  REFRACTOMETER: Droplet,
  COLORIMETER: Aperture,
  OPTICAL_BENCH: Ruler,
  LUX_METER: Lightbulb,
}
export const planIcon = (kind?: DeviceModelKind) => (kind ? icons[kind] : Gauge)

export interface Point {
  x: number
  y: number
}
interface Line {
  start: Point
  end: Point
}
export interface PlanLabel extends Line {
  device: Device
  center: Point
}

function turn(a: Point, b: Point, c: Point) {
  return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
}

// Include collinear overlaps and touching endpoints, so even coincident devices get separate label groups.
export function linesIntersect(a: Line, b: Line) {
  const epsilon = 0.000001
  const boundsOverlap = (a1: number, a2: number, b1: number, b2: number) =>
    Math.max(Math.min(a1, a2), Math.min(b1, b2)) <=
    Math.min(Math.max(a1, a2), Math.max(b1, b2)) + epsilon
  if (
    !boundsOverlap(a.start.x, a.end.x, b.start.x, b.end.x) ||
    !boundsOverlap(a.start.y, a.end.y, b.start.y, b.end.y)
  )
    return false
  const sign = (n: number) => (Math.abs(n) <= epsilon ? 0 : Math.sign(n))
  return (
    sign(turn(a.start, a.end, b.start)) * sign(turn(a.start, a.end, b.end)) <= 0 &&
    sign(turn(b.start, b.end, a.start)) * sign(turn(b.start, b.end, a.end)) <= 0
  )
}

export const cardWidth = 138
export const cardHeight = 42
export function arrangePlan(room: LabLayout, devices: Device[], width: number, height: number) {
  const margin = 6
  const left = cardWidth + margin,
    right = width - left
  const top = cardHeight + margin,
    bottom = height - top
  const scale = Math.min((right - left - 72) / room.width, (bottom - top - 48) / room.depth)
  const slots: { center: Point; end: Point }[] = []
  const columns = Math.max(1, Math.floor((right - left) / (cardWidth + 8)) + 1)
  const rows = Math.max(1, Math.floor((bottom - top) / (cardHeight + 10)))
  for (let i = 0; i < columns; i++) {
    const x = columns === 1 ? width / 2 : left + ((right - left) * i) / (columns - 1)
    slots.push(
      { center: { x, y: top - cardHeight / 2 }, end: { x, y: top } },
      { center: { x, y: bottom + cardHeight / 2 }, end: { x, y: bottom } },
    )
  }
  for (let i = 0; i < rows; i++) {
    const y = top + ((bottom - top) * (i + 0.5)) / rows
    slots.push(
      { center: { x: left - cardWidth / 2, y }, end: { x: left, y } },
      { center: { x: right + cardWidth / 2, y }, end: { x: right, y } },
    )
  }
  const pins = devices
    .map((device) => ({
      device,
      start: {
        x: width / 2 + device.position.x * scale,
        y: height / 2 + device.position.z * scale,
      },
    }))
    .sort(
      (a, b) =>
        Math.hypot(b.start.x - width / 2, b.start.y - height / 2) -
        Math.hypot(a.start.x - width / 2, a.start.y - height / 2),
    )
  function place(order: typeof pins) {
    const group: PlanLabel[] = []
    const available = new Set(slots)
    for (const pin of order) {
      const distance = (point: Point) => Math.hypot(point.x - pin.start.x, point.y - pin.start.y)
      const candidates = [...available].sort((a, b) => distance(a.end) - distance(b.end))
      const slot = candidates.find((candidate) =>
        group.every((line) => !linesIntersect(line, { start: pin.start, end: candidate.end })),
      )
      if (slot) {
        available.delete(slot)
        group.push({ ...pin, ...slot })
      }
    }
    return group
  }
  const groups: PlanLabel[][] = []
  let remaining = pins
  while (remaining.length) {
    let best = place(remaining)
    if (best.length < Math.min(remaining.length, slots.length)) {
      const byX = [...remaining].sort((a, b) => a.start.x - b.start.x)
      const byY = [...remaining].sort((a, b) => a.start.y - b.start.y)
      for (const order of [[...remaining].reverse(), byX, [...byX].reverse(), byY, [...byY].reverse()]) {
        const alternative = place(order)
        if (alternative.length > best.length) best = alternative
        if (best.length === Math.min(remaining.length, slots.length)) break
      }
    }
    groups.push(best)
    const placed = new Set(best.map((label) => label.device.id))
    remaining = remaining.filter((pin) => !placed.has(pin.device.id))
  }
  return { scale, groups }
}
