<script setup lang="ts">
import SakugaAction from '@/components/common/SakugaAction.vue'
import { readableError } from '@/services/http'
import { computed, ref, watch } from 'vue'
import BaseDialog from './BaseDialog.vue'
import { api } from '@/services/http'
import { captureSubmitClick, feedbackPoint, useToast } from '@/composables/useToast'
const props = defineProps<{ action: string; id: string }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const labels: Record<string, string> = {
  approve: '批准预约',
  reject: '拒绝预约',
  confirm: '确认故障并转入维修',
  resolve: '标记为已修复',
  close: '关闭工单',
  maintenance: '设备维护',
  available: '恢复可用',
  disable: '停用设备',
}
const completed: Record<string, string> = {
  approve: '预约已批准',
  reject: '预约已拒绝',
  confirm: '设备已转入维修',
  resolve: '工单已标记为已修复',
  close: '工单已关闭',
  maintenance: '设备已设为维护中',
  available: '设备已恢复可用',
  disable: '设备已停用',
}
const positiveAction = computed(() => ['approve', 'resolve', 'available'].includes(props.action))
const note = ref(''),
  strategy = ref('CANCEL'),
  busy = ref(false),
  error = ref('')
watch(
  () => [props.id, props.action],
  () => {
    note.value = ''
    strategy.value = 'CANCEL'
    error.value = ''
  },
)
async function save(event: SubmitEvent) {
  if (busy.value) return
  const origin = feedbackPoint(event)
  const positive = positiveAction.value
  busy.value = true
  try {
    const id = encodeURIComponent(props.id),
      action = props.action
    if (action === 'approve' || action === 'reject')
      await api('/admin/reservations/' + id + '/' + action, 'POST', { reviewNote: note.value })
    else if (['maintenance', 'available', 'disable'].includes(action))
      await api('/admin/devices/' + id + '/status', 'PATCH', {
        status:
          action === 'maintenance' ? 'MAINTENANCE' : action === 'disable' ? 'DISABLED' : 'AVAILABLE',
        statusNote: note.value || null,
      })
    else
      await api('/admin/repairs/' + id + '/' + action, 'POST', {
        note: note.value,
        strategy: strategy.value,
      })
    useToast().show({ kind: positive ? 'success' : 'info', title: completed[action], origin })
    emit('saved')
    emit('close')
  } catch (e) {
    error.value = readableError(e)
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <BaseDialog
    :open="!!action"
    :title="labels[action] || ''"
    :width="450"
    @close="!busy && emit('close')"
  >
    <form class="handling" @click.capture="captureSubmitClick" @submit.prevent="save">
      <p v-if="action === 'confirm'">确认后，设备将进入维修状态。请选择怎样处理已有预约。</p>
      <label v-if="action === 'confirm'">
        如何处理已有预约
        <select v-model="strategy" class="select">
          <option value="CANCEL">取消预约并记录原因</option>
          <option value="REJECT">拒绝预约并记录原因</option>
        </select>
      </label>
      <label>
        处理说明
        <textarea
          v-model="note"
          class="textarea"
          :required="['reject', 'maintenance', 'disable'].includes(action)"
          :maxlength="['maintenance', 'disable', 'available'].includes(action) ? 255 : 500"
        ></textarea>
      </label>
      <p v-if="error" role="alert">{{ error }}</p>
      <SakugaAction v-if="positiveAction" type="submit" :disabled="busy">
        {{ busy ? '正在保存…' : labels[action] }}
      </SakugaAction>
      <button v-else class="btn btn--primary" :disabled="busy">
        {{ busy ? '正在保存…' : labels[action] }}
      </button>
    </form>
  </BaseDialog>
</template>
<style scoped>
.handling,
.handling label {
  display: grid;
  gap: 10px;
}
.handling {
  padding: 18px 24px 24px;
}
.handling > :deep(.sakuga-action) { justify-self: end; }
</style>
