<template>
  <ReagentDetailPopup
    v-model:show="visible"
    :currentReagent="reagent"
  >
    <template #last-use>
      <p class="last-use">
        <span class="label">最后取用：</span>
        <span class="last-use__text">{{ lastUseText }}</span>
        <span
          v-if="canEditUsage || canRevokeUsage"
          class="last-use__actions"
        >
          <van-button
            v-if="canEditUsage"
            size="mini"
            plain
            type="primary"
            @click="openEditUsage"
          >
            修改用量
          </van-button>
          <van-button
            v-if="canRevokeUsage"
            size="mini"
            plain
            type="danger"
            @click="onRevokeUsage"
          >
            撤销
          </van-button>
        </span>
      </p>
    </template>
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
        @click="reagent && requestRestock(reagent.id, !reagent.needsRestock)"
      >
        {{ reagent?.needsRestock ? '完成补货' : '需要补货' }}
      </van-button>
      <van-button
        v-if="
          reagent?.category === ReagentCategory.HAZARDOUS ||
          reagent?.category === ReagentCategory.CHROMATOGRAPHY
        "
        type="primary"
        @click="onRemoveEmptyBottle"
        >移除已用完
      </van-button>
      <van-button
        v-if="
          reagent?.category === ReagentCategory.HAZARDOUS ||
          reagent?.category === ReagentCategory.CHROMATOGRAPHY
        "
        type="primary"
        @click="onAddNewBottle"
        >增加新入库
      </van-button>
      <van-button
        type="primary"
        @click="openUsageList"
        >使用记录
      </van-button>
      <van-button
        type="primary"
        @click="showMovePopup = true"
      >
        移动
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
  <ReagentUsePopup
    v-model:show="showEditPopup"
    v-model:value="editUsageInput"
    title="修改用量"
    @confirm="confirmEditUsage"
    :unit="reagent?.unit ?? 0"
  />
  <DeleteDialog
    v-model:visible="showDeleteDialog"
    @confirm="confirmDelete"
  />
  <ReagentMovePopup
    v-model:show="showMovePopup"
    :reagent="reagent"
    :submitting="moveSubmitting"
    @confirm="confirmMove"
  />
  <van-popup
    v-model:show="showUsageListPopup"
    position="bottom"
    height="70%"
  >
    <van-cell
      class="date-cell"
      is-link
      @click="showCalendar = true"
      >{{ startTimeText }} ~ {{ endTimeText }}
      <van-button
        plain
        type="primary"
        size="mini"
        @click.stop="exportUsageList"
        >导出为表格</van-button
      >
    </van-cell>
    <van-calendar
      v-model:show="showCalendar"
      type="range"
      :default-date="defaultDateRange"
      :min-date="new Date(2026, 0, 1)"
      :max-date="new Date()"
      :allow-same-day="true"
      @confirm="onConfirm"
    />
    <div class="usage-body">
      <div
        class="usage-row usage-header"
        :class="{ 'usage-row--compact': !showAmountCols }"
      >
        <span>使用人</span>
        <span>使用时间</span>
        <span v-if="showAmountCols">使用量</span>
        <span v-if="showAmountCols">剩余量</span>
        <span v-if="showAmountCols">操作</span>
      </div>
      <div class="usage-scroll">
        <van-loading
          v-if="usageLoading"
          class="usage-tip"
          size="20"
        >
          加载中…
        </van-loading>
        <van-empty
          v-else-if="!usageList.length"
          description="该时间范围内没有使用记录"
        />
        <div
          v-for="item in usageList"
          :key="item.id"
          class="usage-row"
          :class="{ 'usage-row--compact': !showAmountCols }"
        >
          <span>{{ item.userName }}</span>
          <span>{{ item.usageTime.slice(0, 16) }}</span>
          <span v-if="showAmountCols">{{
            item.amount != null || item.amount === 0
              ? item.amount + (REAGENT_UNITS.at(reagent?.unit ?? 0) ?? 'ml')
              : '—'
          }}</span>
          <span v-if="showAmountCols">{{
            item.remainingAfter != null
              ? item.remainingAfter + (REAGENT_UNITS.at(reagent?.unit ?? 0) ?? 'ml')
              : '—'
          }}</span>
          <span v-if="showAmountCols">{{ EventTypeMap[item.eventType]?.text }}</span>
        </div>
      </div>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import ReagentDetailPopup from '@/components/ReagentDetailPopup.vue'
