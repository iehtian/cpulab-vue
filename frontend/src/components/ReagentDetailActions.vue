<template>
  <ReagentDetailPopup
    v-model:show="visible"
    :currentReagent="reagent"
  >
    <template #action-buttons>
      <van-button
        v-if="reagent?.category !== ReagentCategory.NORMAL"
        type="primary"
        @click="reagent && requestUse(reagent)"
      >
        取用
      </van-button>
      <van-button
        type="danger"
        @click="reagent && requestRestock(reagent.id, !reagent.need2restock)"
      >
        {{ reagent?.need2restock ? '完成补货' : '需要补货' }}
      </van-button>
      <van-button
        type="primary"
        @click="openUsageList"
        >使用记录
      </van-button>
      <van-button
        v-if="editable"
        type="danger"
        @click="emit('edit')"
      >
        编辑
      </van-button>
      <van-button
        type="danger"
        @click="showDeleteDialog = true"
      >
        删除
      </van-button>
    </template>
  </ReagentDetailPopup>

  <ReagentUsePopup
    v-model:show="showUsagePopup"
    @confirm="confirmUsage"
    :unit="reagent?.unit ?? 0"
  />
  <DeleteDialog
    v-model:visible="showDeleteDialog"
    @confirm="confirmDelete"
  />
  <van-popup
    v-model:show="showUsageListPopup"
    position="bottom"
    height="70%"
  >
    <van-cell
      title="使用记录"
      is-link
      @click="showCalendar = true"
    />
    <van-calendar
      v-model:show="showCalendar"
      type="range"
      :default-date="defaultDateRange"
      :min-date="new Date(2026, 0, 1)"
      :max-date="new Date()"
      :allow-same-day="true"
      @confirm="onConfirm"
    />
    <van-list
      v-model:loading="usageLoading"
      :finished="usageFinished"
      finished-text="没有更多了"
      @load="UsageOnLoad"
    >
      <div
        class="usage-row usage-header"
        :class="{ 'usage-row--compact': !showAmountCols }"
      >
        <span>使用人</span>
        <span>使用时间</span>
        <span v-if="showAmountCols">使用量</span>
        <span v-if="showAmountCols">剩余量</span>
      </div>
      <div
        v-for="item in usageList"
        :key="item.id"
        class="usage-row"
        :class="{ 'usage-row--compact': !showAmountCols }"
      >
        <span>{{ item.user_name }}</span>
        <span>{{ item.usage_time.slice(0, 16) }}</span>
        <span v-if="showAmountCols">{{
          item.amount != null ? item.amount + (REAGENT_UNITS.at(reagent?.unit ?? 0) ?? 'ml') : '—'
        }}</span>
        <span v-if="showAmountCols">{{
          item.remaining_after != null
            ? item.remaining_after + (REAGENT_UNITS.at(reagent?.unit ?? 0) ?? 'ml')
            : '—'
        }}</span>
      </div>
    </van-list>
  </van-popup>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import ReagentDetailPopup from '@/components/ReagentDetailPopup.vue'
import ReagentUsePopup from '@/components/ReagentUsePopup.vue'
import DeleteDialog from '@/components/DeleteDialog.vue'
import { deleteReagentById, markReagentNeed2Restock } from '@/api/reagent'
import type { Reagent } from '@/api/reagent'
import { addReagentUsage } from '@/api/reagentusage'
import { useUserStore } from '@/stores/user'
import { COUNT_BASED_CATEGORIES, ReagentCategory, REAGENT_UNITS } from '@/constants/reagent'
import {
  getReagentUsageByDate,
  getEventUseTimes,
  type ReagentUsage,
  type ReagentUsageList,
} from '@/api/reagentusage'
import { dateStr } from '@/utils/date'
const showUsageListPopup = ref(false)
const defaultDateRange = ref<[Date, Date]>([
  new Date(new Date().setDate(new Date().getDate() - 7)), // 开始
  new Date(), // 结束
])

