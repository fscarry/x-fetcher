<template>
  <div class="app">
    <nav class="navbar">
      <div class="nav-brand">
        <router-link to="/">X-Fetcher</router-link>
      </div>
      <div class="nav-links">
        <template v-if="user">
          <router-link to="/fetch">抓取</router-link>
          <router-link to="/search">搜索</router-link>
          <router-link to="/library">文档库</router-link>
          <router-link to="/bookmarks">书签</router-link>
          <span class="user-email">{{ user.email }}</span>
          <button @click="handleLogout" class="btn-logout">退出</button>
        </template>
        <template v-else>
          <router-link to="/login">登录</router-link>
        </template>
      </div>
    </nav>

    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const user = authStore.user

onMounted(() => {
  authStore.initAuth()
})

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: #f5f5f5;
}

.navbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 2rem;
  background: #fff;
  border-bottom: 1px solid #e0e0e0;
}

.nav-brand a {
  font-size: 1.5rem;
  font-weight: bold;
  color: #333;
  text-decoration: none;
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 1.5rem;
}

.nav-links a {
  color: #666;
  text-decoration: none;
  padding: 0.5rem;
}

.nav-links a:hover {
  color: #333;
}

.nav-links a.router-link-active {
  color: #007bff;
  font-weight: 500;
}

.user-email {
  color: #999;
  font-size: 0.9rem;
}

.btn-logout {
  padding: 0.5rem 1rem;
  border: 1px solid #ddd;
  background: #fff;
  border-radius: 4px;
  cursor: pointer;
}

.btn-logout:hover {
  background: #f5f5f5;
}

.main-content {
  max-width: 1200px;
  margin: 0 auto;
  padding: 2rem;
}
</style>