import ReagentUsePopup from '@/components/ReagentUsePopup.vue'
import ReagentMovePopup from '@/components/ReagentMovePopup.vue'
import DeleteDialog from '@/components/DeleteDialog.vue'
import { deleteReagentById, markReagentNeedsRestock, moveReagent } from '@/api/reagents'
import type { Reagent } from '@/api/reagents'
import { addReagentUsage, addNewBottle, removeEmptyBottle } from '@/api/reagentUsage'
import { useUserStore } from '@/stores/user'
import { showConfirmDialog, showToast } from 'vant'
import { COUNT_BASED_CATEGORIES, ReagentCategory, REAGENT_UNITS } from '@/constants/reagent'
import {
  getReagentUsageByDate,
  outputReagentUsageToExcel,
  getEventUseTimes,
  getLastReagentUse,
  editReagentUsage,
  revokeReagentUsage,
  type ReagentUsage,
  type ReagentUsageList,
  type LastReagentUse,
} from '@/api/reagentUsage'
import { dateStr } from '@/utils/date'
import { EventTypeMap } from '@/constants/reagentUsage'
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
const startTimeText = ref(dateStr(defaultDateRange.value[0]))
const endTimeText = ref(dateStr(defaultDateRange.value[1]))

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

const requestRestock = async (reagentId: number, needsRestock: boolean) => {
  try {
    await markReagentNeedsRestock(reagentId, needsRestock)
    emit('refresh')
    visible.value = false
  } catch (error) {
    console.error('标记需要补货失败:', error)
  }
}

function exportUsageList() {
  if (!props.reagent) return
  outputReagentUsageToExcel(
    props.reagent.id,
    startTimeText.value,
    endTimeText.value,
    REAGENT_UNITS.at(props.reagent.unit ?? 0) ?? 'ml',
    props.reagent.category,
    props.reagent.name,
  )
}

const onRemoveEmptyBottle = async () => {
  try {
    await showConfirmDialog({
      title: '移除空瓶',
      message: '确认移除该试剂的空瓶吗？',
    })
  } catch {
    return // 取消
  }
  if (!props.reagent) return
  try {
    await removeEmptyBottle(props.reagent.id, userStore.userId ?? 0)
    emit('refresh')
  } catch (error) {
    console.error('移除空瓶失败:', error)
  }
}

