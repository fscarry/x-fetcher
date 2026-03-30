<template>
  <div class="library-view">
    <h1>📚 文档库</h1>

    <div class="controls">
      <select v-model="filter.platform" @change="loadDocuments">
        <option value="">所有平台</option>
        <option value="x">X/Twitter</option>
        <option value="reddit">Reddit</option>
      </select>

      <input
        v-model="searchQuery"
        type="text"
        placeholder="搜索文档..."
        @keyup.enter="loadDocuments"
      />

      <button @click="loadDocuments" class="btn-refresh">
        🔄 刷新
      </button>
    </div>

    <div v-if="loading" class="loading">加载中...</div>

    <div v-else-if="documents.length === 0" class="empty">
      暂无文档，<router-link to="/fetch">去抓取</router-link>
    </div>

    <div v-else class="documents-grid">
      <div
        v-for="doc in documents"
        :key="doc.id"
        class="document-card"
      >
        <div class="card-header">
          <span class="platform" :class="doc.platform">{{ doc.platform }}</span>
          <span v-if="doc.embedding" class="vector-badge">🧠</span>
        </div>

        <h4>{{ doc.title || doc.content_preview?.substring(0, 60) }}</h4>

        <p class="author">@{{ doc.username || doc.author }}</p>

        <p class="preview">{{ doc.content_preview }}</p>

        <div class="stats">
          <span>👍 {{ doc.likes || 0 }}</span>
          <span>🔄 {{ doc.retweets || 0 }}</span>
          <span v-if="doc.views">👁️ {{ formatNumber(doc.views) }}</span>
        </div>

        <div class="card-footer">
          <span class="date">{{ formatDate(doc.fetched_at) }}</span>
          <router-link :to="`/document/${doc.id}`" class="btn-view">
            查看
          </router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { fetchDocuments } from '../supabase'

const loading = ref(false)
const documents = ref([])
const filter = ref({
  platform: ''
})
const searchQuery = ref('')

onMounted(() => {
  loadDocuments()
})

async function loadDocuments() {
  loading.value = true

  const { data, error } = await fetchDocuments(50)

  if (!error && data) {
    // 客户端过滤
    let filtered = data
    if (filter.value.platform) {
      filtered = filtered.filter(d => d.platform === filter.value.platform)
    }
    if (searchQuery.value) {
      const query = searchQuery.value.toLowerCase()
      filtered = filtered.filter(d =>
        (d.content_preview?.toLowerCase().includes(query)) ||
        (d.title?.toLowerCase().includes(query)) ||
        (d.author?.toLowerCase().includes(query))
      )
    }
    documents.value = filtered
  }

  loading.value = false
}

function formatDate(date) {
  if (!date) return ''
  return new Date(date).toLocaleDateString('zh-CN')
}

function formatNumber(num) {
  if (!num) return '0'
  if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M'
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K'
  return num.toString()
}
</script>

<style scoped>
.library-view {
  max-width: 1200px;
}

h1 {
  margin-bottom: 1.5rem;
  color: #333;
}

.controls {
  display: flex;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.controls select,
.controls input {
  padding: 0.5rem;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.controls input {
  flex: 1;
}

.btn-refresh {
  padding: 0.5rem 1rem;
  background: #6c757d;
  color: #fff;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.loading,
.empty {
  text-align: center;
  padding: 3rem;
  color: #666;
}

.documents-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 1.5rem;
}

.document-card {
  background: #fff;
  border-radius: 8px;
  padding: 1.5rem;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
}

.card-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 0.75rem;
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
  font-size: 1rem;
}

.document-card h4 {
  margin-bottom: 0.5rem;
  color: #333;
  line-height: 1.4;
}

.author {
  color: #666;
  font-size: 0.9rem;
  margin-bottom: 0.5rem;
}

.preview {
  color: #333;
  line-height: 1.5;
  margin-bottom: 1rem;
  flex: 1;
}

.stats {
  display: flex;
  gap: 1rem;
  margin-bottom: 1rem;
  color: #666;
  font-size: 0.9rem;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.date {
  color: #999;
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
</style>