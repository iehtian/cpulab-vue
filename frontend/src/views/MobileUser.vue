<template>
  <div class="user-page">
    <!-- 已登录 -->
    <template v-if="userStore.loggedIn">
      <van-cell-group
        inset
        class="user-card"
      >
        <van-cell
          title="用户名"
          :value="displayName"
        />
        <van-cell
          title="前去旧版"
          is-link
          @click="goOldVersion"
        />
        <van-cell
          title="反馈平台"
          is-link
          @click="goFeedbackPlatform"
        />
        <van-cell
          center
          title="显示反馈悬浮球"
        >
          <template #right-icon>
            <van-switch v-model="launcherVisible" />
          </template>
        </van-cell>
      </van-cell-group>
      <div class="btn-zone">
        <van-button
          round
          block
          type="danger"
          @click="userStore.logout()"
        >
          退出登录
        </van-button>
      </div>
    </template>

    <!-- 未登录：单表单，登录/注册模式切换 -->
    <div
      v-else
      class="form-card"
    >
      <van-form @submit="onSubmit">
        <van-cell-group inset>
          <van-field
            v-for="name in cfg.fields"
            :key="name"
            v-model="form[name]"
            :name="name"
            v-bind="FIELDS[name]"
          />
        </van-cell-group>
        <div class="btn-zone">
          <van-button
            round
            block
            type="primary"
            native-type="submit"
          >
            {{ cfg.submit }}
          </van-button>
          <van-button
            round
            block
            type="primary"
            :disabled="counting"
            v-if="mode === 'forgot'"
            @click="sendCode(form.username)"
          >
            {{ counting ? `${seconds}s 后重发` : '发送验证码' }}
          </van-button>
        </div>
      </van-form>
      <div class="switch-links">
        <template
          v-for="value in switchlinks"
          :key="value.text"
        >
          <div
            v-if="!value.hidden()"
            class="switch-link"
            @click="value.change"
          >
            {{ value.text }}
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, reactive } from 'vue'
import { showFailToast, showSuccessToast } from 'vant'
import { useUserStore } from '@/stores/user.ts'
import { isLauncherHidden, setLauncherHidden } from '@/utils/quackback.ts'
import type { FieldRule, FieldType } from 'vant'
import { sendResetCode } from '@/api/oauth'
const userStore = useUserStore()
interface FieldConfig {
  label: string
  placeholder?: string
  type?: FieldType
  rules: FieldRule[]
}
// 反馈悬浮球显隐开关（持久化到 localStorage，并通知 Quackback SDK）
const launcherVisible = ref(!isLauncherHidden())
watch(launcherVisible, (visible) => setLauncherHidden(!visible))

const isRegister = ref(false)
const username = ref('')
const password = ref('')
const email = ref('')

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
type Mode = 'login' | 'register' | 'forgot'
const mode = ref<Mode>('login')
const form = reactive({ username: '', password: '', email: '', code: '' })
const FIELDS = {
  username: {
    label: '用户名',
    placeholder: '请输入用户名',
    rules: [{ required: true, message: '请填写用户名' }],
  },
  password: {
    label: '密码',
    type: 'password',
    placeholder: '请输入密码',
    rules: [{ required: true, message: '请填写密码' }],
  },
  email: {
    label: '邮箱',
    placeholder: '请输入邮箱',
    rules: [
      { required: true, message: '请填写邮箱' },
      { pattern: emailPattern, message: '邮箱格式不正确' },
    ],
  },
  code: {
    label: '验证码',
    placeholder: '请输入验证码',
    rules: [{ required: true, message: '请填写验证码' }],
  },
} satisfies Record<string, FieldConfig>

const MODES: Record<
  Mode,
  {
    fields: (keyof typeof FIELDS)[]
    submit: string
  }
> = {
  login: { fields: ['username', 'password'], submit: '登录' },
  register: { fields: ['username', 'password', 'email'], submit: '注册并登录' },
  forgot: { fields: ['username', 'code', 'password'], submit: '重置密码并登录' },
}
const cfg = computed(() => MODES[mode.value])

const switchlinks = [
  {
    text: '登录',
    change: () => {
      mode.value = 'login'
    },
    hidden: () => {
      return mode.value === 'login'
    },
  },
  {
    text: '注册',
    change: () => {
      mode.value = 'register'
    },
    hidden: () => {
      return mode.value === 'register'
    },
  },
  {
    text: '忘记密码',
    change: () => {
      mode.value = 'forgot'
    },
    hidden: () => {
      return mode.value === 'forgot'
    },
  },
]
const displayName = computed(() => {
  const info = userStore.userName
  return info || '未知用户'
})

function toggleMode() {
  isRegister.value = !isRegister.value
}
const counting = ref(false)
const seconds = ref(60)
let timer: number | undefined

function startCountdown() {
  counting.value = true
  seconds.value = 60
  timer = window.setInterval(() => {
    seconds.value -= 1
    if (seconds.value <= 0) {
      clearInterval(timer)
      counting.value = false
    }
  }, 1000)
}

async function sendCode(username: string) {
  if (username === '') {
    showFailToast('请填写用户名')
    return
  }
  try {
    await sendResetCode(username)
  } catch (error) {
    showFailToast('发送验证码失败，请稍后重试')
    return
  }
  showSuccessToast('验证码已发送')
  startCountdown()
}

const goOldVersion = () => {
  window.location.href = 'https://old.cpulab.cn/'
}

const goFeedbackPlatform = () => {
  window.open('https://feedback.cpulab.cn', '_blank')
}

async function onSubmit() {
  try {
    if (isRegister.value) {
      await userStore.register(username.value, email.value, '', password.value)
      showSuccessToast('注册成功')
    } else {
      await userStore.login(username.value, password.value)
      showSuccessToast('登录成功')
    }
  } catch (error) {
    console.error(isRegister.value ? '注册失败:' : '登录失败:', error)
    showFailToast(isRegister.value ? '注册失败，请稍后重试' : '登录失败，请检查用户名或密码')
  }
}
</script>

<style scoped>
.user-page {
  min-height: 100vh;
  background: #f7f8fa;
}

.btn-zone {
  margin: 24px 16px 0;
  display: flex;
  gap: 12px;
}

.btn-zone .van-button {
  flex: 1;
}

.switch-links {
  margin-top: 16px;
  display: flex;
  justify-content: center;
  gap: 24px;
}

.switch-link {
  color: #1989fa;
  font-size: 14px;
}
</style>
