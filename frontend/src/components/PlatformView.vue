<template>
  <component :is="view" />
</template>

<script lang="ts" setup>
import { computed, defineAsyncComponent } from 'vue'
import { useViewportStore } from '@/stores/viewport'

const props = defineProps<{
  mobile: () => Promise<any>
  desktop: () => Promise<any>
}>()

const viewport = useViewportStore()
const view = computed(() => defineAsyncComponent(viewport.isMobile ? props.mobile : props.desktop))
</script>
