<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Upload, Delete } from '@element-plus/icons-vue'
import {
  fetchCourseDetail,
  fetchChapters,
  fetchSections,
  publishCourse,
  uploadFile,
  uploadMaterial,
  deleteMaterial,
  initChunkUpload,
  uploadChunk,
  completeChunkUpload,
  type TeacherCourseDetail,
  type ChapterItem,
  type MaterialItem,
  type UploadFileResponse,
} from '@/api/teacher'
import { resolveCourseCoverUrl } from '@/utils/course'
import {
  DIRECT_UPLOAD_LIMIT_TEXT,
  TOTAL_UPLOAD_LIMIT_TEXT,
  buildChunkUploadInitPayload,
  getUploadSizeExceededMessage,
  resolveUploadMode,
} from '@/utils/uploadLimits'
import ChapterManager from './components/ChapterManager.vue'
import { archivePublishedCourseForEdit } from './courseEditHelper'

const route = useRoute()
const router = useRouter()

const courseId = computed(() => Number(route.params.courseId))
const course = ref<TeacherCourseDetail>()
const isPublishing = ref(false)
const isMaterialUploading = ref(false)
// 章节数据
const chapters = ref<ChapterItem[]>([])

// 配套资料
const materials = ref<MaterialItem[]>([])

const statusText = { draft: '草稿', archived: '已下架', published: '已发布' }

onMounted(async () => {
  try {
    const detail = await fetchCourseDetail(courseId.value)
    if (!await archivePublishedCourseForEdit(courseId.value, detail.status)) {
      await router.replace('/teacher/courses')
      return
    }
    if (detail.status === 'published') detail.status = 'archived'

    // 详情没有章节树时，按章节补齐小节与资源。
    if (detail.chapters?.length) {
      chapters.value = detail.chapters
    } else {
      const list = await fetchChapters(courseId.value)
      chapters.value = await Promise.all(list.map(async (chapter: ChapterItem & { id?: number }) => {
        const chapterId = chapter.chapter_id || chapter.id!
        const sections = await fetchSections(courseId.value, chapterId)
        return { ...chapter, chapter_id: chapterId, sections }
      }))
    }
    materials.value = detail.materials || []
    course.value = detail
  } catch {
    ElMessage.error('加载课程详情失败')
    await router.replace('/teacher/courses')
  }
})

async function handleMaterialUpload(options: { file: File }) {
  const file = options.file
  const validTypes = [
    'application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'text/csv',
    'application/vnd.ms-powerpoint', 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'text/markdown', 'text/plain', 'application/zip', 'application/x-zip-compressed',
  ]
  if (!validTypes.includes(file.type) && !file.name.endsWith('.md') && !file.name.endsWith('.csv')) {
    ElMessage.warning('仅支持 PDF、Word、PPT、Excel、Markdown、ZIP 等格式')
    return
  }

  const uploadMode = resolveUploadMode(file.size)
  if (uploadMode === 'blocked') {
    ElMessage.warning(getUploadSizeExceededMessage())
    return
  }

  isMaterialUploading.value = true
  try {
    const uploadResult = uploadMode === 'chunked'
      ? await handleMaterialChunkUpload(file)
      : await uploadFile(file)
    const result = await uploadMaterial(courseId.value, {
      name: file.name,
      file_url: uploadResult.file_url,
      file_size: uploadResult.file_size,
      file_type: getFileExtension(file.name),
    })
    materials.value.push(result)
    ElMessage.success('资料上传成功')
  } catch (error) {
    ElMessage.error('资料上传失败')
  } finally {
    isMaterialUploading.value = false
  }
}

function getFileExtension(fileName: string) {
  const extension = fileName.split('.').pop()?.trim().toLowerCase()
  return extension || undefined
}

async function handleMaterialChunkUpload(file: File): Promise<UploadFileResponse> {
  const requestedChunkSize = 10 * 1024 * 1024
  const initResult = await initChunkUpload(buildChunkUploadInitPayload(file, requestedChunkSize))
  const { upload_id: uploadId, chunk_size: chunkSize, total_chunks: totalChunks } = initResult
  let nextChunkIndex = 0

  async function uploadNextChunk() {
    while (nextChunkIndex < totalChunks) {
      const chunkIndex = nextChunkIndex++
      const start = chunkIndex * chunkSize
      const end = Math.min(start + chunkSize, file.size)
      await uploadChunk(uploadId, chunkIndex, file.slice(start, end))
    }
  }

  await Promise.all(
    Array.from({ length: Math.min(3, totalChunks) }, () => uploadNextChunk()),
  )

  return completeChunkUpload({
    upload_id: uploadId,
    file_name: file.name,
    total_chunks: totalChunks,
  })
}

