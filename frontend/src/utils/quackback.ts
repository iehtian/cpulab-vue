// Quackback 反馈悬浮球显隐状态的持久化与应用。
// index.html 的内联 stub 会先入队 init，SDK 加载后按队列顺序回放命令，
// 因此启动时调用 hideLauncher 一定发生在启动器创建之后，无竞态。
// window.Quackback 的类型声明见 stores/user.ts。

const STORAGE_KEY = 'quackback-launcher-hidden'

export function isLauncherHidden(): boolean {
  return localStorage.getItem(STORAGE_KEY) === '1'
}

export function setLauncherHidden(hidden: boolean) {
  if (hidden) {
    localStorage.setItem(STORAGE_KEY, '1')
  } else {
    localStorage.removeItem(STORAGE_KEY)
  }
  window.Quackback?.(hidden ? 'hideLauncher' : 'showLauncher')
}

/** 应用启动时恢复上次的隐藏状态 */
export function applyLauncherVisibility() {
  if (isLauncherHidden()) {
    window.Quackback?.('hideLauncher')
  }
}
