<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { searchCourses, type CourseSearchItem } from '@/api/course'
import { useCategoryStore } from '@/store/category'
import SearchFilterBar from '@/views/home/components/SearchFilterBar.vue'
import CourseListSection from '@/views/home/components/CourseListSection.vue'
import PaginationBar from '@/views/home/components/PaginationBar.vue'

const route = useRoute()
const router = useRouter()
const keyword = computed(() => typeof route.query.keyword === 'string' ? route.query.keyword.trim() : '')
const input = ref('')
const courses = ref<CourseSearchItem[]>([])
const total = ref(0)
const loading = ref(true)
const error = ref(false)
void useCategoryStore().loadCategories()

function submitSearch() {
  input.value = input.value.trim()
  router.push({ query: { ...route.query, keyword: input.value || undefined, page: 1 } })
}

// 快速切换筛选条件时，旧请求不能覆盖当前网址对应的结果。
async function loadCourses() {
  const query = route.query
  input.value = keyword.value
  loading.value = true
  error.value = false
  try {
    const result = await searchCourses({
      keyword: keyword.value || undefined,
      category_id: Number(query.category_id) || undefined,
      sort_by: query.sort_by === 'popular' ? 'student_count' : 'published_at',
      page: Number(query.page) || 1,
      page_size: Math.min(Number(query.page_size) || 20, 50),
    })
    if (query !== route.query) return
    courses.value = result.items
    total.value = result.total
  } catch {
    if (query === route.query) error.value = true
  } finally {
    if (query === route.query) loading.value = false
  }
}

watch(() => route.query, loadCourses, { immediate: true })
</script>

<template>
  <div class="catalog">
    <div class="heading">
      <h1>全部课程</h1>
      <form role="search" @submit.prevent="submitSearch">
        <el-input v-model="input" size="large" clearable aria-label="课程关键词"
          placeholder="搜索课程、讲师或技能" @clear="submitSearch">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button type="primary" size="large" native-type="submit">搜索</el-button>
      </form>
    </div>
    <SearchFilterBar />
    <p v-if="!loading && !error" role="status">
      <strong v-if="keyword">“{{ keyword }}”</strong> 共 {{ total }} 门课程
    </p>
    <CourseListSection :courses="courses" :loading="loading" :error="error" @retry="loadCourses" />
    <PaginationBar v-if="!loading && !error" :total="total" />
  </div>
</template>

<style scoped>
.catalog {
  max-width: 1320px;
  margin: auto;
  padding: clamp(14px, 3vw, 32px) clamp(14px, 3vw, 32px) 56px;
  --el-color-primary: #185ccd;
}
.heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  margin: 8px 0 26px;
}
h1 { flex: none; color: #183057; margin: 0; font-size: 30px; }
form {
  display: flex;
  width: min(100%, 620px);
  background: white;
  border: 2px solid #185ccd;
  border-radius: 14px;
  padding: 4px;
  box-shadow: 0 8px 22px #184caa14;
}
form:focus-within { outline: 3px solid #b7dafe; }
form :deep(.el-input__wrapper) { box-shadow: none; font-size: 16px; }
form button { border-radius: 9px; padding-inline: 26px; }
p { color: #536783; margin: 0 0 18px; overflow-wrap: anywhere; }
strong { color: #183057; }
@media (max-width: 700px) {
  .heading { flex-direction: column; align-items: start; }
}
</style>
