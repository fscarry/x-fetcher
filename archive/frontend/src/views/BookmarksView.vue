<template>
  <div class="bookmarks-view">
    <h1>🔖 Twitter 书签</h1>

    <div class="actions">
      <button @click="syncBookmarks" :disabled="syncing" class="btn-sync">
        {{ syncing ? '同步中...' : '同步书签' }}
      </button>

      <button
        @click="fetchUnprocessed"
        :disabled="fetching"
        class="btn-fetch"
      >
        {{ fetching ? '抓取中...' : '抓取未处理' }}
      </button>
    </div>

    <div v-if="message" class="message" :class="messageType">
      {{ message }}
    </div>

    <div class="filters">
      <select v-model="filter" @change="loadBookmarks">
        <option value="all">全部书签</option>
        <option value="unprocessed">未处理</option>
        <option value="processed">已处理</option>
      </select>

      <button @click="loadBookmarks" class="btn-refresh">
        🔄 刷新
      </button>
    </div>

    <div v-if="loading" class="loading">加载中...</div>

    <div v-else-if="bookmarks.length === 0" class="empty">
      暂无书签，点击"同步书签"获取
    </div>

    <div v-else class="bookmarks-list">
      <div
        v-for="bookmark in bookmarks"
        :key="bookmark.id"
        class="bookmark-item"
        :class="{ processed: bookmark.is_processed }"
      >
        <div class="bookmark-header">
          <span class="author">@{{ bookmark.username || bookmark.author }}</span>
          <span v-if="bookmark.is_processed" class="status-badge processed">
            ✓ 已处理
          </span>
          <span v-else class="status-badge pending">
            ⏳ 待处理
          </span>
        </div>

        <p class="preview">{{ bookmark.text_preview }}</p>

        <div class="bookmark-footer">
          <a :href="bookmark.url" target="_blank" class="link">
            查看原文 →
          </a>

          <span class="date">{{ formatDate(bookmark.bookmark_time) }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { getAccessToken, supabase } from '../supabase'

const loading = ref(false)
const syncing = ref(false)
const fetching = ref(false)
const bookmarks = ref([])
const filter = ref('all')
const message = ref('')
const messageType = ref('')

onMounted(() => {
  loadBookmarks()
})

async function loadBookmarks() {
  loading.value = true

  try {
    let query = supabase
      .from('bookmarks')
      .select('*')
      .order('fetched_at', { ascending: false })
      .limit(100)

    if (filter.value === 'processed') {
      query = query.eq('is_processed', true)
    } else if (filter.value === 'unprocessed') {
      query = query.eq('is_processed', false)
    }

    const { data, error } = await query

    if (!error) {
      bookmarks.value = data || []
    }
  } catch (err) {
    console.error('加载书签失败:', err)
  }

  loading.value = false
}

async function syncBookmarks() {
  syncing.value = true
  message.value = ''

  try {
    const token = await getAccessToken()

    const response = await axios.post('/api/v1/bookmarks/sync', {
      max_pages: 10,
      incremental: true,
      auto_fetch: false
    }, {
      headers: { 'Authorization': `Bearer ${token}` }
    })

    message.value = `任务已创建: ${response.data.job_id}`
    messageType.value = 'success'

    // 轮询任务状态
    pollJobStatus(response.data.job_id)
  } catch (err) {
    message.value = err.response?.data?.detail || '同步失败'
    messageType.value = 'error'
  }

  syncing.value = false
}

async function fetchUnprocessed() {
  fetching.value = true
  message.value = ''

  try {
    const token = await getAccessToken()

    const response = await axios.post('/api/v1/bookmarks/fetch-unprocessed', {
      limit: 50
    }, {
      headers: { 'Authorization': `Bearer ${token}` }
    })

    message.value = `开始抓取未处理书签: ${response.data.job_id}`
    messageType.value = 'success'

    pollJobStatus(response.data.job_id)
  } catch (err) {
    message.value = err.response?.data?.detail || '抓取失败'
    messageType.value = 'error'
  }

  fetching.value = false
}

async function pollJobStatus(jobId) {
  // 轮询任务状态 (简化版)
  const checkStatus = async () => {
    try {
      const token = await getAccessToken()
      const response = await axios.get(`/api/v1/fetch/jobs/${jobId}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })

      if (response.data.status === 'completed') {
        message.value = '任务完成！'
        loadBookmarks()
      } else {
        setTimeout(checkStatus, 2000)
      }
    } catch (err) {
      console.error('查询任务失败:', err)
    }
  }

  checkStatus()
}

function formatDate(date) {
  if (!date) return ''
  return new Date(date).toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.bookmarks-view {
  max-width: 900px;
}

h1 {
  margin-bottom: 1.5rem;
  color: #333;
}

.actions {
  display: flex;
  gap: 1rem;
  margin-bottom: 1rem;
}

.btn-sync,
.btn-fetch {
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 4px;
  font-size: 1rem;
  cursor: pointer;
}

.btn-sync {
  background: #007bff;
  color: #fff;
}

.btn-fetch {
  background: #28a745;
  color: #fff;
}

.btn-sync:hover:not(:disabled),
.btn-fetch:hover:not(:disabled) {
  opacity: 0.9;
}

.message {
  padding: 1rem;
  border-radius: 4px;
  margin-bottom: 1rem;
}

.message.success {
  background: #d4edda;
  color: #155724;
}

.message.error {
  background: #f8d7da;
  color: #721c24;
}

.filters {
  display: flex;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.filters select {
  padding: 0.5rem;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.loading,
.empty {
  text-align: center;
  padding: 3rem;
  color: #666;
}

.bookmarks-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.bookmark-item {
  background: #fff;
  padding: 1.5rem;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.bookmark-item.processed {
  opacity: 0.7;
}

.bookmark-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.75rem;
}

.author {
  font-weight: 500;
  color: #333;
}

.status-badge {
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
}

.status-badge.processed {
  background: #d4edda;
  color: #155724;
}

.status-badge.pending {
  background: #fff3cd;
  color: #856404;
}

.preview {
  color: #333;
  line-height: 1.5;
  margin-bottom: 0.75rem;
}

.bookmark-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.link {
  color: #007bff;
  text-decoration: none;
}

.date {
  color: #999;
  font-size: 0.85rem;
}
</style>