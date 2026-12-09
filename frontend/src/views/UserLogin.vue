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
          title="修改邮箱"
          is-link
          @click="onShowUpdateEmail"
        />
        <van-cell
          title="修改密码"
          is-link
          @click="onShowUpdatePassword"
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
      <van-dialog
        show-cancel-button
        v-model:show="showUpdateemail"
        @confirm="onUpdateEmail"
        required
      >
        <van-field
          v-model="newEmail"
          label="新邮箱"
          placeholder="请输入新邮箱"
          :rules="[{ pattern: emailPattern, message: '请输入正确的邮箱地址' }]"
          required
          autosize
          clearable
        >
        </van-field>
        <van-field
          v-model="code"
          label="验证码"
          required
          placeholder="请输入验证码"
        >
          <template #button>
            <van-button
              size="small"
              type="primary"
              :disabled="counting"
              @click="sendCode(userStore.userName)"
              >{{ counting ? `${seconds}s 后重发` : '发送验证码' }}</van-button
            ></template
          >
        </van-field>
      </van-dialog>
      <van-dialog
        show-cancel-button
        v-model:show="showUpdatePassword"
        @confirm="onUpdatePassword"
      >
        <van-field
          v-model="newEmail"
          label="新邮箱"
          placeholder="请输入新邮箱"
          required
        >
        </van-field>
        <van-field
          v-model="code"
          label="验证码"
          required
          placeholder="请输入验证码"
        >
          <template #button>
            <van-button
              size="small"
              type="primary"
              :disabled="counting"
              @click="sendCode(userStore.userName)"
              >{{ counting ? `${seconds}s 后重发` : '发送验证码' }}</van-button
            ></template
          >
        </van-field>
      </van-dialog>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, reactive } from 'vue'
import { showFailToast, showSuccessToast } from 'vant'
import { useUserStore } from '@/stores/user.ts'
import { isLauncherHidden, setLauncherHidden } from '@/utils/quackback.ts'
import { updatePassword, updateEmail } from '@/api/oauth'
import { useResetCode } from '@/composables/useResetCode'
const userStore = useUserStore()
// 反馈悬浮球显隐开关（持久化到 localStorage，并通知 Quackback SDK）
const launcherVisible = ref(!isLauncherHidden())
watch(launcherVisible, (visible) => setLauncherHidden(!visible))
const showUpdateemail = ref(false)
const newEmail = ref('')

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const code = ref('')
const showUpdatePassword = ref(false)
const newPassword = ref('')

const onShowUpdateEmail = () => {
  showUpdateemail.value = true
  newEmail.value = ''
  code.value = ''
}

const displayName = computed(() => {
  const info = userStore.userName
  return info || '未知用户'
})

const { counting, seconds, sendCode } = useResetCode()

const onShowUpdatePassword = () => {
  showUpdatePassword.value = true
  newPassword.value = ''
  code.value = ''
}

const goOldVersion = () => {
  window.location.href = 'https://old.cpulab.cn/'
}

const goFeedbackPlatform = () => {
  window.open('https://feedback.cpulab.cn', '_blank')
}

async function onUpdatePassword(newPassword: string, code: string) {
  try {
    await updatePassword(code, newPassword)
    showSuccessToast('更新成功')
    showUpdatePassword.value = false
  } catch (error) {
    showFailToast('更新失败，请稍后重试')
  }
}

async function onUpdateEmail(newEmail: string, code: string) {
  try {
    await updatePassword(code, newEmail)
    showSuccessToast('更新成功')
    showUpdateemail.value = false
  } catch (error) {
    showFailToast('更新失败，请稍后重试')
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
