<template>
  <!-- 详情弹层 -->
  <van-popup
    v-model:show="visible"
    round
    position="bottom"
  >
    <div
      class="detail"
      v-if="currentReagent"
    >
      <h3>{{ currentReagent.name }}</h3>
      <p><span class="label">CAS 号：</span>{{ currentReagent.casNumber || '-' }}</p>
      <p
        v-if="
          currentReagent.category === ReagentCategory.CHROMATOGRAPHY ||
          currentReagent.category === ReagentCategory.HAZARDOUS
        "
      >
        <span class="label">容量：</span>{{ currentReagent.capacity ?? '-' }}
      </p>
      <p
        v-if="
          currentReagent.category === ReagentCategory.CHROMATOGRAPHY ||
          currentReagent.category === ReagentCategory.HAZARDOUS
        "
      >
        <span class="label">瓶数：</span>{{ currentReagent.bottleCount ?? '-' }}
      </p>
      <p><span class="label">需要补货：</span>{{ currentReagent.needsRestock ?? '-' }}</p>
      <p v-if="currentReagent.sites">
        <span class="label">存放地点：</span>{{ currentReagent.sites.join('/') }}
      </p>
      <slot name="last-use" />
    </div>
    <div
      v-permission
      class="action-buttons"
    >
      <slot name="action-buttons" />
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import type { Reagent } from '@/api/reagents'
import { ReagentCategory } from '@/constants/reagent'

defineProps<{
  currentReagent?: Reagent
}>()

const visible = defineModel<boolean>('show', { default: false })
</script>

<style scoped>
.detail {
  padding-left: 24px;
  padding-top: 12px;
  padding-bottom: 12px;
  padding-right: 12px;
}
.detail h3 {
  margin-top: 0;
}
.detail p {
  display: flex;
  margin: 8px 0;
  color: #666;
}
.detail .label {
  flex: 0 0 5em; /* 不伸不缩，所有标签固定占 5em，值的起点对齐 */
}
</style>
