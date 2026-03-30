<template>
  <div class="fetch-view">
    <h1>🔗 抓取 URL</h1>

    <div class="fetch-card">
      <div class="form-group">
        <label>帖子 URL</label>
        <input
          v-model="url"
          type="url"
          placeholder="https://x.com/username/status/1234567890"
          :disabled="loading"
        />
      </div>

      <div class="options">
        <label class="checkbox">
          <input v-model="options.downloadImages" type="checkbox" />
          下载图片
        </label>

        <label class="checkbox">
          <input v-model="options.generateMarkdown" type="checkbox" />
          生成 Markdown
        </label>

        <label class="checkbox">
          <input v-model="options.vectorize" type="checkbox" />
          向量化 (用于语义搜索)
        </label>
      </div>

      <button
        @click="handleFetch"
        :disabled="!url || loading"
        class="btn-primary"
      >
        {{ loading ? '抓取中...' : '开始抓取' }}
      </button>

      <div v-if="error" class="error">
        {{ error }}
      </div>

      <div v-if="result" class="result">
        <div class="result-header">
          <span class="success-badge">✓ 抓取成功</span>
          <span v-if="result.vectorized" class="vector-badge">已向量化</span>
        </div>

        <h3>{{ result.title || result.content_preview?.substring(0, 100) }}</h3>

        <p class="meta">
          平台: {{ result.platform }} |
          作者: {{ result.author }} |
          ID: {{ result.post_id }}
        </p>

        <p class="preview">{{ result.content_preview }}</p>

        <router-link
          v-if="result.document_id"
          :to="`/document/${result.document_id}`"
          class="btn-view"
        >
          查看详情
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import axios from 'axios'
import { getAccessToken } from '../supabase'

const url = ref('')
const loading = ref(false)
const error = ref(null)
const result = ref(null)

const options = ref({
  downloadImages: true,
  generateMarkdown: true,
  vectorize: true
})

async function handleFetch() {
  loading.value = true
  error.value = null
  result.value = null

  try {
    const token = await getAccessToken()

    const response = await axios.post('/api/v1/fetch', {
      url: url.value,
      download_images: options.value.downloadImages,
      generate_markdown: options.value.generateMarkdown,
      vectorize: options.value.vectorize
    }, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })

    result.value = response.data
  } catch (err) {
    error.value = err.response?.data?.detail || err.message || '抓取失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.fetch-view {
  max-width: 800px;
}

h1 {
  margin-bottom: 1.5rem;
  color: #333;
}

.fetch-card {
  background: #fff;
  padding: 2rem;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.form-group {
  margin-bottom: 1.5rem;
}

label {
  display: block;
  margin-bottom: 0.5rem;
  color: #666;
}

input[type="url"] {
  width: 100%;
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 1rem;
}

.options {
  display: flex;
  gap: 1.5rem;
  margin-bottom: 1.5rem;
}

.checkbox {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  color: #666;
}

.btn-primary {
  width: 100%;
  padding: 0.75rem;
  background: #007bff;
  color: #fff;
  border: none;
  border-radius: 4px;
  font-size: 1rem;
  cursor: pointer;
}

.btn-primary:hover:not(:disabled) {
  background: #0056b3;
}

.btn-primary:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.error {
  margin-top: 1rem;
  padding: 1rem;
  background: #f8d7da;
  color: #721c24;
  border-radius: 4px;
}

.result {
  margin-top: 1.5rem;
  padding: 1.5rem;
  background: #f8f9fa;
  border-radius: 4px;
}

.result-header {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.success-badge {
  padding: 0.25rem 0.5rem;
  background: #28a745;
  color: #fff;
  border-radius: 4px;
  font-size: 0.85rem;
}

.vector-badge {
  padding: 0.25rem 0.5rem;
  background: #6c757d;
  color: #fff;
  border-radius: 4px;
  font-size: 0.85rem;
}

.result h3 {
  margin-bottom: 0.5rem;
  color: #333;
}

.meta {
  color: #666;
  font-size: 0.9rem;
  margin-bottom: 1rem;
}

.preview {
  color: #333;
  line-height: 1.6;
  margin-bottom: 1rem;
}

.btn-view {
  display: inline-block;
  padding: 0.5rem 1rem;
  background: #007bff;
  color: #fff;
  text-decoration: none;
  border-radius: 4px;
}
</style>