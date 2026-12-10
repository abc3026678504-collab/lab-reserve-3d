<script setup lang="ts">
import { readableError } from '@/services/http'
import { ref, watch } from 'vue'
import type { Device, Laboratory } from '@/types/domain'
import BaseDialog from '@/components/common/BaseDialog.vue'
import { api } from '@/services/http'
import { useToast } from '@/composables/useToast'
const props = defineProps<{
  mode: null | '新增' | '编辑' | '删除'
  device?: Device
  labs: Laboratory[]
}>()
const emit = defineEmits<{ close: []; saved: [] }>()
const fields = ref({
  code: '',
  name: '',
  laboratoryId: '',
  model: '',
  category: '',
  modelKind: 'WORKSTATION',
  description: '',
})
const busy = ref(false),
  error = ref(''),
  target = ref<Device>()
const models = {
  PRINTER: '3D 打印机',
  RESIN_PRINTER: '光固化打印机',
  WORKSTATION: '工作站',
  LASER_CUTTER: '激光切割机',
  SCANNER: '扫描仪',
  CNC: '数控机床',
  OSCILLOSCOPE: '示波器',
  SOLDERING: '焊接台',
  SIGNAL_GENERATOR: '信号发生器',
  POWER_SUPPLY: '电源',
  LOGIC_ANALYZER: '逻辑分析仪',
  MICROSCOPE: '显微镜',
  STEREOSCOPE: '体视显微镜',
  BALANCE: '天平',
  PH_METER: '酸度计',
  STIRRER: '磁力搅拌器',
  REFRACTOMETER: '数字糖度计',
  COLORIMETER: '色差仪',
  OPTICAL_BENCH: '光具座',
  LUX_METER: '照度计',
}
watch(
  () => props.mode,
  (mode) => {
    error.value = ''
    const d = mode === '新增' ? undefined : props.device
    target.value = d
    fields.value = {
      code: d?.code ?? '',
      name: d?.name ?? '',
      laboratoryId: d?.laboratoryId ?? props.labs[0]?.id ?? '',
      category: d?.category ?? '',
      model: d?.model ?? '',
      modelKind: d?.modelKind ?? 'WORKSTATION',
      description: d?.description ?? '',
    }
  },
)
async function save() {
  if (busy.value) return
  busy.value = true
  try {
    const path = '/admin/devices' + (target.value ? '/' + encodeURIComponent(target.value.id) : '')
    if (props.mode === '删除') await api(path, 'DELETE')
    else
      await api(path, target.value ? 'PUT' : 'POST', {
        position: { x: 0, y: 0, z: 0, rotationY: 0 },
        instructions: [],
        specifications: [],
        stored: true,
        status: 'AVAILABLE',
        ...target.value,
        ...fields.value,
      })
    useToast().show({ kind: 'info', title: '设备已' + props.mode })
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
  <BaseDialog :open="!!mode" :title="mode + '设备'" :width="520" @close="!busy && emit('close')">
    <form class="device-form" @submit.prevent="save">
      <p v-if="mode === '删除'">
        删除 {{ target?.name }}（{{ target?.code }}）？已有预约和报修记录将保留。
      </p>
      <template v-else>
        <label>
          设备名称
          <input v-model="fields.name" class="input" maxlength="100" required />
        </label>
        <label>
          设备编号
          <input v-model="fields.code" class="input" maxlength="64" required />
        </label>
        <label>
          所属实验室
          <select v-model="fields.laboratoryId" :disabled="mode === '编辑'" class="select">
            <option v-for="lab in labs" :key="lab.id" :value="lab.id">{{ lab.name }}</option>
          </select>
        </label>
        <label>
          设备类别
          <input class="input" v-model="fields.category" required maxlength="80" />
        </label>
        <label>
          型号
          <input class="input" v-model="fields.model" required maxlength="120" />
        </label>
        <label>
          空间外观
          <select class="select" v-model="fields.modelKind">
            <option v-for="(label, key) in models" :value="key" :key="key">{{ label }}</option>
          </select>
        </label>
        <label>
          用途说明
          <textarea class="textarea" v-model="fields.description" maxlength="4000"></textarea>
        </label>
        <p v-if="mode === '新增'">新设备先收入库房，可在空间布置中摆放并发布。</p>
      </template>
      <p v-if="error" role="alert">{{ error }}</p>
      <button class="btn btn--primary" :disabled="busy">确认{{ mode }}</button>
    </form>
  </BaseDialog>
</template>
<style scoped>
.device-form,
.device-form label {
  display: grid;
  gap: 6px;
}
.device-form {
  padding: 18px 24px;
  gap: 12px;
}
</style>
