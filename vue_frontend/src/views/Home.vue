<template>
  <div class="home-page">
    <FamilySelector />
    
    <div class="progress-section">
      <div class="progress-ring-container">
        <svg class="progress-ring" viewBox="0 0 120 120">
          <defs>
            <linearGradient id="progress-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" style="stop-color:#667eea"/>
              <stop offset="100%" style="stop-color:#764ba2"/>
            </linearGradient>
          </defs>
          <circle
            class="progress-ring-bg"
            cx="60"
            cy="60"
            r="52"
          />
          <circle
            class="progress-ring-progress"
            cx="60"
            cy="60"
            r="52"
            :style="{ strokeDasharray: `${circumference}`, strokeDashoffset: progressOffset }"
          />
        </svg>
        <div class="progress-content">
          <div class="progress-amount">{{ todayTotal }}</div>
          <div class="progress-unit">ml</div>
          <div class="progress-label">今日已喝</div>
          <div class="progress-goal">目标: {{ goal }}ml</div>
        </div>
      </div>
    </div>
    
    <div class="quick-add-section">
      <h3 class="section-title">快速添加</h3>
      <div class="quick-add-buttons">
        <button
          v-for="item in quickAmounts"
          :key="item.value"
          class="quick-btn"
          @click="quickAdd(item.value)"
        >
          <span class="quick-icon">{{ item.icon }}</span>
          <span class="quick-value">{{ item.value }}ml</span>
        </button>
      </div>
      
      <div class="custom-add">
        <div class="custom-input-wrapper">
          <input 
            type="number" 
            v-model="customAmount" 
            placeholder="自定义容量"
            min="1" 
            max="2000"
          />
          <span class="unit">ml</span>
        </div>
        <button class="add-btn" @click="addCustomRecord">💧 添加</button>
      </div>
    </div>
    
    <div class="records-section">
      <div class="records-header" @click="toggleRecords">
        <span class="records-title">今日记录</span>
        <span class="records-count">{{ records.length }} 条</span>
        <span class="toggle-icon">{{ recordsCollapsed ? '▼' : '▲' }}</span>
      </div>
      
      <div class="records-list" :class="{ collapsed: recordsCollapsed }">
        <div v-if="records.length === 0" class="empty-state">
          <span class="empty-icon">💧</span>
          <p>今天还没喝水哦</p>
        </div>
        
        <div
          v-for="record in records"
          :key="record.id"
          class="record-item"
        >
          <span class="record-icon">{{ record.user_avatar || '💧' }}</span>
          <div class="record-info">
            <span class="record-amount">{{ record.amount }}ml</span>
            <span class="record-time">
              {{ formatTime(record.timestamp) }}
              <span v-if="record.user_name" class="record-user"> · {{ record.user_name }}</span>
            </span>
          </div>
          <button class="delete-btn" @click="deleteRecord(record.id)">×</button>
        </div>
      </div>
    </div>
    
    <div v-if="showToast" class="toast" :class="toastType">
      {{ toastMessage }}
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/services/api'
import FamilySelector from '@/components/FamilySelector.vue'
import { formatTime } from '@/utils/time'

const authStore = useAuthStore()

const todayTotal = ref(0)
const goal = ref(2000)
const records = ref([])
const recordsCollapsed = ref(false)
const customAmount = ref('')

const showToast = ref(false)
const toastMessage = ref('')
const toastType = ref('success')

const quickAmounts = [
  { value: 100, icon: '🥤' },
  { value: 200, icon: '🍵' },
  { value: 250, icon: '☕' },
  { value: 300, icon: '🍶' },
  { value: 500, icon: '🥛' }
]

const circumference = 2 * Math.PI * 52
const progress = computed(() => Math.min(todayTotal.value / goal.value, 1))
const progressOffset = computed(() => circumference * (1 - progress.value))

async function quickAdd(amount) {
  try {
    const viewUserId = authStore.getViewUserId()
    const isOwnView = !viewUserId || viewUserId === authStore.currentUser?.id
    const userId = isOwnView ? null : viewUserId

    await api.addRecord(amount, userId)
    const emoji = amount <= 100 ? '🥤' : amount <= 250 ? '☕' : amount <= 300 ? '🍶' : '🥛'
    showToastMessage(`${emoji} 添加成功！`, 'success')
    await loadTodayData()
  } catch (error) {
    console.error('添加记录失败:', error)
    showToastMessage('添加失败', 'error')
  }
}

async function loadTodayData() {
  try {
    const viewUserId = authStore.getViewUserId()
    const isOwnView = !viewUserId || viewUserId === authStore.currentUser?.id
    const userId = isOwnView ? null : viewUserId
    
    const data = await api.getTodayRecords(userId)
    todayTotal.value = data.total
    goal.value = data.goal
    records.value = data.records || []
  } catch (error) {
    console.error('加载数据失败:', error)
    showToastMessage('加载数据失败', 'error')
  }
}