async function handleDeleteMaterial(material: MaterialItem) {
  try {
    await deleteMaterial(courseId.value, material.material_id)
    materials.value = materials.value.filter(m => m.material_id !== material.material_id)
    ElMessage.success('资料已删除')
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

function formatFileSize(bytes: number) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

async function handlePublish() {
  if (!course.value || isPublishing.value) return
  const missing: string[] = []
  if (!course.value.title?.trim()) missing.push('课程标题')
  if (!course.value.summary?.trim()) missing.push('课程简介')
  if (!course.value.category_id) missing.push('课程分类')
  if (!chapters.value.length) missing.push('至少 1 个章节')
  const hasResources = chapters.value.some(chapter =>
    chapter.resources?.length || chapter.sections?.some(section => section.resources?.length)
  )
  if (!hasResources) missing.push('至少 1 个学习资源')
  if (missing.length) {
    ElMessage.warning(`以下内容缺失，无法发布：${missing.join('、')}`)
    return
  }

  isPublishing.value = true
  try {
    await publishCourse(courseId.value)
    ElMessage.success('课程发布成功')
    await router.replace('/teacher/courses')
  } catch {
    // 请求拦截器已展示发布失败原因。
    isPublishing.value = false
  }
}

function editInfo() {
  router.push(`/teacher/courses/${courseId.value}/edit`)
}

function handleBack() {
  router.push('/teacher/courses')
}

</script>

<template>
  <div class="course-content-page" v-loading="!course || isPublishing">
    <template v-if="course">
      <el-card shadow="never">
        <div class="overview">
          <img :src="resolveCourseCoverUrl(course.cover_url)" alt="课程封面" />
          <div class="summary">
            <h2>{{ course.title }} <el-tag>{{ statusText[course.status] }}</el-tag></h2>
            <p>{{ course.summary }}</p>
          </div>
          <div class="actions">
            <el-button @click="handleBack">返回列表</el-button>
            <el-button type="primary" plain @click="editInfo">编辑基本信息</el-button>
          </div>
        </div>
      </el-card>

      <el-card shadow="never" header="课程目录与学习资源">
        <ChapterManager :course-id="courseId" v-model:chapters="chapters" />
      </el-card>

      <el-card shadow="never" header="课程配套资料">
        <el-upload
          class="material-upload"
          :show-file-list="false"
          :http-request="handleMaterialUpload"
          :disabled="isMaterialUploading"
          accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.csv,.md,.txt,.zip"
        >
          <el-button type="primary" plain :icon="Upload" :loading="isMaterialUploading">上传资料</el-button>
        </el-upload>
        <div class="material-tip">
          上传课程大纲或全局参考资料（支持 PDF、PPT、Word、Excel、Markdown、ZIP 等），{{ DIRECT_UPLOAD_LIMIT_TEXT }} 以内普通上传，超过 {{ DIRECT_UPLOAD_LIMIT_TEXT }} 走分片，最大 {{ TOTAL_UPLOAD_LIMIT_TEXT }}，最多 10 个
        </div>

        <div v-if="materials.length > 0" class="material-list">
          <div v-for="material in materials" :key="material.material_id" class="material-item">
            <span class="material-name">{{ material.file_name }}</span>
            <span class="material-size">{{ formatFileSize(material.file_size) }}</span>
            <el-button text size="small" type="danger" :icon="Delete" @click="handleDeleteMaterial(material)">
              删除
            </el-button>
          </div>
        </div>
      </el-card>

      <div class="actions">
        <el-button @click="handleBack">返回列表</el-button>
        <el-button @click="editInfo">编辑基本信息</el-button>
        <el-button type="primary" :disabled="isMaterialUploading" :loading="isPublishing" @click="handlePublish">
          发布课程
        </el-button>
      </div>
    </template>
  </div>
</template>

<style lang="scss" scoped>
.course-content-page {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 20px;
  min-height: 160px;
}

.overview, .actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
}

.overview img {
  width: 144px;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  border-radius: $radius-sm;
}

.summary {
  flex: 1 1 240px;
  overflow-wrap: anywhere;

  h2 {
    margin: 0;
    font-size: 20px;
  }

  p {
    margin: 8px 0 0;
    color: $text-secondary;
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    overflow: hidden;
  }
}

.actions {
  justify-content: flex-end;
  gap: 12px;

  .el-button {
    margin: 0;
  }
}

.material-upload {
  margin-bottom: 8px;
}

.material-tip {
  font-size: $font-size-xs;
  color: $text-tertiary;
  margin-bottom: 12px;
}

.material-list {
  margin-top: 16px;
  border: 1px solid $border-color;
  border-radius: $radius-sm;
  overflow: hidden;

  .material-item {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    border-bottom: 1px solid $border-color-light;

    &:last-child {
      border-bottom: none;
    }

    .material-name {
      flex: 1;
      overflow-wrap: anywhere;
      color: $text-primary;
    }

    .material-size {
      font-size: $font-size-sm;
      color: $text-tertiary;
    }
  }
}

</style>
