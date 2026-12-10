import { ref } from 'vue'
import { api, setToken, token } from './http'
export interface User {
  id: string
  username: string
  name: string
  affiliation: string
  role: 'STUDENT' | 'ADMIN'
  enabled: boolean
}
export const currentUser = ref<User | null>(null)
export async function restoreSession() {
  if (!token()) currentUser.value = null
  else if (!currentUser.value) currentUser.value = await api<User>('/auth/me')
  return currentUser.value
}
export async function login(username: string, password: string) {
  const data = await api<{ token: string; user: User }>('/auth/login', 'POST', { username, password })
  setToken(data.token)
  currentUser.value = data.user
  return data.user
}
export async function logout() {
  try {
    await api('/auth/logout', 'POST')
  } finally {
    setToken()
    currentUser.value = null
    location.replace('/login')
  }
}
