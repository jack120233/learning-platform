<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { fetchHomepageCourses, type HomeCourseItem } from '@/api/course'
import BannerCarousel from './components/BannerCarousel.vue'
import CourseListSection from './components/CourseListSection.vue'

const courses = ref<HomeCourseItem[]>([])
const loading = ref(true)
const error = ref(false)

// 首页只请求一屏推荐，完整检索由课程页处理。
async function loadCourses() {
  loading.value = true
  error.value = false
  try {
    courses.value = await fetchHomepageCourses({ limit: 8 })
  } catch {
    error.value = true
  } finally {
    loading.value = false
  }
}

onMounted(loadCourses)
</script>

<template>
  <div class="home-page">
    <BannerCarousel />
    <section aria-labelledby="featured">
      <div class="section-heading">
        <div>
          <h2 id="featured">精选推荐</h2>
          <p>从学员喜爱的课程中，找到下一项想学的技能。</p>
        </div>
        <router-link to="/courses">查看全部课程 →</router-link>
      </div>
      <CourseListSection :courses="courses" :loading="loading" :error="error" @retry="loadCourses" />
    </section>
  </div>
</template>

<style scoped>
.home-page {
  max-width: 1320px;
  margin: auto;
  padding: clamp(14px, 3vw, 32px) clamp(14px, 3vw, 32px) 56px;
}
.section-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin: 36px 0 20px;
}
h2 { margin: 0; color: #183057; font-size: clamp(23px, 3vw, 28px); }
p { margin: 6px 0 0; color: #546783; font-size: 14px; }
a { flex: none; color: #185ccd; font-weight: 600; font-size: 14px; }
a:hover { text-decoration: underline; }
@media (max-width: 540px) {
  .section-heading { align-items: start; position: relative; margin-top: 24px; }
  a { position: absolute; right: 0; top: 6px; }
}
</style>
