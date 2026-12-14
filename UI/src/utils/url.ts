// 仅在访问文件时补部署前缀，提交表单时保留后端返回的 /uploads/...。
const basePath = import.meta.env.BASE_URL.slice(0, -1)
const UPLOAD_PATH_PREFIX = '/uploads/'

export function normalizeUploadUrl(value: string): string
export function normalizeUploadUrl(value: null | undefined): ''
export function normalizeUploadUrl(value: string | null | undefined): string
export function normalizeUploadUrl(value: string | null | undefined): string {
  if (!value) return ''
  if (value.startsWith(UPLOAD_PATH_PREFIX)) return basePath + value

  // 历史数据中的绝对上传地址也需要走当前站点的代理。
  try {
    const url = new URL(value)
    if ((url.protocol === 'http:' || url.protocol === 'https:') && url.pathname.startsWith(UPLOAD_PATH_PREFIX)) {
      return `${basePath}${url.pathname}${url.search}${url.hash}`
    }
  } catch {
    // not a parseable absolute URL, return as-is
  }
  return value
}
