<template>
  <div class="batch-view">
    <h1>📦 批量抓取</h1>

    <div class="batch-card">
      <div class="form-group">
        <label>粘贴 URL 列表 (每行一个)</label>
        <textarea
          v-model="urlsText"
          rows="10"
          placeholder="https://x.com/user/status/123456...&#10;https://reddit.com/r/...&#10;..."
          :disabled="loading"
        />
        <p class="hint">已识别 {{ urlCount }} 个有效 URL</p>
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
          向量化
        </label>
      </div>

      <button
        @click="startBatch"
        :disabled="urlCount === 0 || loading"
        class="btn-primary"
      >
        {{ loading ? '启动中...' : '开始批量抓取' }}
      </button>

      <div v-if="error" class="error">{{ error }}</div>

      <div v-if="jobId" class="job-info">
        <h3>✅ 任务已创建</h3>
        <p>任务 ID: {{ jobId }}</p>
        <p class="hint">任务正在后台运行，您可以在书签页面查看进度</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import axios from 'axios'
import { getAccessToken } from '../supabase'

const urlsText = ref('')
const loading = ref(false)
const error = ref(null)
const jobId = ref(null)

const options = ref({
  downloadImages: true,
  generateMarkdown: true,
  vectorize: true
})

const urlCount = computed(() => {
  return urlsText.value
    .split('\n')
    .map(u => u.trim())
    .filter(u => u && (u.includes('x.com') || u.includes('twitter.com') || u.includes('reddit.com')))
    .length
})

async function startBatch() {
  const urls = urlsText.value
    .split('\n')
    .map(u => u.trim())
    .filter(u => u && (u.includes('x.com') || u.includes('twitter.com') || u.includes('reddit.com')))

  if (urls.length === 0) {
    error.value = '未找到有效 URL'
    return
  }

  loading.value = true
  error.value = null
  jobId.value = null

  try {
    const token = await getAccessToken()

    const response = await axios.post('/api/v1/fetch/batch', {
      urls: urls,
      options: {
        download_images: options.value.downloadImages,
        generate_markdown: options.value.generateMarkdown,
        vectorize: options.value.vectorize
      }
    }, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })

    jobId.value = response.data.job_id
  } catch (err) {
    error.value = err.response?.data?.detail || err.message || '启动失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.batch-view {
  max-width: 800px;
}

h1 {
  margin-bottom: 1.5rem;
  color: #333;
}

.batch-card {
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

textarea {
  width: 100%;
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 1rem;
  resize: vertical;
}

.hint {
  margin-top: 0.5rem;
  color: #999;
  font-size: 0.9rem;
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

.job-info {
  margin-top: 1.5rem;
  padding: 1.5rem;
  background: #d4edda;
  border-radius: 4px;
}

.job-info h3 {
  margin-bottom: 0.5rem;
  color: #155724;
}

.job-info p {
  color: #155724;
  margin-bottom: 0.25rem;
}
</style>