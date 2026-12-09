import service from '@/utils/request'

export interface OAuthClient {
  clientName: string
}

export async function getOAuthClientInfo(clientId: string): Promise<OAuthClient> {
  const response = await service.get('/api/oauth/client_info', {
    params: { client_id: clientId },
  })
  return { clientName: response.data.client_name }
}

/** 后端不直接 302（避免 axios 跟随跨域重定向），返回回调地址由前端整页跳转 */
export async function authorizeOAuthClient(params: {
  clientId: string
  redirectUri: string
  state: string
}): Promise<string> {
  const response = await service.get('/api/oauth/authorize', {
    params: {
      client_id: params.clientId,
      redirect_uri: params.redirectUri,
      state: params.state,
    },
  })
  return response.data.redirect
}

export async function sendResetCode(username: string) {
  const response = await service.post('/api/send_reset_code', {
    user_name: username,
  })
  return response.data.message
}

export async function resetPassword(username: string, code: string, password: string) {
  const response = await service.post('/api/reset_password', {
    user_name: username,
    verify_code: code,
    new_password: password,
  })
  return response.data.message
}

export async function updatePassword(password: string, code: string) {
  const response = await service.post('/api/update_profile', {
    new_password: password,
    verify_code: code,
  })
  return response.data.message
}

export async function updateEmail(email: string, code: string) {
  const response = await service.post('/api/update_profile', {
    new_email: email,
    verify_code: code,
  })
  return response.data.message
}
