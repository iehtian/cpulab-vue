<template>
  <van-dialog
    v-model:show="visible"
    :title="title"
    show-cancel-button
    confirm-button-text="确定"
    :confirm-button-disabled="!isUsageValid"
    @confirm="handleConfirm"
  >
    <van-field
      v-model="usageInput"
      type="number"
      :label="`记录用量(${REAGENT_UNITS[unit]})`"
      :placeholder="`请输入用量（${REAGENT_UNITS[unit]}）`"
      :formatter="limitDecimals"
      :error-message="`注意，单位是${REAGENT_UNITS[unit]}`"
    />
  </van-dialog>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { REAGENT_UNITS } from '@/constants/reagent'
withDefaults(defineProps<{ unit: number; title?: string }>(), { title: '提示' })

const emit = defineEmits<{ confirm: [value: string] }>()
const visible = defineModel<boolean>('show', { required: true })
const usageInput = defineModel<string>('value', { default: '' })

const handleConfirm = () => {
  emit('confirm', Number(usageInput.value).toFixed(PRECISION))
  usageInput.value = ''
}

const isUsageValid = computed(() => {
  const n = Number(usageInput.value)
  return usageInput.value !== '' && Number.isFinite(n) && n > 0
})

const PRECISION = 3

// 截断多余小数位、去掉负号，保留 "1." 中间态
const limitDecimals = (value: string) => {
  const v = value.replace('-', '')
  const dot = v.indexOf('.')
  return dot === -1 ? v : v.slice(0, dot + 1 + PRECISION)
}
</script>
