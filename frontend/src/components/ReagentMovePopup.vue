<template>
  <van-popup
    v-model:show="visible"
    position="bottom"
    round
    height="70%"
  >
    <div class="move">
      <h3 class="move__title">移动：{{ reagent?.name }}</h3>
      <p class="move__current"><span class="label">当前位置：</span>{{ currentPath ?? '未知' }}</p>
      <van-search
        v-model="keyword"
        placeholder="搜索空间或区域"
      />
      <div class="move__list">
        <van-loading
          v-if="loading"
          class="move__tip"
          size="20"
        >
          加载中…
        </van-loading>
        <van-empty
          v-else-if="!filteredZones.length"
          description="没有可选的区域"
          image-size="60"
        />
        <template v-else>
          <van-cell
            v-for="zone in filteredZones"
            :key="zone.id"
            :title="zone.path"
            :label="zone.id === reagent?.zoneId ? '当前位置' : undefined"
            clickable
            :disabled="zone.id === reagent?.zoneId"
            :class="{ 'move__cell--selected': zone.id === selectedZoneId }"
            @click="onSelect(zone)"
          >
            <template #right-icon>
              <van-icon
                v-if="zone.id === selectedZoneId"
                name="success"
                color="#1989fa"
              />
            </template>
          </van-cell>
        </template>
      </div>
      <div class="action-buttons">
        <van-button
          type="primary"
          :disabled="selectedZoneId === null"
          :loading="submitting"
          @click="onConfirm"
        >
          确认移动
        </van-button>
        <van-button
          type="primary"
          @click="visible = false"
        >
          取消
        </van-button>
      </div>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import type { Reagent } from '@/api/reagents'
import { getAllSpaces } from '@/api/spaces'
import { getZonesBySpace, type Zone } from '@/api/zones'

interface ZonePath {
  id: number
  path: string
}

// 区域树很少变动，模块级缓存让复用详情弹层的几个页面共用同一份路径清单
let cachedZonePaths: ZonePath[] | null = null

const loadZonePaths = async (): Promise<ZonePath[]> => {
  if (cachedZonePaths) return cachedZonePaths
  const spaces = await getAllSpaces()
  const trees = await Promise.all(spaces.map((space) => getZonesBySpace(space.id)))
  const paths: ZonePath[] = []
  const walk = (zones: Zone[], prefix: string) => {
    for (const zone of zones) {
      const path = `${prefix}/${zone.name}`
      paths.push({ id: zone.id, path })
      if (zone.children?.length) walk(zone.children, path)
    }
  }
  spaces.forEach((space, index) => walk(trees[index] ?? [], space.name))
  cachedZonePaths = paths
  return paths
}

const props = defineProps<{
  reagent?: Reagent
  submitting?: boolean
}>()

const emit = defineEmits<{
  confirm: [zoneId: number]
}>()

const visible = defineModel<boolean>('show', { default: false })

const zonePaths = ref<ZonePath[]>([])
const loading = ref(false)
const keyword = ref('')
const selectedZoneId = ref<number | null>(null)

const currentPath = computed(
  () => zonePaths.value.find((zone) => zone.id === props.reagent?.zoneId)?.path ?? null,
)

const filteredZones = computed(() => {
  const kw = keyword.value.trim()
  if (!kw) return zonePaths.value
  return zonePaths.value.filter((zone) => zone.path.includes(kw))
})

watch(visible, async (show) => {
  if (!show) return
  keyword.value = ''
  selectedZoneId.value = null
  if (cachedZonePaths) {
    zonePaths.value = cachedZonePaths
    return
  }
  loading.value = true
  try {
    zonePaths.value = await loadZonePaths()
  } catch (error) {
    console.error('获取区域列表失败:', error)
  } finally {
    loading.value = false
  }
})

const onSelect = (zone: ZonePath) => {
  if (zone.id === props.reagent?.zoneId) return // 当前所在区域不可选
  selectedZoneId.value = zone.id
}

const onConfirm = () => {
  if (selectedZoneId.value === null) return
  emit('confirm', selectedZoneId.value)
}
</script>

<style scoped>
.move {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.move__title {
  margin: 16px 16px 0;
}

.move__current {
  display: flex;
  margin: 8px 16px;
  color: #666;
}

.move__current .label {
  flex: 0 0 5em;
}

.move__list {
  flex: 1;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
}

.move__tip {
  padding: 24px 0;
  text-align: center;
}

.move__cell--selected {
  background-color: #ecf9ff;
}
</style>
