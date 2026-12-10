<template>
  <UserLogin v-if="userStore.loggedIn" />
  <UserLogout v-else />
</template>

<script setup lang="ts">
import { useUserStore } from '@/stores/user.ts'
import UserLogin from '@/views/mobile/UserLogin.vue'
import UserLogout from '@/views/mobile/UserLogout.vue'
const userStore = useUserStore()
</script>
