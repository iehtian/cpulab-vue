<template>
  <van-search
    v-model="searchKeyword"
    placeholder="请输入试剂名称"
  />
  <ReagentList
    :reagents="showReagents"
    @select="openDetailById"
  />
  <ReagentDetailActions
    v-model:show="showDetailPopup"
    :reagent="currentReagent"
    @refresh="fetchNeedsRestockReagents"
  />
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import ReagentList from '@/components/ReagentList.vue'
import ReagentDetailActions from '@/components/ReagentDetailActions.vue'
import { getNeedsRestockReagents } from '@/api/reagents'
import type { Reagent } from '@/api/reagents'

const needsRestockReagents = ref<Reagent[]>([])

const fetchNeedsRestockReagents = async () => {
  try {
    needsRestockReagents.value = await getNeedsRestockReagents()
  } catch (err) {
    console.error('获取需要补货的试剂失败:', err)
  }
}

const searchKeyword = ref('')
const showReagents = computed(() => {
  if (!searchKeyword.value) {
    return needsRestockReagents.value
  }
  return needsRestockReagents.value.filter((reagent) => reagent.name.includes(searchKeyword.value))
})

const showDetailPopup = ref(false)
const currentReagentId = ref(-1)
const currentReagent = computed(() =>
  needsRestockReagents.value.find((r) => r.id === currentReagentId.value),
)
const openDetailById = (id: number) => {
  currentReagentId.value = id
  showDetailPopup.value = true
}

onMounted(fetchNeedsRestockReagents)
</script>
