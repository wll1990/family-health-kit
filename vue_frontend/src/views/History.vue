<template>
  <div class="history-page">
    <FamilySelector />
    
    <div class="calendar-section">
      <div class="calendar-header">
        <button class="nav-btn" @click="prevMonth">←</button>
        <div class="month-year">{{ currentYear }}年{{ currentMonth }}月</div>
        <button class="nav-btn" @click="nextMonth">→</button>
      </div>
      
      <div class="calendar-weekdays">
        <span v-for="day in weekdays" :key="day">{{ day }}</span>
      </div>
      
      <div class="calendar-days">
        <div
          v-for="(day, index) in calendarDays"
          :key="index"
          class="calendar-day"
          :class="{
            'other-month': !day.isCurrentMonth,
            'today': day.isToday,
            'selected': isSelected(day),
            'achieved': day.achieved
          }"
          @click="selectDate(day)"
        >
          <span class="day-number">{{ day.date }}</span>
          <span v-if="day.total > 0" class="day-total">{{ day.total }}ml</span>
          <span v-if="day.count > 0" class="day-count">{{ day.count }}次</span>
        </div>
      </div>
    </div>
    
    <div v-if="selectedDate" class="detail-section">
      <div class="detail-header">
        <h3 class="section-title">{{ selectedDateStr }}</h3>
        <button class="close-btn" @click="selectedDate = null">×</button>
      </div>

      <div v-if="dateRecords.length > 0" class="detail-records">
        <div class="detail-summary-bar">
          <span>共 {{ dateRecords.length }} 次 · {{ dateRecordsTotal }}ml</span>
        </div>
        <div v-for="r in dateRecords" :key="r.id" class="detail-record-item">
          <span class="detail-time">{{ formatTime(r.timestamp) }}</span>
          <span class="detail-amount">{{ r.amount }}ml</span>
        </div>
      </div>

      <div v-else-if="dateLoading" class="empty-detail">
        <p>加载中...</p>
      </div>

      <div v-else class="empty-detail">
        <span class="empty-icon">💧</span>
        <p>当天没有饮水记录</p>
      </div>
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

const weekdays = ['日', '一', '二', '三', '四', '五', '六']
const currentYear = ref(new Date().getFullYear())
const currentMonth = ref(new Date().getMonth() + 1)
const selectedDate = ref(null)
const monthData = ref({ calendar: [], summary: {} })
const dateRecords = ref([])
const dateRecordsTotal = ref(0)
const dateLoading = ref(false)

const selectedDateStr = computed(() => {
  if (!selectedDate.value) return ''
  return `${selectedDate.value.year}年${selectedDate.value.month}月${selectedDate.value.date}日`
})

const calendarDays = computed(() => {
  const days = []
  const firstDay = new Date(currentYear.value, currentMonth.value - 1, 1)
  const lastDay = new Date(currentYear.value, currentMonth.value, 0)
  const today = new Date()
  
  const startDay = firstDay.getDay()
  const prevMonthLastDay = new Date(currentYear.value, currentMonth.value - 1, 0).getDate()
  
  for (let i = startDay - 1; i >= 0; i--) {
    const date = prevMonthLastDay - i
    const month = currentMonth.value > 1 ? currentMonth.value - 1 : 12
    const year = currentMonth.value > 1 ? currentYear.value : currentYear.value - 1
    days.push({
      date,
      month,
      year,
      isCurrentMonth: false,
      isToday: false,
      count: 0,
      achieved: false
    })
  }
  
  for (let i = 1; i <= lastDay.getDate(); i++) {
    const isToday = today.getFullYear() === currentYear.value && 
                    today.getMonth() + 1 === currentMonth.value && 
                    today.getDate() === i
    
    const dayData = monthData.value.calendar.find(d => d.day === i)
    
    days.push({
      date: i,
      month: currentMonth.value,
      year: currentYear.value,
      isCurrentMonth: true,
      isToday,
      count: dayData?.count || 0,
      total: dayData?.total || 0,
      achieved: dayData?.achieved || false
    })
  }
  
  const remainingDays = 42 - days.length
  for (let i = 1; i <= remainingDays; i++) {
    const month = currentMonth.value < 12 ? currentMonth.value + 1 : 1
    const year = currentMonth.value < 12 ? currentYear.value : currentYear.value + 1
    days.push({
      date: i,
      month,
      year,
      isCurrentMonth: false,
      isToday: false,
      count: 0,
      achieved: false
    })
  }
  
  return days
})

