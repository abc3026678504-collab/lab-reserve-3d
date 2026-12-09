/**
 * 适配层公共工具。
 * 模拟数据通过 Promise + 短暂延迟返回，用于呈现加载态；返回深拷贝，防止页面意外修改模拟源数据。
 */
export function mockResponse<T>(data: T, ms = 260): Promise<T> {
  const copy = structuredClone(data)
  return new Promise((resolve) => window.setTimeout(() => resolve(copy), ms))
}

export function requireFound<T>(value: T | undefined, what: string): T {
  if (value === undefined) throw new Error(`演示数据中未找到：${what}`)
  return value
}
