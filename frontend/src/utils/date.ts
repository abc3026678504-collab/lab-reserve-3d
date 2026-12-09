/** 日期工具：只做 YYYY-MM-DD 字符串运算，不依赖本机时区。 */

const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

function toUtc(date: string): Date {
  const [y, m, d] = date.split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, d))
}

function fromUtc(dt: Date): string {
  const y = dt.getUTCFullYear()
  const m = String(dt.getUTCMonth() + 1).padStart(2, '0')
  const d = String(dt.getUTCDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

export function addDays(date: string, days: number): string {
  const dt = toUtc(date)
  dt.setUTCDate(dt.getUTCDate() + days)
  return fromUtc(dt)
}

export function weekdayOf(date: string): string {
  return WEEKDAYS[toUtc(date).getUTCDay()]
}

/** 12月10日 */
export function formatMonthDay(date: string): string {
  const [, m, d] = date.split('-').map(Number)
  return `${m}月${d}日`
}

/** 12月10日 周四 */
export function formatDateLabel(date: string): string {
  return `${formatMonthDay(date)} ${weekdayOf(date)}`
}

export function compareDate(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0
}