const onAddNewBottle = async () => {
  try {
    await showConfirmDialog({
      title: '增加新入库',
      message: '确认新入库一瓶该试剂吗？',
    })
  } catch {
    return // 取消
  }
  if (!props.reagent) return
  try {
    await addNewBottle(props.reagent.id, userStore.userId ?? 0)
    emit('refresh')
  } catch (error) {
    console.error('增加新入库失败:', error)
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

const showCalendar = ref(false)

const openUsageList = () => {
  usageList.value = []
  showUsageListPopup.value = true
  UsageOnLoad(startTimeText.value, endTimeText.value)
}

const onConfirm = (dateRange: [Date, Date]) => {
  if (!props.reagent) return
  startTimeText.value = dateStr(dateRange[0])
  endTimeText.value = dateStr(dateRange[1])
  usageList.value = []
  showCalendar.value = false
  UsageOnLoad(startTimeText.value, endTimeText.value)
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
    usageList.value = usageListData?.records ?? []
  } catch (error) {
    console.error('获取使用记录失败:', error)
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

// 最后一次取用：展示用，编辑/撤销仅对本人开放
const lastUse = ref<LastReagentUse | null>(null)

const loadLastUse = async () => {
  const reagentId = props.reagent?.id
  if (reagentId === undefined) {
    lastUse.value = null
    return
  }
  try {
    const data = await getLastReagentUse(reagentId)
    // 期间切换了试剂时丢弃过期响应
    if (props.reagent?.id === reagentId) lastUse.value = data
  } catch (error) {
    console.error('获取最后取用失败:', error)
  }
}

watch([visible, () => props.reagent?.id], ([show, id], [, prevId]) => {
  if (id !== prevId) lastUse.value = null
  if (show) loadLastUse()
})

const lastUseAmountText = computed(() => {
  if (!lastUse.value) return ''
  if (props.reagent && COUNT_BASED_CATEGORIES.has(props.reagent.category)) return '1 次'
  if (lastUse.value.amount == null) return '—'
  return `${lastUse.value.amount} ${REAGENT_UNITS.at(props.reagent?.unit ?? 0) ?? 'ml'}`
})

const lastUseText = computed(() => {
  if (!lastUse.value) return '暂无'
  return `${lastUse.value.userName ?? '未知用户'} ${lastUseAmountText.value}`
})

const isMineLastUse = computed(
  () =>
    lastUse.value !== null &&
    userStore.userId !== null &&
    lastUse.value.userId === userStore.userId,
)
// 用量编辑仅对有用量语义的类别（危化品/色谱级）开放，撤销对所有类别开放
const canEditUsage = computed(
  () => isMineLastUse.value && showAmountCols.value && lastUse.value?.amount != null,
)
const canRevokeUsage = computed(() => isMineLastUse.value)

const showEditPopup = ref(false)
const editUsageInput = ref('')

const openEditUsage = () => {
  editUsageInput.value = String(lastUse.value?.amount ?? '')
  showEditPopup.value = true
}

const confirmEditUsage = async (usageInput: string) => {
  if (userStore.userId === null || !lastUse.value) return
  try {
    await editReagentUsage(lastUse.value.id, userStore.userId, Number(usageInput))
    emit('refresh')
    showEditPopup.value = false
    visible.value = false
  } catch (error) {
    console.error('修改试剂用量失败:', error)
  }
}

// 移动：成功后关掉两层弹层并刷新——移走的试剂在当前区域列表里已不存在
const showMovePopup = ref(false)
const moveSubmitting = ref(false)
const confirmMove = async (zoneId: number) => {
  if (userStore.userId === null || !props.reagent) return
  moveSubmitting.value = true
  try {
    await moveReagent(props.reagent.id, zoneId, userStore.userId)
    showToast('已移动')
    showMovePopup.value = false
    visible.value = false
    emit('refresh')
  } catch (error) {
    console.error('移动试剂失败:', error)
  } finally {
    moveSubmitting.value = false
  }
}

const onRevokeUsage = async () => {
  if (userStore.userId === null || !lastUse.value) return
  try {
    await showConfirmDialog({
      title: '撤销取用',
      message: `确认撤销最后一次取用（${lastUseAmountText.value}）？撤销后余量恢复。`,
    })
  } catch {
    return // 取消
  }
  try {
    await revokeReagentUsage(lastUse.value.id, userStore.userId)
    emit('refresh')
    visible.value = false
  } catch (error) {
    console.error('撤销试剂取用失败:', error)
  }
}
</script>

<style scoped>
.last-use {
  display: flex;
  align-items: center;
  margin: 8px 0;
  color: #666;
}

.last-use .label {
  flex: 0 0 5em; /* 与详情弹层内其它标签对齐 */
}

.last-use__text {
  flex: 1;
}

.last-use__actions {
  display: flex;
  gap: 8px;
}

.date-cell :deep(.van-cell__value) {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
}

.date-cell :deep(.van-cell__right-icon) {
  margin-left: 8px;
}

.usage-row {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr 1fr 0.8fr;
  padding: 10px 16px;
  font-size: 14px;
  border-bottom: 1px solid #ebedf0;
  text-align: center;
  align-items: center;
}

.usage-row--compact {
  grid-template-columns: 1fr 2fr;
}

.usage-body {
  display: flex;
  flex-direction: column;
  height: calc(100% - 44px); /* 减去顶部 van-cell 的高度 */
}

.usage-scroll {
  flex: 1;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
}

.usage-tip {
  padding: 24px 0;
  text-align: center;
}

.usage-header {
  background: #f7f8fa;
  font-weight: 600;
}
</style>
