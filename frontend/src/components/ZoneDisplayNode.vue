<template>
  <van-tabs
    :active="active"
    @click-tab="onClickTab"
    sticky
  >
    <van-tab
      v-for="zone in zones"
      :key="zone.id"
      :title="zone.name"
    >
      <ZoneDisplayNode
        v-if="zone.children?.length"
        :zones="zone.children"
        :depth="depth + 1"
        :path="path.slice(1)"
        @selected="(e) => emit('selected', e)"
      />
    </van-tab>
  </van-tabs>
</template>
<script setup lang="ts">
import { computed } from 'vue'
import type { Zone } from '@/api/zones'

defineOptions({
  name: 'ZoneDisplayNode',
})
const props = defineProps<{
  zones: Zone[]
  depth: number
  path: number[]
}>()

const emit = defineEmits<{
  selected: [payload: { depth: number; index: number }]
}>()

const active = computed(() => props.path[0] ?? 0) // 只读

const onClickTab = ({ name }: { name: string | number }) => {
  emit('selected', { depth: props.depth, index: Number(name) })
}
</script>