const props = defineProps<{
  reagent?: Reagent
}>()

const emit = defineEmits<{
  refresh: []
  edit: []
}>()

const visible = defineModel<boolean>('show', { default: false })
const userStore = useUserStore()

// 危化品/生物试剂按次计数直接记录，其余类别弹窗手动录入用量
const showUsagePopup = ref(false)
const requestUse = async (reagent: Reagent) => {
  if (userStore.userId === null) return
  if (COUNT_BASED_CATEGORIES.has(reagent.category)) {
    try {
      await addReagentUsage(reagent.id, userStore.userId, 0)
      emit('refresh')
    } catch (error) {
      console.error('记录试剂使用失败:', error)
    }
  } else {
    showUsagePopup.value = true
  }
  visible.value = false
}
const confirmUsage = async (usageInput: string) => {
  if (userStore.userId === null || !props.reagent) return
  try {
    await addReagentUsage(props.reagent.id, userStore.userId, Number(usageInput))
    emit('refresh')
    showUsagePopup.value = false
    visible.value = false
  } catch (error) {
    console.error('记录试剂使用失败:', error)
  }
}

const requestRestock = async (reagentId: number, need2restock: boolean) => {
  try {
    await markReagentNeed2Restock(reagentId, need2restock)
    emit('refresh')
    visible.value = false
  } catch (error) {
    console.error('标记需要补货失败:', error)
  }
}

const showDeleteDialog = ref(false)
const confirmDelete = async () => {
  if (!props.reagent) return
  await deleteReagentById(props.reagent.id)
  showDeleteDialog.value = false
  visible.value = false
  emit('refresh')
}

const usageList = ref<ReagentUsage[]>([])
const usageLoading = ref(false)
const usageFinished = ref(false)

const showCalendar = ref(false)

const openUsageList = () => {
  usageList.value = []
  usageFinished.value = false
  showUsageListPopup.value = true
  UsageOnLoad(dateStr(defaultDateRange.value[0]), dateStr(defaultDateRange.value[1]))
}

const onConfirm = (dateRange: [Date, Date]) => {
  if (!props.reagent) return
  const startTime = dateStr(dateRange[0])
  const endTime = dateStr(dateRange[1])
  usageList.value = []
  usageFinished.value = false
  showCalendar.value = false
  UsageOnLoad(startTime, endTime)
}

const UsageOnLoad = async (startTime: string, endTime: string) => {
  if (!props.reagent) return
  usageLoading.value = true
  try {
    const usageListData: ReagentUsageList = await getReagentUsageByDate(
      props.reagent.id,
      startTime,
      endTime,
    )
    usageList.value.push(...usageListData.records)
    usageFinished.value = true
  } catch {
    // 请求失败时停止 van-list 继续触发 load，避免 loading 卡死
    usageFinished.value = true
  } finally {
    usageLoading.value = false
  }
}

const showAmountCols = computed(
  () =>
    props.reagent?.category === ReagentCategory.CHROMATOGRAPHY ||
    props.reagent?.category === ReagentCategory.HAZARDOUS,
)
const editable = ref(false)
watch(
  () => props.reagent,
  async () => {
    editable.value = false
    if (!props.reagent) return
    const times: ReagentUsageList = await getEventUseTimes(props.reagent?.id)
    editable.value = !times
  },
)
</script>

<style scoped>
.usage-row {
  display: grid;
  grid-template-columns: 1fr 2fr 1fr 1fr;
  padding: 10px 16px;
  font-size: 14px;
  border-bottom: 1px solid #ebedf0;
  text-align: center;
  align-items: center;
}

.usage-row--compact {
  grid-template-columns: 1fr 2fr;
}

.usage-header {
  position: sticky;
  top: 0;
  background: #f7f8fa;
  font-weight: 600;
  z-index: 1;
}
</style>
