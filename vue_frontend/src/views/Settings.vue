<template>
  <div class="settings-page">
    <div class="settings-section">
      <h3 class="section-title">个人信息</h3>
      <div class="setting-item">
        <label>昵称</label>
        <input v-model="settings.name" placeholder="输入昵称" />
      </div>
      <div class="setting-item">
        <label>邮箱</label>
        <input v-model="settings.email" type="email" placeholder="输入邮箱" disabled />
      </div>
    </div>
    
    <div class="settings-section">
      <h3 class="section-title">目标设置</h3>
      <div class="setting-item">
        <label>每日目标 (ml)</label>
        <input v-model.number="settings.dailyGoal" type="number" min="500" max="5000" />
      </div>
      <div class="setting-item">
        <label>标准杯容量 (ml)</label>
        <input v-model.number="settings.cupSize" type="number" min="50" max="500" />
      </div>
    </div>
    
    <div class="settings-section">
      <h3 class="section-title">提醒设置</h3>
      <div class="setting-item toggle-item">
        <span>饮水提醒</span>
        <label class="toggle">
          <input v-model="settings.reminderEnabled" type="checkbox" />
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="setting-item" v-if="settings.reminderEnabled">
        <label>提醒间隔 (分钟)</label>
        <input v-model.number="settings.reminderInterval" type="number" min="15" max="360" />
      </div>
    </div>
    
    <div class="settings-section">
      <h3 class="section-title">数据管理</h3>
      <button class="btn btn-secondary" @click="exportData">📊 导出数据</button>
    </div>
    
    <div class="settings-section danger-section">
      <h3 class="section-title">账号安全</h3>
      <button class="btn btn-danger" @click="logout">🚪 退出登录</button>
    </div>
    
    <div v-if="showToast" class="toast" :class="toastType">
      {{ toastMessage }}
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useRouter } from 'vue-router'

const authStore = useAuthStore()
const router = useRouter()

const settings = ref({
  name: '',
  email: '',
  dailyGoal: 2000,
  cupSize: 250,
  reminderEnabled: true,
  reminderInterval: 60
})

const showToast = ref(false)
const toastMessage = ref('')
const toastType = ref('success')

function showToastMessage(message, type = 'success') {
  toastMessage.value = message
  toastType.value = type
  showToast.value = true
  
  setTimeout(() => {
    showToast.value = false
  }, 3000)
}

async function exportData() {
  try {
    showToastMessage('数据导出功能开发中', 'info')
  } catch (error) {
    showToastMessage('导出失败', 'error')
  }
}

async function logout() {
  await authStore.logout()
  router.push('/login')
}

onMounted(() => {
  const user = authStore.currentUser
  if (user) {
    settings.value = {
      name: user.name || '',
      email: user.email || '',
      dailyGoal: user.daily_goal || 2000,
      cupSize: user.cup_size || 250,
      reminderEnabled: user.reminder_enabled !== false,
      reminderInterval: user.reminder_interval || 60
    }
  }
})
</script>

<style scoped>
.settings-page {
  padding-bottom: 20px;
}

.settings-section {
  background: white;
  border-radius: 20px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.section-title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin-bottom: 20px;
}

.setting-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 15px;
}

.setting-item:last-child {
  margin-bottom: 0;
}

.setting-item label {
  font-size: 14px;
  color: #666;
}

.setting-item input {
  padding: 12px 16px;
  border: 2px solid #e0e0e0;
  border-radius: 10px;
  font-size: 16px;
  outline: none;
}

.setting-item input:focus {
  border-color: #667eea;
}

.setting-item input:disabled {
  background: #f5f7fa;
  color: #999;
}

.toggle-item {
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
}

.toggle {
  position: relative;
  display: inline-block;
  width: 60px;
  height: 34px;
}

.toggle input {
  opacity: 0;
  width: 0;
  height: 0;
}

.toggle-slider {
  position: absolute;
  cursor: pointer;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: #ccc;
  transition: 0.3s;
  border-radius: 34px;
}

.toggle-slider:before {
  position: absolute;
  content: '';
  height: 26px;
  width: 26px;
  left: 4px;
  bottom: 4px;
  background-color: white;
  transition: 0.3s;
  border-radius: 50%;
}

input:checked + .toggle-slider {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

input:checked + .toggle-slider:before {
  transform: translateX(26px);
}

.btn {
  width: 100%;
  padding: 14px 24px;
  border-radius: 12px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
  border: none;
}

.btn-secondary {
  background: #f5f7fa;
  color: #333;
}

.btn-secondary:hover {
  background: #eef1f8;
}

.btn-danger {
  background: #fff5f5;
  color: #e57373;
}

.btn-danger:hover {
  background: #ffebee;
}

.danger-section {
  border: 1px solid #ffebee;
}

.toast {
  position: fixed;
  bottom: 100px;
  left: 50%;
  transform: translateX(-50%);
  padding: 12px 24px;
  border-radius: 10px;
  color: white;
  font-size: 14px;
  z-index: 1000;
}

.toast.success {
  background: linear-gradient(135deg, #66bb6a 0%, #43a047 100%);
}

.toast.error {
  background: linear-gradient(135deg, #ef5350 0%, #e53935 100%);
}

.toast.info {
  background: linear-gradient(135deg, #42a5f5 0%, #1e88e5 100%);
}
</style>