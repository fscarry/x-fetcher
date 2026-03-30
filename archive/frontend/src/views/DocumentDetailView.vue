<template>
  <div class="document-detail">
    <div v-if="loading" class="loading">加载中...</div>

    <div v-else-if="error" class="error">
      {{ error }}
      <router-link to="/library">返回文档库</router-link>
    </div>

    <div v-else-if="document" class="document-content">
      <div class="header">
        <router-link to="/library" class="back-link">← 返回</router-link>

        <div class="meta">
          <span class="platform" :class="document.platform">
            {{ document.platform }}
          </span>
          <span v-if="document.embedding" class="vector-badge">已向量化</span>
        </div>

        <h1>{{ document.title || '无标题' }}</h1>

        <div class="author-info">
          <span class="author">@{{ document.username || document.author }}</span>
          <span class="date">{{ formatDate(document.post_created_at) }}</span>
        </div>
      </div>

      <div class="stats-bar">
        <span>👍 {{ document.likes || 0 }}</span>
        <span>🔄 {{ document.retweets || 0 }}</span>
        <span v-if="document.views">👁️ {{ formatNumber(document.views) }}</span>
        <span v-if="document.bookmarks">🔖 {{ document.bookmarks }}</span>
      </div>

      <div class="content">
        <pre>{{ document.content }}</pre>
      </div>

      <div v-if="document.media_urls?.length > 0" class="media">
        <h3>媒体文件 ({{ document.media_urls.length }})</h3>
        <div class="media-grid">
          <div
            v-for="(url, index) in document.media_urls"
            :key="index"
            class="media-item"
          >
            <img v-if="isImage(url)" :src="url" @click="openImage(url)" />
            <a v-else :href="url" target="_blank" class="media-link">
              媒体 {{ index + 1 }}
            </a>
          </div>
        </div>
      </div>

      <div class="actions">
        <a :href="document.url" target="_blank" class="btn-primary">
          查看原文
        </a>

        <button v-if="document.storage_paths?.length" @click="downloadFiles" class="btn-secondary">
          下载文件 ({{ document.storage_paths.length }})
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { fetchDocumentById } from '../supabase'

const route = useRoute()
const loading = ref(true)
const error = ref(null)
const document = ref(null)

onMounted(async () => {
  const { id } = route.params

  const { data, error: fetchError } = await fetchDocumentById(id)

  if (fetchError) {
    error.value = fetchError.message
  } else {
    document.value = data
  }

  loading.value = false
})

function formatDate(date) {
  if (!date) return '未知时间'
  return new Date(date).toLocaleString('zh-CN')
}

function formatNumber(num) {
  if (!num) return '0'
  if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M'
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K'
  return num.toString()
}

function isImage(url) {
  return /\.(jpg|jpeg|png|gif|webp)$/i.test(url)
}

function openImage(url) {
  window.open(url, '_blank')
}

async function downloadFiles() {
  alert('文件下载功能需要集成 Supabase Storage 签名 URL')
}
</script>

<style scoped>
.document-detail {
  max-width: 800px;
}

.loading,
.error {
  text-align: center;
  padding: 3rem;
  color: #666;
}

.error {
  color: #dc3545;
}

.document-content {
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.header {
  padding: 2rem;
  border-bottom: 1px solid #e9ecef;
}

.back-link {
  display: inline-block;
  margin-bottom: 1rem;
  color: #666;
  text-decoration: none;
}

.meta {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.platform {
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
  font-weight: 500;
  text-transform: uppercase;
}

.platform.x {
  background: #1da1f2;
  color: #fff;
}

.platform.reddit {
  background: #ff4500;
  color: #fff;
}

.vector-badge {
  padding: 0.25rem 0.5rem;
  background: #6c757d;
  color: #fff;
  border-radius: 4px;
  font-size: 0.8rem;
}

h1 {
  font-size: 1.5rem;
  margin-bottom: 0.5rem;
  color: #333;
  line-height: 1.4;
}

.author-info {
  color: #666;
  font-size: 0.9rem;
}

.author-info .author {
  margin-right: 1rem;
}

.stats-bar {
  display: flex;
  gap: 2rem;
  padding: 1rem 2rem;
  background: #f8f9fa;
  border-bottom: 1px solid #e9ecef;
  color: #666;
}

.content {
  padding: 2rem;
}

.content pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: inherit;
  line-height: 1.8;
  color: #333;
  margin: 0;
}

.media {
  padding: 2rem;
  border-top: 1px solid #e9ecef;
}

.media h3 {
  margin-bottom: 1rem;
  color: #333;
}

.media-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 1rem;
}

.media-item img {
  width: 100%;
  height: 200px;
  object-fit: cover;
  border-radius: 4px;
  cursor: pointer;
}

.media-link {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 200px;
  background: #f8f9fa;
  border-radius: 4px;
  color: #007bff;
  text-decoration: none;
}

.actions {
  display: flex;
  gap: 1rem;
  padding: 2rem;
  border-top: 1px solid #e9ecef;
}

.btn-primary,
.btn-secondary {
  padding: 0.75rem 1.5rem;
  border-radius: 4px;
  text-decoration: none;
  cursor: pointer;
}

.btn-primary {
  background: #007bff;
  color: #fff;
}

.btn-secondary {
  background: #6c757d;
  color: #fff;
  border: none;
}
</style>