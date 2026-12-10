<script setup lang="ts">
import { readableError } from '@/services/http'
import { computed, ref } from 'vue'
import { api, params, setToken, type Page } from '@/services/http'
import { currentUser, type User } from '@/services/authService'
import { usePage } from '@/composables/usePage'
import { useToast } from '@/composables/useToast'
import BaseDialog from '@/components/common/BaseDialog.vue'
import PageControls from '@/components/common/PageControls.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'
import { DEVICE_STATUS } from '@/constants/status'
const keyword = ref(''),
  role = ref(''),
  enabled = ref('')
const { page, pages, total, records, refresh, loading, error } = usePage(
  (n) =>
    api<Page<User>>(
      '/admin/users?' +
        params({ page: n, size: 8, keyword: keyword.value, role: role.value, enabled: enabled.value }),
    ),
  [keyword, role, enabled],
)
const selectedId = ref(''),
  selected = computed(() => records.value.find((u) => u.id === selectedId.value) ?? records.value[0])
type Action = '新增用户' | '编辑用户' | '重置密码' | '启用用户' | '停用用户' | '删除用户'
const action = ref<Action | null>(null),
  target = ref<User>(),
  busy = ref(false),
  failure = ref('')
const form = ref({ username: '', name: '', affiliation: '', role: 'STUDENT', password: '' })
function open(next: Action, user?: User) {
  target.value = user
  action.value = next
  failure.value = ''
  form.value = {
    username: user?.username ?? '',
    name: user?.name ?? '',
    affiliation: user?.affiliation ?? '',
    role: user?.role ?? 'STUDENT',
    password: '',
  }
}
async function save() {
  if (busy.value || !action.value) return
  busy.value = true
  const path = '/admin/users/' + encodeURIComponent(target.value?.id ?? '')
  const { password, ...profile } = form.value
  try {
    switch (action.value) {
      case '新增用户':
        await api('/admin/users', 'POST', { ...profile, password, enabled: true })
        break
      case '编辑用户':
        await api(path, 'PUT', profile)
        break
      case '重置密码':
        await api(path + '/reset-password', 'POST', { password })
        break
      case '启用用户':
      case '停用用户':
        await api(path + '/status', 'PATCH', { enabled: action.value === '启用用户' })
        break
      case '删除用户':
        await api(path, 'DELETE')
        break
    }
    useToast().show({ kind: 'info', title: action.value + '成功' })
    if (target.value?.id === currentUser.value?.id && action.value === '重置密码') {
      setToken()
      currentUser.value = null
      location.replace('/login?passwordChanged=1')
      return
    }
    if (target.value?.id === currentUser.value?.id && action.value === '编辑用户') {
      currentUser.value = await api<User>('/auth/me')
    }
    action.value = null
    form.value.password = ''
    await refresh()
  } catch (e) {
    failure.value = readableError(e)
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <div class="split-page users">
    <section class="panel">
      <div class="toolbar">
        <input
          class="input"
          v-model="keyword"
          placeholder="搜索用户名、姓名或组织"
          aria-label="搜索用户"
        />
        <select class="select" v-model="role" aria-label="角色筛选">
          <option value="">全部角色</option>
          <option value="STUDENT">学生</option>
          <option value="ADMIN">管理员</option>
        </select>
        <select class="select" v-model="enabled" aria-label="状态筛选">
          <option value="">全部状态</option>
          <option value="true">已启用</option>
          <option value="false">已停用</option>
        </select>
        <button class="btn btn--primary" @click="open('新增用户')">新增用户</button>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>姓名 / 用户名</th>
              <th>学院或组织</th>
              <th>角色</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody v-spring-list>
            <tr
              v-for="u in records"
              :key="u.id"
              class="entity-glass"
              tabindex="0"
              :aria-selected="u.id === selected?.id"
              :class="{ 'is-selected': u.id === selected?.id }"
              @click="selectedId = u.id"
              @keydown.enter.self.prevent="selectedId = u.id"
              @keydown.space.self.prevent="selectedId = u.id"
            >
              <td>
                <button class="btn btn--ghost btn--sm" @click="selectedId = u.id">{{ u.name }}</button>
                <div class="cell-sub">{{ u.username }}</div>
              </td>
              <td>{{ u.affiliation }}</td>
              <td>{{ u.role === 'ADMIN' ? '管理员' : '学生' }}</td>
              <td>
                <StatusBadge
                  :view="{
                    ...DEVICE_STATUS[u.enabled ? 'AVAILABLE' : 'DISABLED'],
                    label: u.enabled ? '已启用' : '已停用',
                  }"
                />
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="!records.length" class="panel__body">
        {{ error || (loading ? '加载中…' : '没有匹配的用户') }}
      </p>
      <PageControls :page="page" :pages="pages" :total="total" @change="page = $event" />
    </section>
    <aside v-if="selected" class="panel">
      <div class="panel__header">
        <strong>{{ selected.name }}</strong>
        <span>{{ selected.username }}</span>
      </div>
      <div class="actions">
        <button class="btn" @click="open('编辑用户', selected)">编辑用户</button>
        <button class="btn" @click="open('重置密码', selected)">重置密码</button>
        <button
          class="btn"
          :disabled="selected.id === currentUser?.id"
          @click="open(selected.enabled ? '停用用户' : '启用用户', selected)"
        >
          {{ selected.enabled ? '停用用户' : '启用用户' }}
        </button>
        <button
          class="btn btn--danger"
          :disabled="selected.id === currentUser?.id"
          @click="open('删除用户', selected)"
        >
          删除用户
        </button>
      </div>
    </aside>
    <BaseDialog :open="!!action" :title="action || ''" :width="450" @close="!busy && (action = null)">
      <form class="actions" @submit.prevent="save">
        <template v-if="action === '编辑用户' || action === '新增用户'">
          <label>
            用户名
            <input class="input" v-model="form.username" required pattern="[A-Za-z0-9_.\-]{1,64}" />
          </label>
          <label>
            姓名
            <input class="input" v-model="form.name" required maxlength="80" />
          </label>
          <label>
            学院或组织
            <input class="input" v-model="form.affiliation" required maxlength="120" />
          </label>
          <label>
            角色
            <select class="select" v-model="form.role">
              <option value="STUDENT">学生</option>
              <option value="ADMIN">管理员</option>
            </select>
          </label>
        </template>
        <label v-if="action === '重置密码' || action === '新增用户'">
          新密码
          <input
            class="input"
            type="password"
            v-model="form.password"
            required
            minlength="6"
            maxlength="72"
            autocomplete="new-password"
          />
        </label>
        <p v-if="target">{{ action }} · {{ target.name }}（{{ target.username }}）</p>
        <p v-if="failure" class="field__error">{{ failure }}</p>
        <button class="btn btn--primary" :disabled="busy">确认{{ action }}</button>
      </form>
    </BaseDialog>
  </div>
</template>
<style scoped>
.users {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 248px;
  gap: 16px;
  align-items: start;
}
.toolbar {
  flex-wrap: wrap;
}
.toolbar .input {
  max-width: 240px;
}
.toolbar .select {
  width: auto;
}
.actions,
.actions label {
  display: grid;
  gap: 8px;
}
.actions {
  padding: 18px;
}
.actions label {
  gap: 5px;
}
@media (max-width: 1000px) {
  .users {
    grid-template-columns: 1fr;
  }
}
</style>
