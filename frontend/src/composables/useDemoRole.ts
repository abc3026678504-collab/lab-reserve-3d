import { computed, ref } from 'vue'
import { DEMO_USERS } from '@/services'

/**
 * 演示角色：仅决定界面展示哪套导航，不是登录或权限系统。
 * 刻意只保存在内存中（不写 localStorage/cookie），刷新后由路由决定角色。
 */
export type DemoRole = 'STUDENT' | 'ADMIN'

const role = ref<DemoRole>('STUDENT')

export function useDemoRole() {
  return {
    role,
    user: computed(() => DEMO_USERS[role.value]),
    setRole(next: DemoRole) {
      role.value = next
    },
  }
}
