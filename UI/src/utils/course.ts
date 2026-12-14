import defaultCourseCover from '@/assets/course-cover-default.svg'
import { normalizeUploadUrl } from '@/utils/url'

export const DEFAULT_COURSE_COVER = defaultCourseCover

export function resolveCourseCoverUrl(coverUrl?: string | null) {
  return normalizeUploadUrl(coverUrl?.trim()) || DEFAULT_COURSE_COVER
}