function isSelected(day) {
  if (!selectedDate.value) return false
  return selectedDate.value.year === day.year && 
         selectedDate.value.month === day.month && 
         selectedDate.value.date === day.date
}

async function selectDate(day) {
  selectedDate.value = { year: day.year, month: day.month, date: day.date }
  dateLoading.value = true
  dateRecords.value = []
  dateRecordsTotal.value = 0

  try {
    const viewUserId = authStore.getViewUserId()
    const isOwnView = !viewUserId || viewUserId === authStore.currentUser?.id
    const userId = isOwnView ? null : viewUserId
    const dateStr = `${day.year}-${String(day.month).padStart(2, '0')}-${String(day.date).padStart(2, '0')}`
    const data = await api.getDateRecords(dateStr, userId)
    dateRecords.value = data.records || []
    dateRecordsTotal.value = data.total || 0
  } catch (e) {
    console.error('加载日期记录失败:', e)
  } finally {
    dateLoading.value = false
  }
}

function prevMonth() {
  if (currentMonth.value === 1) {
    currentMonth.value = 12
    currentYear.value--
  } else {
    currentMonth.value--
  }
  loadMonthData()
}

function nextMonth() {
  if (currentMonth.value === 12) {
    currentMonth.value = 1
    currentYear.value++
  } else {
    currentMonth.value++
  }
  loadMonthData()
}

async function loadMonthData() {
  try {
    const viewUserId = authStore.getViewUserId()
    const isOwnView = !viewUserId || viewUserId === authStore.currentUser?.id
    const userId = isOwnView ? null : viewUserId
    
    const data = await api.getMonthlyStats(currentYear.value, currentMonth.value, userId)
    monthData.value = data
  } catch (error) {
    console.error('加载月度数据失败:', error)
  }
}

watch(() => authStore.currentViewUserId, () => {
  loadMonthData()
})

onMounted(() => {
  loadMonthData()
})
</script>

<style scoped>
.history-page {
  padding-bottom: 20px;
}

.calendar-section {
  background: white;
  border-radius: 20px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.calendar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.nav-btn {
  width: 40px;
  height: 40px;
  background: #f5f7fa;
  border: none;
  border-radius: 50%;
  font-size: 18px;
  cursor: pointer;
  transition: background 0.3s;
}

.nav-btn:hover {
  background: #eef1f8;
}

.month-year {
  font-size: 18px;
  font-weight: 600;
  color: #333;
}

.calendar-weekdays {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 5px;
  margin-bottom: 10px;
}

.calendar-weekdays span {
  text-align: center;
  font-size: 14px;
  color: #999;
  padding: 10px 0;
}

.calendar-days {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 5px;
}

.calendar-day {
  aspect-ratio: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #f8f9fa;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.3s;
  position: relative;
}

.calendar-day:hover {
  background: #eef1f8;
}

.calendar-day.other-month {
  opacity: 0.3;
}

.calendar-day.today {
  background: #eef1f8;
  border: 2px solid #667eea;
}

.calendar-day.selected {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.calendar-day.achieved:not(.selected) {
  background: #e8f5e9;
}

.day-number {
  font-size: 16px;
}

.day-total {
  font-size: 10px;
  font-weight: 600;
  color: #667eea;
  margin-top: 1px;
}

.day-count {
  font-size: 9px;
  color: #999;
  margin-top: 1px;
}

.calendar-day.selected .day-total {
  color: rgba(255, 255, 255, 0.9);
}

.calendar-day.selected .day-count {
  color: rgba(255, 255, 255, 0.7);
}

.detail-section {
  background: white;
  border-radius: 20px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.close-btn {
  width: 32px;
  height: 32px;
  border: none;
  background: #f0f0f0;
  border-radius: 50%;
  font-size: 18px;
  cursor: pointer;
  color: #999;
  transition: all 0.2s;
}

.close-btn:hover {
  background: #e0e0e0;
  color: #333;
}

.section-title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
}

.detail-records {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.detail-summary-bar {
  font-size: 13px;
  color: #999;
  padding-bottom: 8px;
  border-bottom: 1px solid #f0f0f0;
  margin-bottom: 4px;
}

.detail-record-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #f8f9fa;
  border-radius: 10px;
}

.detail-time {
  font-size: 15px;
  color: #666;
}

.detail-amount {
  font-size: 16px;
  font-weight: 600;
  color: #667eea;
}

.empty-detail {
  text-align: center;
  padding: 30px 0;
  color: #999;
}

.empty-icon {
  font-size: 40px;
  display: block;
  margin-bottom: 10px;
}
</style>