async function addCustomRecord() {
  const amount = parseInt(customAmount.value)
  if (!amount || amount < 1 || amount > 2000) {
    showToastMessage('请输入有效容量 (1-2000ml)', 'error')
    return
  }

  try {
    const viewUserId = authStore.getViewUserId()
    const isOwnView = !viewUserId || viewUserId === authStore.currentUser?.id
    const userId = isOwnView ? null : viewUserId

    await api.addRecord(amount, userId)
    showToastMessage(`💧 添加成功！`, 'success')
    customAmount.value = ''
    await loadTodayData()
  } catch (error) {
    console.error('添加记录失败:', error)
    showToastMessage('添加失败', 'error')
  }
}

async function deleteRecord(id) {
  try {
    await api.deleteRecord(id)
    showToastMessage('已删除记录', 'info')
    await loadTodayData()
  } catch (error) {
    console.error('删除记录失败:', error)
    showToastMessage('删除记录失败', 'error')
  }
}

function toggleRecords() {
  recordsCollapsed.value = !recordsCollapsed.value
}

function showToastMessage(message, type = 'success') {
  toastMessage.value = message
  toastType.value = type
  showToast.value = true
  
  setTimeout(() => {
    showToast.value = false
  }, 3000)
}

watch(() => authStore.currentViewUserId, () => {
  loadTodayData()
})

onMounted(() => {
  loadTodayData()
})
</script>

<style scoped>
.home-page {
  padding-bottom: 20px;
}

.progress-section {
  display: flex;
  justify-content: center;
  margin: 30px 0;
}

.progress-ring-container {
  position: relative;
  width: 200px;
  height: 200px;
}

.progress-ring {
  width: 100%;
  height: 100%;
  transform: rotate(-90deg);
}

.progress-ring-bg {
  fill: none;
  stroke: #e0e0e0;
  stroke-width: 8;
}

.progress-ring-progress {
  fill: none;
  stroke: url(#progress-gradient);
  stroke-width: 8;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.5s ease;
}

.progress-content {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
}

.progress-amount {
  font-size: 36px;
  font-weight: 700;
  color: #333;
}

.progress-unit {
  font-size: 14px;
  color: #666;
}

.progress-label {
  font-size: 14px;
  color: #999;
  margin-top: 5px;
}

.progress-goal {
  font-size: 12px;
  color: #667eea;
  margin-top: 3px;
}

.quick-add-section {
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
  margin-bottom: 15px;
}

.quick-add-buttons {
  display: flex;
  justify-content: space-between;
  margin-bottom: 20px;
}

.quick-btn {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  padding: 12px 8px;
  margin: 0 5px;
  background: #f5f7fa;
  border: 2px solid transparent;
  border-radius: 15px;
  cursor: pointer;
  transition: all 0.3s;
}

.quick-btn:hover,
.quick-btn.active {
  background: #eef1f8;
  border-color: #667eea;
}

.quick-icon {
  font-size: 24px;
}

.quick-value {
  font-size: 12px;
  color: #666;
}

.custom-add {
  display: flex;
  gap: 12px;
  align-items: center;
}

.custom-input-wrapper {
  flex: 1;
  display: flex;
  align-items: center;
  background: #f5f7fa;
  border-radius: 10px;
  padding: 0 15px;
}

.custom-input-wrapper input {
  flex: 1;
  padding: 12px;
  border: none;
  background: transparent;
  font-size: 16px;
  outline: none;
}

.unit {
  color: #999;
  font-size: 14px;
}

.add-btn {
  padding: 12px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 10px;
  font-size: 16px;
  cursor: pointer;
  transition: transform 0.2s;
}

.add-btn:hover {
  transform: translateY(-2px);
}

.records-section {
  background: white;
  border-radius: 20px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.records-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  padding-bottom: 15px;
  border-bottom: 1px solid #f0f0f0;
}

.records-title {
  font-size: 16px;
  font-weight: 600;
  color: #333;
}

.records-count {
  font-size: 14px;
  color: #999;
}

.toggle-icon {
  font-size: 12px;
  color: #999;
}

.records-list {
  margin-top: 15px;
  transition: all 0.3s ease;
}

.records-list.collapsed {
  max-height: 0;
  overflow: hidden;
  margin-top: 0;
}

.empty-state {
  text-align: center;
  padding: 30px 0;
  color: #999;
}

.empty-icon {
  font-size: 40px;
  display: block;
  margin-bottom: 10px;
}

.record-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid #f5f5f5;
}

.record-item:last-child {
  border-bottom: none;
}

.record-icon {
  font-size: 20px;
}

.record-info {
  flex: 1;
}

.record-amount {
  font-size: 16px;
  font-weight: 600;
  color: #333;
}

.record-time {
  font-size: 12px;
  color: #999;
}

.record-user {
  color: #667eea;
  font-weight: 500;
}

.delete-btn {
  width: 28px;
  height: 28px;
  background: #f5f5f5;
  border: none;
  border-radius: 50%;
  color: #999;
  font-size: 18px;
  cursor: pointer;
  transition: background 0.3s;
}

.delete-btn:hover {
  background: #ffebee;
  color: #e57373;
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
  animation: fadeInUp 0.3s ease;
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

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateX(-50%) translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }
}
</style>