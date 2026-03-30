<template>
  <div class="home">
    <h1>欢迎来到 X-Fetcher</h1>
    <p class="subtitle">抓取 X/Twitter 和 Reddit 帖子内容，支持语义搜索</p>

    <div class="quick-actions">
      <router-link to="/fetch" class="action-card">
        <h3>🔗 抓取 URL</h3>
        <p>抓取单个帖子并存储到数据库</p>
      </router-link>

      <router-link to="/search" class="action-card">
        <h3>🔍 语义搜索</h3>
        <p>使用 AI 向量搜索相似内容</p>
      </router-link>

      <router-link to="/library" class="action-card">
        <h3>📚 文档库</h3>
        <p>浏览已抓取的文档列表</p>
      </router-link>

      <router-link to="/bookmarks" class="action-card">
        <h3>🔖 书签同步</h3>
        <p>从 Twitter 同步书签</p>
      </router-link>
    </div>
  </div>
</template>

<script setup>
</script>

<style scoped>
.home {
  text-align: center;
  padding: 3rem 0;
}

h1 {
  font-size: 2.5rem;
  margin-bottom: 0.5rem;
  color: #333;
}

.subtitle {
  color: #666;
  margin-bottom: 3rem;
}

.quick-actions {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1.5rem;
  max-width: 1000px;
  margin: 0 auto;
}

.action-card {
  display: block;
  padding: 2rem;
  background: #fff;
  border-radius: 8px;
  text-decoration: none;
  color: inherit;
  border: 1px solid #e0e0e0;
  transition: all 0.2s;
}

.action-card:hover {
  border-color: #007bff;
  box-shadow: 0 4px 12px rgba(0, 123, 255, 0.1);
}

.action-card h3 {
  margin-bottom: 0.5rem;
  color: #333;
}

.action-card p {
  color: #666;
  font-size: 0.9rem;
}
</style>