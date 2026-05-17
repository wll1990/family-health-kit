<template>
  <div class="stats-page">
    <FamilySelector />
    
    <div class="overview-section">
      <h3 class="section-title">今日概览</h3>
      <div class="overview-cards">
        <div class="overview-card">
          <div class="card-icon">💧</div>
          <div class="card-info">
            <div class="card-value">{{ todayData.total || 0 }}</div>
            <div class="card-label">今日已喝</div>
          </div>
        </div>
        <div class="overview-card">
          <div class="card-icon">🎯</div>
          <div class="card-info">
            <div class="card-value">{{ Math.round((todayData.progress || 0) * 100) }}%</div>
            <div class="card-label">完成进度</div>
          </div>
        </div>
        <div class="overview-card">
          <div class="card-icon">🔥</div>
          <div class="card-info">
            <div class="card-value">{{ consecutiveDays || 0 }}</div>
            <div class="card-label">连续天数</div>
          </div>
        </div>
      </div>
    </div>
    
    <div class="weekly-section">
      <h3 class="section-title">本周统计</h3>
      <div class="weekly-chart">
        <div 
          v-for="day in weeklyData.daily_stats" 
          :key="day.date"
          class="chart-bar-wrapper"
        >
          <div class="chart-bar" :style="{ height: getBarHeight(day.total) + '%' }">
            <span class="bar-tooltip">{{ day.total }}ml</span>
          </div>
          <span class="bar-label">{{ day.day_name }}</span>
        </div>
      </div>
      <div class="weekly-summary">
        <div class="summary-item">
          <span class="summary-label">本周总计</span>
          <span class="summary-value">{{ weeklyData.summary?.total || 0 }}ml</span>
        </div>
        <div class="summary-item">
          <span class="summary-label">日均饮水</span>
          <span class="summary-value">{{ weeklyData.summary?.average || 0 }}ml</span>
        </div>
        <div class="summary-item">
          <span class="summary-label">达标天数</span>
          <span class="summary-value">{{ weeklyData.summary?.achieved_days || 0 }}/7</span>
        </div>
      </div>
    </div>
    
    <div class="badges-section">
      <h3 class="section-title">荣誉徽章</h3>
      <div class="badges-grid">
        <div 
          v-for="badge in badges" 
          :key="badge.id"
          class="badge-item"
          :class="{ unlocked: badge.unlocked }"
        >
          <span class="badge-icon">{{ badge.icon }}</span>
          <span class="badge-name">{{ badge.name }}</span>
          <span class="badge-desc">{{ badge.description }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, computed } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/services/api'
import FamilySelector from '@/components/FamilySelector.vue'

const authStore = useAuthStore()

const todayData = ref({ total: 0, progress: 0 })
const weeklyData = ref({ daily_stats: [], summary: {} })
const consecutiveDays = ref(0)

const badges = [
  { id: 1, icon: '🌱', name: '初来乍到', description: '记录第一次喝水', unlocked: true },
  { id: 2, icon: '💪', name: '坚持不懈', description: '连续7天打卡', unlocked: true },
  { id: 3, icon: '🌟', name: '月度冠军', description: '一个月内全部达标', unlocked: false },
  { id: 4, icon: '🏆', name: '百杯成就', description: '累计喝水100杯', unlocked: true },
  { id: 5, icon: '💎', name: '钻石会员', description: '连续30天打卡', unlocked: false },
  { id: 6, icon: '👑', name: '王者归来', description: '连续100天打卡', unlocked: false },
]

const goal = computed(() => authStore.currentUser?.daily_goal || 2000)

function getBarHeight(total) {
  return Math.min((total / goal.value) * 100, 100)
}

async function loadStats() {
  try {
    const viewUserId = authStore.getViewUserId()
    const isOwnView = !viewUserId || viewUserId === authStore.currentUser?.id
    const userId = isOwnView ? null : viewUserId
    
    const [overview, weekly] = await Promise.all([
      api.getOverview(userId),
      api.getWeeklyStats(userId)
    ])
    
    todayData.value = overview.today
    weeklyData.value = weekly
    consecutiveDays.value = authStore.currentUser?.consecutive_days || 0
  } catch (error) {
    console.error('加载统计数据失败:', error)
  }
}

watch(() => authStore.currentViewUserId, () => {
  loadStats()
})

onMounted(() => {
  loadStats()
})
</script>

<style scoped>
.stats-page {
  padding-bottom: 20px;
}

.section-title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin-bottom: 15px;
}

.overview-section {
  background: white;
  border-radius: 20px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.overview-cards {
  display: flex;
  justify-content: space-between;
  gap: 15px;
}

.overview-card {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px 10px;
  background: #f8f9fa;
  border-radius: 15px;
}

.card-icon {
  font-size: 28px;
  margin-bottom: 10px;
}

.card-info {
  text-align: center;
}

.card-value {
  font-size: 24px;
  font-weight: 700;
  color: #333;
}

.card-label {
  font-size: 12px;
  color: #999;
  margin-top: 5px;
}

.weekly-section {
  background: white;
  border-radius: 20px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.weekly-chart {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  height: 150px;
  padding: 20px 0;
  border-bottom: 1px solid #f0f0f0;
}

.chart-bar-wrapper {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.chart-bar {
  width: 30px;
  background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px 8px 0 0;
  position: relative;
  transition: height 0.5s ease;
  min-height: 5px;
}

.chart-bar:hover .bar-tooltip {
  opacity: 1;
  transform: translateX(-50%) translateY(-5px);
}

.bar-tooltip {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(0, 0, 0, 0.8);
  color: white;
  padding: 5px 10px;
  border-radius: 5px;
  font-size: 12px;
  opacity: 0;
  transition: all 0.3s;
  white-space: nowrap;
  margin-bottom: 5px;
}

.bar-label {
  font-size: 12px;
  color: #999;
}

.weekly-summary {
  display: flex;
  justify-content: space-around;
  padding-top: 15px;
}

.summary-item {
  text-align: center;
}

.summary-label {
  display: block;
  font-size: 12px;
  color: #999;
  margin-bottom: 5px;
}

.summary-value {
  font-size: 18px;
  font-weight: 600;
  color: #333;
}

.badges-section {
  background: white;
  border-radius: 20px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.badges-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 15px;
}

.badge-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px 10px;
  background: #f8f9fa;
  border-radius: 15px;
  opacity: 0.5;
  filter: grayscale(100%);
  transition: all 0.3s;
}

.badge-item.unlocked {
  opacity: 1;
  filter: grayscale(0%);
}

.badge-icon {
  font-size: 32px;
  margin-bottom: 8px;
}

.badge-name {
  font-size: 14px;
  font-weight: 600;
  color: #333;
}

.badge-desc {
  font-size: 11px;
  color: #999;
  text-align: center;
  margin-top: 5px;
}
</style>