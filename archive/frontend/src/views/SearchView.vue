<template>
  <div class="search-view">
    <h1>🔍 语义搜索</h1>

    <div class="search-card">
      <div class="search-box">
        <input
          v-model="query"
          type="text"
          placeholder="输入搜索关键词，支持自然语言..."
          @keyup.enter="handleSearch"
        />
        <button @click="handleSearch" :disabled="loading" class="btn-search">
          {{ loading ? '搜索中...' : '搜索' }}
        </button>
      </div>

      <div class="filters">
        <select v-model="filters.platform">
          <option value="">所有平台</option>
          <option value="x">X/Twitter</option>
          <option value="reddit">Reddit</option>
        </select>

        <input
          v-model="filters.author"
          type="text"
          placeholder="筛选作者 (可选)"
        />
      </div>

      <div v-if="error" class="error">{{ error }}</div>

      <div v-if="results.length > 0" class="results-stats">
        找到 {{ results.length }} 个结果
        (向量化: {{ embeddingTime }}ms, 搜索: {{ searchTime }}ms)
      </div>

      <div class="results-list">
        <div
          v-for="item in results"
          :key="item.id"
          class="result-item"
        >
          <div class="result-header">
            <span class="platform-badge" :class="item.platform">
              {{ item.platform }}
            </span>
            <span class="similarity">
              相似度: {{ (item.score * 100).toFixed(1) }}%
            </span>
          </div>

          <h4>{{ item.title || item.content_preview?.substring(0, 80) }}</h4>

          <p class="author">@{{ item.author }}</p>

          <p class="preview">{{ item.content_preview }}</p>

          <div class="result-footer">
            <span class="stats">
              👍 {{ item.likes }} | 🔄 {{ item.retweets }} | 👁️ {{ formatNumber(item.views) }}
            </span>
            <router-link :to="`/document/${item.id}`" class="btn-view">
              查看
            </router-link>
          </div>
        </div>
      </div>

      <div v-if="!loading && results.length === 0 && hasSearched" class="no-results">
        未找到相关结果
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import axios from 'axios'
import { getAccessToken } from '../supabase'

const query = ref('')
const loading = ref(false)
const error = ref(null)
const results = ref([])
const hasSearched = ref(false)
const embeddingTime = ref(0)
const searchTime = ref(0)

const filters = ref({
  platform: '',
  author: ''
})

async function handleSearch() {
  if (!query.value.trim()) return

  loading.value = true
  error.value = null
  results.value = []
  hasSearched.value = true

  try {
    const token = await getAccessToken()

    const response = await axios.post('/api/v1/search', {
      query: query.value,
      limit: 20,
      filters: {
        platform: filters.value.platform || null,
        author: filters.value.author || null
      }
    }, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })

    results.value = response.data.results
    embeddingTime.value = response.data.embedding_time_ms.toFixed(0)
    searchTime.value = response.data.search_time_ms.toFixed(0)
  } catch (err) {
    error.value = err.response?.data?.detail || err.message || '搜索失败'
  } finally {
    loading.value = false
  }
}

function formatNumber(num) {
  if (!num) return '0'
  if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M'
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K'
  return num.toString()
}
</script>

<style scoped>
.search-view {
  max-width: 900px;
}

h1 {
  margin-bottom: 1.5rem;
  color: #333;
}

.search-card {
  background: #fff;
  padding: 2rem;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.search-box {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.search-box input {
  flex: 1;
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 1rem;
}

.btn-search {
  padding: 0.75rem 1.5rem;
  background: #007bff;
  color: #fff;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.filters {
  display: flex;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.filters select,
.filters input {
  padding: 0.5rem;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.error {
  padding: 1rem;
  background: #f8d7da;
  color: #721c24;
  border-radius: 4px;
  margin-bottom: 1rem;
}

.results-stats {
  margin-bottom: 1rem;
  color: #666;
  font-size: 0.9rem;
}

.results-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.result-item {
  padding: 1.5rem;
  background: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.75rem;
}

.platform-badge {
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
  font-weight: 500;
}

.platform-badge.x {
  background: #1da1f2;
  color: #fff;
}

.platform-badge.reddit {
  background: #ff4500;
  color: #fff;
}

.similarity {
  color: #28a745;
  font-weight: 500;
}

.result-item h4 {
  margin-bottom: 0.5rem;
  color: #333;
}

.author {
  color: #666;
  font-size: 0.9rem;
  margin-bottom: 0.5rem;
}

.preview {
  color: #333;
  line-height: 1.5;
  margin-bottom: 0.75rem;
}

.result-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stats {
  color: #666;
  font-size: 0.85rem;
}

.btn-view {
  padding: 0.4rem 0.8rem;
  background: #007bff;
  color: #fff;
  text-decoration: none;
  border-radius: 4px;
  font-size: 0.9rem;
}

.no-results {
  text-align: center;
  padding: 3rem;
  color: #666;
}
</style>