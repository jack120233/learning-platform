import { ElMessage, ElMessageBox } from 'element-plus'
import { archiveCourse, type CourseStatus } from '@/api/teacher'

// 列表和直接访问编辑页共用下架确认，取消或下架失败时阻止编辑。
export async function archivePublishedCourseForEdit(courseId: number, status: CourseStatus) {
  if (status !== 'published') return true

  try {
    await ElMessageBox.confirm(
      '已发布课程不能直接编辑，请先下架后再编辑。',
      '提示',
      {
        confirmButtonText: '下架',
        cancelButtonText: '取消',
        type: 'warning',
        closeOnClickModal: false,
      }
    )
    await archiveCourse(courseId, { archive_reason: '编辑前下架' })
    ElMessage.success('课程已下架，可以继续编辑')
    return true
  } catch {
    return false
  }
}
