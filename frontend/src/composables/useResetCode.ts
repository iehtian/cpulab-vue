import { onUnmounted, ref } from 'vue'
import { showFailToast, showSuccessToast } from 'vant'
import { sendResetCode } from '@/api/oauth'

export function useResetCode() {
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

  onUnmounted(() => clearInterval(timer))

  return { counting, seconds, sendCode }
}
