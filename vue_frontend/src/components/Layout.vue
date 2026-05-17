<template>
  <div class="layout">
    <header class="header" v-if="authStore.isAuthenticated">
      <div class="header-content">
        <div class="user-info">
          <span class="avatar">{{ authStore.currentUser?.avatar || '💧' }}</span>
          <span class="name">{{ authStore.currentUser?.name || '用户' }}</span>
        </div>
        <button class="logout-btn" @click="logout">退出</button>
      </div>
    </header>
    
    <main class="main-content">
      <slot></slot>
    </main>
    
    <nav class="bottom-nav" v-if="authStore.isAuthenticated">
      <button 
        v-for="item in navItems" 
        :key="item.path"
        class="nav-item"
        :class="{ active: $route.path === item.path }"
        @click="navigate(item.path)"
      >
        <span class="nav-icon">{{ item.icon }}</span>
        <span class="nav-text">{{ item.text }}</span>
      </button>
    </nav>
  </div>
</template>

<script setup>
import { useAuthStore } from '@/stores/auth'
import { useRouter } from 'vue-router'

const authStore = useAuthStore()
const router = useRouter()

const navItems = [
  { path: '/home', icon: '🏠', text: '首页' },
  { path: '/fever', icon: '🌡️', text: '体温' },
  { path: '/stats', icon: '📊', text: '统计' },
  { path: '/history', icon: '📅', text: '历史' },
  { path: '/family', icon: '👨‍👩‍👧‍👦', text: '家庭' },
  { path: '/settings', icon: '⚙️', text: '设置' }
]

function navigate(path) {
  router.push(path)
}

async function logout() {
  await authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 16px 20px;
  color: white;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.avatar {
  font-size: 28px;
}

.name {
  font-size: 18px;
  font-weight: 600;
}

.logout-btn {
  background: rgba(255, 255, 255, 0.2);
  border: none;
  color: white;
  padding: 8px 16px;
  border-radius: 20px;
  cursor: pointer;
  font-size: 14px;
  transition: background 0.3s;
}

.logout-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}

.main-content {
  flex: 1;
  padding: 20px;
  padding-bottom: 80px;
}

.bottom-nav {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: white;
  display: flex;
  justify-content: space-around;
  padding: 10px 0;
  box-shadow: 0 -2px 10px rgba(0, 0, 0, 0.1);
}

.nav-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 8px 20px;
  background: none;
  border: none;
  cursor: pointer;
  color: #666;
  transition: color 0.3s;
}

.nav-item.active {
  color: #667eea;
}

.nav-icon {
  font-size: 24px;
}

.nav-text {
  font-size: 12px;
}
</style>