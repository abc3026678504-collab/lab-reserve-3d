import { useToast } from '@/composables/useToast'

const key = 'labspace.session'
export const token = () => sessionStorage.getItem(key)
export function setToken(value?: string) {
  if (value) sessionStorage.setItem(key, value)
  else sessionStorage.removeItem(key)
}

export class UserMessage extends Error {}

export function readableError(error: unknown) {
  return error instanceof UserMessage ? error.message : '暂时无法完成操作，请稍后重试。'
}

function failure(status: number, detail: unknown, login: boolean) {
  if (login && status === 401)
    return '登录失败，请核对用户名和密码。如果仍无法登录，请联系管理员确认账号是否已启用。'
  if (status === 401) return '登录已过期，请重新登录。'
  if (status === 403) return '当前账号没有操作权限，请联系管理员。'
  if (status === 413) return '图片超过 5 MB，请压缩后重新选择。'
  if (status >= 500) return '服务暂时不可用，请稍后重试。'
  if (status === 405 || status === 415) return '当前页面无法提交这项内容，请刷新页面后重试。'
  const hints: Record<string, string> = {
    '请求参数不符合要求，请检查字段和取值': '有内容未填写或格式不正确，请检查表单后重新提交。',
    记录的唯一标识已被使用: '该编号已经存在，请换一个编号。',
    '附件须使用已上传图片的 URL': '未找到这张图片，请重新选择后提交。',
    '密码的 UTF-8 长度不能超过 72 字节': '密码太长，请缩短后重试。中文和表情会占用更多空间。',
    该设备时段已被预约: '该设备在这个时段已有预约，请选择其他时段。',
    当前不在签到时间窗内: '现在无法签到，请在预约详情中查看签到时间。',
    已超过取消时限: '已过取消截止时间，需要协助时请联系管理员。',
    '设备有未结报修工单，暂时无法收纳或删除': '设备还有待处理的报修，请先处理报修单。',
    收纳列表含未知或重复设备: '库房记录已变化，请刷新布局后再收纳设备。',
    '布局不能移除台账设备，请使用收纳操作': '要把设备移出房间，请在空间布置中选择“收纳”。',
    设备编号或标识与草稿冲突: '布局草稿中已有这台设备或相同编号，请检查草稿。',
    设备编号与草稿冲突: '布局草稿中已有这个设备编号，请换一个编号。',
    设备标识已被使用: '这台设备已有记录，请刷新设备列表。',
    设备所属实验室不符: '请选择该设备所属的实验室。',
    设备标识不一致: '设备记录已变化，请重新选择设备。',
    布局物件标识缺失或重复: '布局里有无法识别的物件，请刷新后重新摆放。',
    家具标识重复或位置尺寸无效: '请检查家具是否重复放置或超出房间范围。',
    实验室边界与门窗应使用预设值: '房间边界和门窗位置固定，请刷新后重新摆放。',
    设备坐标超出实验室范围或角度无效: '请把设备放回房间内，再确认摆放方向。',
    图片为空: '所选图片没有内容，请重新选择。',
    图片损坏或无法解码: '图片无法打开，请重新选择一张图片。',
    图片内容无法识别: '图片无法打开，请选择 PNG 或 JPEG 图片。',
    图片格式与后缀不一致: '图片的实际格式与文件名不符，请另存为 PNG 或 JPEG 后重试。',
    工单当前状态不允许此操作: '工单状态已变化，请刷新后查看可用操作。',
    预约当前状态不允许此操作: '预约状态已变化，请刷新后查看可用操作。',
  }
  if (typeof detail === 'string' && Object.prototype.hasOwnProperty.call(hints, detail))
    return hints[detail]
  const businessMessages = [
    '该时段已安排课程或闭馆',
    '该时段已开始或尚未开放预约',
    '您在该时段已有其他预约',
    '请填写维护或停用原因',
    '请通过设备台账编辑设备编号',
    '设备仍有维修中的工单，请先完成维修',
    '设备已收纳，无法预约或签到',
    '设备有关联的未完成预约，暂时无法收纳或删除',
    '同一时段不能重复提交',
    '只能操作本人的预约',
    '设备当前不可用',
    '设备编号已被使用',
    '用户不存在',
    '设备不存在',
    '实验室不存在',
    '时段不存在',
    '工单不存在',
    '预约不存在',
    '用户名已被使用',
    '不能撤销当前账号的管理员权限',
    '仅支持 PNG 和 JPEG 图片',
    '图片不能超过 1600 万像素',
    '布局版本已更新，请刷新后重新编辑',
  ]
  if (typeof detail === 'string' && businessMessages.includes(detail)) return detail + '。'
  if (status === 404) return '这条记录已不存在，请刷新列表。'
  return '操作未完成，请检查填写的内容后重试。'
}

export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const headers = new Headers()
  const session = token()
  const login = path === '/auth/login'
  if (session) headers.set('Authorization', 'Bearer ' + session)
  const form = body instanceof FormData
  if (body !== undefined && !form) headers.set('Content-Type', 'application/json')
  try {
    const response = await fetch('/api' + path, {
      method,
      headers,
      body: form ? body : body === undefined ? undefined : JSON.stringify(body),
    })
    if (response.status === 401 && !login && token() === session) {
      setToken()
      if (location.pathname !== '/login') location.replace('/login?expired=1')
    }
    const result = await response.json().catch(() => null)
    if (!result || !response.ok || result.code !== 0) {
      const message =
        result || response.status === 413 || response.status >= 500
          ? failure(response.status, result?.message, login)
          : '服务暂时无法响应，请稍后重试。'
      throw new UserMessage(message)
    }
    return result.data as T
  } catch (error) {
    const message =
      error instanceof TypeError ? '连接不上服务，请检查网络后重试。' : readableError(error)
    if (!login) useToast().show({ kind: 'warning', title: '操作未完成', message })
    throw new UserMessage(message)
  }
}

export interface Page<T> {
  records: T[]
  total: number
  pages: number
  current: number
}
export function params(values: Record<string, string | number | boolean | undefined>) {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(values))
    if (value !== undefined && value !== '') query.set(key, String(value))
  return query.toString()
}
