const prefix = import.meta.env.BASE_URL === '/' ? '' : import.meta.env.BASE_URL

export const STORAGE_KEYS = {
  accessToken: prefix + 'access_token',
  refreshToken: prefix + 'refresh_token',
  userInfo: prefix + 'user_info',
  permissionCodes: prefix + 'permission_codes',
  rememberedLoginId: prefix + 'edu_remember_login_id',
  learningSessionRetryQueue: prefix + 'learning_session_retry_queue',
} as const
