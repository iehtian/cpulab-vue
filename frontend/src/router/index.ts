import { createRouter, createWebHistory } from 'vue-router'
import type { RouteLocationNormalizedLoaded } from 'vue-router'
import { getDeviceById } from '@/config/devices'
import Platformview from '@/components/PlatformView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'Home',
      redirect: '/devices',
    },
    {
      path: '/devices',
      name: 'DeviceList',
      component: () => import('../views/mobile/DeviceList.vue'),
      meta: {
        title: '仪器',
        isTabPage: true,
      },
    },
    {
      path: '/devices/:deviceId',
      name: 'Device',
      component: Platformview,
      meta: {
        title: (route: RouteLocationNormalizedLoaded) =>
          getDeviceById(String(route.params.deviceId))?.name ?? '设备预约',
      },
      props: {
        mobile: () => import('../views/mobile/DeviceMobile.vue'),
      },
    },
    {
      path: '/user',
      name: 'User',
      component: () => import('../views/mobile/MobileUser.vue'),
      meta: {
        title: '我的',
        isTabPage: true,
      },
    },
    {
      path: '/manager',
      name: 'Manager',
      component: () => import('../views/mobile/Manager.vue'),
      meta: {
        title: '试剂',
        isTabPage: true,
      },
    },
    {
      path: '/spaces/:id',
      name: 'Spaces',
      component: () => import('../views/mobile/Spaces.vue'),
      meta: {
        title: '空间详情',
      },
    },
    {
      path: '/restock',
      name: 'Restock',
      component: () => import('../views/mobile/ReagentRestock.vue'),
      meta: {
        title: '补货',
      },
    },
    {
      path: '/common-used',
      name: 'CommonUsed',
      component: () => import('../views/CommonUsedReagents.vue'),
      meta: {
        title: '常用试剂',
      },
    },
    {
      path: '/reagent-search',
      name: 'ReagentSearch',
      component: () => import('../views/mobile/ReagentSearch.vue'),
      meta: {
        title: '搜索',
      },
    },
    {
      path: '/oauth/authorize',
      name: 'OAuthAuthorize',
      component: () => import('../views/OAuthAuthorize.vue'),
      meta: {
        title: '授权确认',
      },
    },
  ],
})

export default router
