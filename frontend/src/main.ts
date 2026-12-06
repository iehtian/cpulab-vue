import './assets/main.css'
import './assets/vantbottombutton.css'
import './assets/quackback.css'
import { permission } from './directive/permission.ts'
import { applyLauncherVisibility } from './utils/quackback.ts'
import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import { useUserStore } from './stores/user.ts'
import Vant from 'vant'

import 'element-plus/dist/index.css'
import 'vant/lib/index.css'
import router from './router'
const app = createApp(App)

app.use(createPinia())

const userStore = useUserStore()
await userStore.checkAuth()

app.use(ElementPlus, {
  locale: zhCn,
})
app.use(Vant)
app.use(router)
app.directive('permission', permission)

// 恢复反馈悬浮球的上次显隐状态（命令入队，SDK 加载后在 init 之后回放）
applyLauncherVisibility()

app.mount('#app')
