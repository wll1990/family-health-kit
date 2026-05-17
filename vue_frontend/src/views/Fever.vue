<template>
  <div class="fever-page">

    <!-- ====== 录入区 ====== -->
    <div class="add-section card">
      <div class="save-toast" v-if="saveToast">{{ saveToast }}</div>
      <div class="section-header">
        <span class="baby-emoji">👶</span>
        <h3 class="section-title">记录体温</h3>
      </div>

      <!-- 语音按钮 -->
      <div class="voice-row">
        <button
          class="mic-btn"
          :class="{ listening: isListening }"
          @click="toggleVoice"
          :disabled="!addChildId || !speechSupported"
        >
          <span class="mic-icon">{{ isListening ? '🔴' : '🎤' }}</span>
          <span class="mic-text">{{ isListening ? '录音中...点击停止' : '语音录入' }}</span>
        </button>
        <div v-if="isListening && liveText" class="live-text">
          <em>"{{ liveText }}"</em>
        </div>
        <div v-if="!isListening" class="voice-hint">
          💡 试着说：<strong>宝宝38度5，吃了美林，有点咳嗽</strong>
        </div>
      </div>

      <!-- 手动表单 -->
      <div class="form-grid">
        <div class="form-item">
          <label>体温 °C</label>
          <div class="temp-quick">
            <button v-for="t in tempPresets" :key="t"
              class="temp-chip" :class="{ active: addTemp === t }"
              @click="addTemp = t">{{ t }}</button>
          </div>
          <input type="number" v-model="addTemp" placeholder="手动输入" min="34" max="43" step="0.1" />
        </div>

        <div class="form-item">
          <label>用药</label>
          <div class="med-quick">
            <button v-for="m in medPresets" :key="m.value"
              class="med-chip" :class="{ active: addMedicine === m.value }"
              @click="addMedicine = addMedicine === m.value ? '' : m.value"
            >{{ m.name }}</button>
          </div>
          <input v-model="addMedicine" placeholder="或手动输入药品名" />
        </div>

        <div class="form-item">
          <label>症状</label>
          <div class="sym-quick">
            <button v-for="s in symOptions" :key="s"
              class="sym-chip" :class="{ active: addSymptoms.includes(s) }"
              @click="toggleSymptom(s)"
            >{{ s }}</button>
          </div>
        </div>

        <div class="form-item">
          <label>备注</label>
          <input v-model="addNotes" placeholder="精神状态、特殊情况..." />
        </div>

        <div class="form-item form-time">
          <label>时间</label>
          <input type="time" v-model="addTime" />
          <button class="now-btn" @click="addTime = timeNow()">现在</button>
        </div>
      </div>

      <button class="save-btn" @click="saveRecord" :disabled="saving">
        {{ saving ? '保存中...' : '💾 保存记录' }}
      </button>
    </div>

    <!-- ====== 查看区 ====== -->

    <!-- 状态概览 -->
    <div class="status-card card" v-if="status && viewChildId">
      <div class="status-baby">{{ status.child_name }}</div>
      <div class="status-header">
        <span class="status-name">{{ status.child_name }}</span>
        <span class="status-trend">{{ trendText }}</span>
      </div>
      <div class="status-row">
        <div class="status-item">
          <div class="status-value" :class="tempClass">{{ status.latest_temperature || '--' }}°C</div>
          <div class="status-label">最新体温</div>
        </div>
        <div class="status-item">
          <div class="status-value">{{ status.fever_duration_hours }}h</div>
          <div class="status-label">发烧时长</div>
        </div>
        <div class="status-item">
          <div class="status-value">{{ status.total_records }}</div>
          <div class="status-label">总记录</div>
        </div>
      </div>
    </div>

    <!-- 体温图表 -->
    <div class="chart-card card" v-if="chartPoints.length >= 2 && viewChildId">
      <div class="chart-toggle" @click="showChart = !showChart">
        <span>体温趋势图</span>
        <span>{{ showChart ? '收起 ▲' : '展开 ▼' }}</span>
      </div>
      <div class="chart-container" v-if="showChart">
        <svg :viewBox="`0 0 ${chartW} ${chartH}`" class="fever-chart">
          <line v-for="l in refLines" :key="l.temp"
            :x1="chartPad.left" :y1="l.y" :x2="chartPad.left + chartInnerW" :y2="l.y"
            :stroke="l.color" stroke-dasharray="4,4" stroke-width="1"/>
          <text v-for="l in refLines" :key="'t'+l.temp"
            :x="chartPad.left + 4" :y="l.y - 4" :fill="l.color" font-size="10">{{ l.label }}</text>
          <polyline :points="linePoints" fill="none" stroke="#FF6B6B" stroke-width="2"
            stroke-linejoin="round" stroke-linecap="round"/>
          <circle v-for="(pt, i) in chartPoints" :key="i"
            :cx="pt.x" :cy="pt.y" r="4" :fill="pt.color" stroke="#fff" stroke-width="1.5"/>
          <text v-for="(pt, i) in medPts" :key="'m'+i"
            :x="pt.x - 12" :y="pt.y - 10" fill="#FF6B6B" font-size="10" font-weight="bold">💊{{ pt.label }}</text>
        </svg>
      </div>
      <div class="chart-legend">
        <span class="legend-item"><span class="legend-dot" style="background:#52C41A"></span>正常</span>
        <span class="legend-item"><span class="legend-dot" style="background:#FAAD14"></span>低烧 37.3-38.5</span>
        <span class="legend-item"><span class="legend-dot" style="background:#FF4D4F"></span>高烧 &gt;38.5</span>
      </div>
    </div>

    <!-- 记录列表 -->
    <div class="records-card card" v-if="records.length > 0 && viewChildId">
      <h3 class="section-title">发烧记录</h3>
      <div v-for="g in groupedRecords" :key="g.date" class="date-group">
        <div class="date-divider">{{ g.date }}</div>
        <div v-for="r in g.records" :key="r.id" class="record-item">
          <div class="record-left">
            <span class="record-time">{{ formatTime(r.record_time) }}</span>
            <span class="record-temp" :class="getTempClass(r.temperature)">{{ r.temperature }}°C</span>
            <span>{{ r.record_type === 'voice' ? '🎤' : '✏️' }}</span>
          </div>
          <div class="record-right">
            <span v-if="r.medicine" class="tag tag-red">💊 {{ r.medicine }}</span>
            <span v-if="r.symptoms" class="tag tag-orange">{{ r.symptoms }}</span>
            <span v-if="r.notes" class="record-note">{{ r.notes }}</span>
          </div>
        </div>
      </div>
    </div>

    <div class="empty-state card" v-if="!viewChildId && children.length > 0">
      <div class="empty-icon">🌡️</div><p>请选择一个宝宝查看记录</p>
    </div>

    <div class="export-section" v-if="records.length > 0 && viewChildId">
      <button class="export-btn" @click="exportText">📤 复制文字发给医生</button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/services/api'
import { formatTime } from '@/utils/time'
import { parseFeverVoice } from '@/utils/voice-parser'

// --- 录入状态 ---
const addChildId = ref('')
const addTemp = ref('')
const addMedicine = ref('')
const addSymptoms = ref([])
const addNotes = ref('')
const addTime = ref(timeNow())
const saving = ref(false)

const tempPresets = ['36.5', '37.0', '37.5', '38.0', '38.5', '39.0', '39.5', '40.0']
const medPresets = [
  { name: '美林(布洛芬)', value: '布洛芬' },
  { name: '泰诺林', value: '对乙酰氨基酚' },
  { name: '退热栓', value: '退热栓' }
]
const symOptions = ['咳嗽', '流鼻涕', '精神不佳', '食欲不振', '腹泻', '呕吐']

// --- 语音 ---
const isListening = ref(false)
const liveText = ref('')
const speechSupported = ref(false)
let recognition = null

function initSpeech() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
  if (SpeechRecognition) {
    speechSupported.value = true
    recognition = new SpeechRecognition()
    recognition.lang = 'zh-CN'
    recognition.interimResults = true
    recognition.continuous = true

    recognition.onresult = (e) => {
      let text = ''
      for (let i = e.resultIndex; i < e.results.length; i++) {
        text += e.results[i][0].transcript
      }
      liveText.value = text
    }

    recognition.onend = () => {
      if (isListening.value) {
        isListening.value = false
        if (liveText.value) {
          applyParsedResult(liveText.value)
          autoSaveIfReady()
        }
      }
    }

    recognition.onerror = (e) => {
      console.error('Speech error:', e.error)
      isListening.value = false
      if (e.error === 'not-allowed') {
        alert('请允许麦克风权限后重试')
      }
    }

    recognition.onspeechend = () => {
      // 用户停止说话，自动停录音
      recognition.stop()
    }
  }
}

function toggleVoice() {
  if (isListening.value) {
    recognition.stop()
    isListening.value = false
    if (liveText.value) {
      applyParsedResult(liveText.value)
      autoSaveIfReady()
    }
  } else {
    liveText.value = ''
    recognition.start()
    isListening.value = true
  }
}

function applyParsedResult(text) {
  const parsed = parseFeverVoice(text)

  if (parsed.temperature) {
    addTemp.value = String(parsed.temperature)
  }
  if (parsed.medicine) {
    addMedicine.value = parsed.medicine
  }
  if (parsed.symptoms.length > 0) {
    addSymptoms.value = [...new Set([...addSymptoms.value, ...parsed.symptoms])]
  }
  if (parsed.timeOffsetMinutes > 0) {
    const t = new Date(Date.now() - parsed.timeOffsetMinutes * 60000)
    addTime.value = timeNow(t)
  }
  if (parsed.notes && parsed.notes !== text) {
    addNotes.value = parsed.notes
  }

  return parsed
}

function autoSaveIfReady() {
  if (!addChildId.value) {
    saveToast.value = '⚠️ 请先选择宝宝（或说出宝宝名字）'
    setTimeout(() => { saveToast.value = '' }, 3000)
    return
  }
  if (!addTemp.value) {
    saveToast.value = '⚠️ 未识别到体温，请手动输入'
    setTimeout(() => { saveToast.value = '' }, 3000)
    return
  }
  const temp = parseFloat(addTemp.value)
  if (isNaN(temp) || temp < 34 || temp > 43) return

  setTimeout(() => saveRecord(true), 300)
}

// --- 录入操作 ---
function toggleSymptom(s) {
  const i = addSymptoms.value.indexOf(s)
  if (i >= 0) addSymptoms.value.splice(i, 1)
  else addSymptoms.value.push(s)
}

function timeNow(date) {
  const d = date || new Date()
  return `${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`
}

const saveToast = ref('')

async function saveRecord(silent = false) {
  if (!addChildId.value) { if (!silent) alert('请选择宝宝'); return }
  const temp = parseFloat(addTemp.value)
  if (isNaN(temp) || temp < 34 || temp > 43) { if (!silent) alert('请输入有效体温 (34-43°C)'); return }

  saving.value = true
  try {
    const now = new Date()
    const [h, m] = addTime.value.split(':').map(Number)
    const recordTime = new Date(now.getFullYear(), now.getMonth(), now.getDate(), h, m)

    const recordText = liveText.value

    await api.addFeverRecord({
      user_id: addChildId.value,
      temperature: temp,
      record_time: recordTime.toISOString(),
      medicine: addMedicine.value || null,
      symptoms: addSymptoms.value.join(',') || null,
      notes: addNotes.value || null,
      voice_text: recordText || null,
      record_type: recordText ? 'voice' : 'manual'
    })

    // 重置表单
    addTemp.value = ''
    addMedicine.value = ''
    addSymptoms.value = []
    addNotes.value = ''
    addTime.value = timeNow()
    liveText.value = ''
    saving.value = false

    if (silent) {
      // 语音自动记录：轻提示
      saveToast.value = `✅ ${(recordText || temp + '°C').slice(0, 20)}`
      setTimeout(() => { saveToast.value = '' }, 2500)
    } else {
      alert('记录成功！')
    }
    if (viewChildId.value === addChildId.value) loadViewData()
  } catch (e) {
    saving.value = false
    if (!silent) alert('保存失败: ' + e.message)
  }
}

// --- 查看状态 ---
const children = ref([])
const viewChildId = ref('')
const status = ref(null)
const records = ref([])
const showChart = ref(true)

const chartW = 320; const chartH = 200
const chartPad = { top: 25, bottom: 25, left: 45, right: 15 }
const chartInnerW = chartW - chartPad.left - chartPad.right
const chartInnerH = chartH - chartPad.top - chartPad.bottom

const trendMap = { rising: '上升中 ↑', falling: '下降中 ↓', stable: '稳定 →', unknown: '--' }
const trendText = computed(() => trendMap[status.value?.trend] || '--')
const tempClass = computed(() => {
  const t = status.value?.latest_temperature
  if (t == null) return ''
  if (t > 38.5) return 'temp-high'
  if (t >= 37.3) return 'temp-low'
  return 'temp-normal'
})

const groupedRecords = computed(() => {
  const groups = {}
  for (const r of records.value) {
    const d = new Date(r.record_time + 'Z')
    const key = `${d.getMonth() + 1}月${d.getDate()}日`
    if (!groups[key]) groups[key] = []
    groups[key].push(r)
  }
  return Object.entries(groups).map(([d, r]) => ({ date: d, records: r }))
})

const chartData = computed(() =>
  [...records.value].reverse().map(r => ({
    time: new Date(r.record_time + 'Z'),
    temperature: r.temperature,
    medicine: r.medicine
  }))
)

const tempRange = computed(() => {
  if (chartData.value.length === 0) return { min: 35.5, max: 42 }
  const temps = chartData.value.map(d => d.temperature)
  return { min: Math.max(34, Math.floor(Math.min(...temps) - 0.5)), max: Math.min(43, Math.ceil(Math.max(...temps) + 0.5)) }
})

const refLines = computed(() => {
  const { min, max } = tempRange.value
  const toY = (t) => chartPad.top + chartInnerH - ((t - min) / (max - min)) * chartInnerH
  return [{ temp: 37.3, y: toY(37.3), color: '#FAAD14', label: '37.3' }, { temp: 38.5, y: toY(38.5), color: '#FF4D4F', label: '38.5' }]
})

const chartPoints = computed(() => {
  const { min, max } = tempRange.value
  const d = chartData.value
  if (d.length === 0) return []
  return d.map((p, i) => {
    const x = chartPad.left + (i / Math.max(1, d.length - 1)) * chartInnerW
    const y = chartPad.top + chartInnerH - ((p.temperature - min) / (max - min)) * chartInnerH
    const c = p.temperature > 38.5 ? '#FF4D4F' : p.temperature >= 37.3 ? '#FAAD14' : '#52C41A'
    return { x, y, color: c }
  })
})

const linePoints = computed(() => chartPoints.value.map(p => `${p.x},${p.y}`).join(' '))
const medPts = computed(() => chartPoints.value.filter((_, i) => chartData.value[i].medicine).map(p => ({ ...p, label: chartData.value.find((_, j) => chartPoints.value[j] === p)?.medicine || '' })))

async function loadChildren() {
  try {
    const data = await api.getFamilyMembers()
    children.value = data.members.filter(m => m.is_child)
    if (children.value.length > 0) {
      if (!viewChildId.value) viewChildId.value = children.value[0].id
      if (!addChildId.value) addChildId.value = children.value[0].id
    }
  } catch (e) { /* 无声失败 */ }
}

async function loadViewData() {
  if (!viewChildId.value) return
  try {
    const [s, d] = await Promise.all([
      api.getFeverStatus(viewChildId.value),
      api.getFeverRecords(viewChildId.value, { page_size: 100 })
    ])
    status.value = s
    records.value = d.records || []
  } catch (e) { status.value = null; records.value = [] }
}

async function exportText() {
  if (!viewChildId.value) return
  try {
    const data = await api.exportFeverText(viewChildId.value)
    await navigator.clipboard.writeText(data.text)
    alert('已复制到剪贴板')
  } catch (e) { alert('复制失败') }
}

function getTempClass(t) {
  if (t > 38.5) return 'temp-high'
  if (t >= 37.3) return 'temp-low'
  return 'temp-normal'
}

onMounted(() => {
  initSpeech()
  loadChildren().then(() => { if (viewChildId.value) loadViewData() })
})
</script>

<style scoped>
.fever-page {
  padding-bottom: 20px;
  min-height: 100vh;
  background:
    radial-gradient(ellipse 600px 400px at 10% 20%, rgba(255,182,193,0.12) 0%, transparent 70%),
    radial-gradient(ellipse 500px 350px at 90% 60%, rgba(135,206,250,0.10) 0%, transparent 70%),
    radial-gradient(ellipse 400px 300px at 50% 85%, rgba(255,218,185,0.12) 0%, transparent 70%),
    linear-gradient(180deg, #fef9f4 0%, #fdf2f4 30%, #f5f0f8 60%, #f0f4fa 100%);
}

/* 录入区 */
.add-section {
  margin-bottom: 20px; position: relative;
  background: rgba(255,255,255,0.85);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255,182,193,0.2);
}
.section-header { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.baby-emoji { font-size: 28px; animation: bounce 2s infinite; }
@keyframes bounce { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
.save-toast {
  position: absolute; top: 14px; right: 20px;
  background: #52C41A; color: white; padding: 6px 16px;
  border-radius: 20px; font-size: 13px; font-weight: 600;
  animation: fadeInUp 0.3s ease; z-index: 10;
}
@keyframes fadeInUp { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.section-title { font-size: 20px; font-weight: 800; color: #5c4a6e; }

/* 语音按钮 */
.voice-row { text-align: center; margin: 16px 0; }
.mic-btn { display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 20px 50px; border: none; border-radius: 60px; cursor: pointer; transition: all 0.2s; background: linear-gradient(135deg, #FF6B6B, #FF8E8E); color: white; box-shadow: 0 4px 20px rgba(255,107,107,0.3); margin: 0 auto; }
.mic-btn:hover:not(:disabled) { transform: scale(1.04); }
.mic-btn:disabled { opacity: 0.3; cursor: not-allowed; }
.mic-btn.listening { background: linear-gradient(135deg, #E55A5A, #FF4444); animation: pulse 1.5s infinite; }
.mic-icon { font-size: 32px; }
.mic-text { font-size: 15px; font-weight: 600; }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(255,107,107,0.5); } 70% { box-shadow: 0 0 0 20px rgba(255,107,107,0); } 100% { box-shadow: 0 0 0 0 rgba(255,107,107,0); } }
.live-text { margin-top: 12px; padding: 10px 16px; background: #f0fff0; border-radius: 10px; font-size: 16px; color: #333; border: 1px solid #b7eb8f; display: inline-block; max-width: 100%; word-break: break-all; }
.voice-hint { margin-top: 12px; padding: 10px 18px; background: #f9f9f9; border-radius: 10px; font-size: 14px; color: #999; text-align: center; max-width: 400px; margin-left: auto; margin-right: auto; }
.voice-hint strong { color: #FF6B6B; }

/* 表单 */
.form-grid { display: flex; flex-direction: column; gap: 14px; }
.form-item label { display: block; font-size: 13px; color: #666; margin-bottom: 6px; }
.form-item input[type="number"],
.form-item input[type="text"],
.form-item input[type="time"] { width: 100%; padding: 10px 14px; border: 1px solid #ddd; border-radius: 10px; font-size: 15px; box-sizing: border-box; }

.temp-quick { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
.temp-chip { padding: 6px 14px; background: #f5f5f5; border: 1px solid #eee; border-radius: 14px; cursor: pointer; font-size: 14px; }
.temp-chip.active { background: #FFF5F5; border-color: #FF6B6B; color: #FF6B6B; font-weight: 600; }

.med-quick { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 8px; }
.med-chip { padding: 6px 14px; background: #f5f5f5; border: 1px solid #eee; border-radius: 14px; cursor: pointer; font-size: 13px; }
.med-chip.active { background: #FFF5F5; border-color: #FF6B6B; color: #FF6B6B; font-weight: 600; }

.sym-quick { display: flex; gap: 6px; flex-wrap: wrap; }
.sym-chip { padding: 6px 14px; background: #f5f5f5; border: 1px solid #eee; border-radius: 14px; cursor: pointer; font-size: 13px; }
.sym-chip.active { background: #FFF5F5; border-color: #FF6B6B; color: #FF6B6B; font-weight: 600; }

.form-time { display: flex; align-items: center; gap: 10px; }
.form-time input { flex: 1; }
.now-btn { padding: 8px 18px; background: #fff0f3; border: 1px solid #ffcdd2; border-radius: 10px; cursor: pointer; font-size: 13px; color: #e57373; font-weight: 600; }

.save-btn { width: 100%; margin-top: 18px; padding: 14px; background: linear-gradient(135deg, #ff9a9e, #fad0c4); color: #5c3040; border: none; border-radius: 14px; font-size: 17px; font-weight: 700; cursor: pointer; box-shadow: 0 4px 15px rgba(255,154,158,0.3); }
.save-btn:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(255,154,158,0.4); }
.save-btn:disabled { opacity: 0.5; cursor: not-allowed; }

/* 查看区 */
.card {
  background: rgba(255,255,255,0.85);
  backdrop-filter: blur(10px);
  border-radius: 20px;
  padding: 20px;
  margin-bottom: 15px;
  box-shadow: 0 4px 20px rgba(255,182,193,0.12);
  border: 1px solid rgba(255,182,193,0.15);
}

.status-card {
  background: linear-gradient(135deg, #ff9a9e 0%, #fad0c4 30%, #fbc2eb 60%, #a6c1ee 100%);
  color: #4a3040;
}
.status-baby { font-size: 14px; opacity: 0.7; margin-bottom: 4px; }
.status-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
.status-name { font-size: 18px; font-weight: 700; }
.status-trend { font-size: 13px; background: rgba(255,255,255,0.4); padding: 4px 14px; border-radius: 12px; color: #5c3040; }
.status-row { display: flex; justify-content: space-around; text-align: center; }
.status-item { display: flex; flex-direction: column; }
.status-value { font-size: 36px; font-weight: 800; }
.status-value.temp-high { color: #e74c3c; }
.status-value.temp-low { color: #e67e22; }
.status-value.temp-normal { color: #27ae60; }
.status-label { font-size: 12px; opacity: 0.6; margin-top: 4px; }

.chart-card { padding: 15px 20px; }
.chart-toggle { display: flex; justify-content: space-between; align-items: center; font-size: 16px; font-weight: 600; cursor: pointer; margin-bottom: 10px; }
.chart-container { width: 100%; overflow-x: auto; }
.fever-chart { width: 100%; height: auto; background: #1a1a2e; border-radius: 10px; }
.chart-legend { display: flex; gap: 16px; margin-top: 10px; font-size: 12px; color: #999; }
.legend-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; }

.records-card { padding: 15px 20px; }
.date-group { margin-bottom: 15px; }
.date-divider { font-size: 13px; color: #999; padding: 8px 0; border-bottom: 1px solid #f0f0f0; margin-bottom: 8px; }
.record-item { display: flex; justify-content: space-between; align-items: flex-start; padding: 10px 0; border-bottom: 1px solid #f8f8f8; }
.record-left { display: flex; align-items: center; gap: 14px; flex-shrink: 0; }
.record-time { font-size: 13px; color: #999; min-width: 44px; }
.record-temp { font-size: 22px; font-weight: 700; }
.record-temp.temp-high { color: #FF4D4F; }
.record-temp.temp-low { color: #FAAD14; }
.record-temp.temp-normal { color: #52C41A; }
.record-right { display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-end; }
.record-note { font-size: 12px; color: #999; }

.tag { display: inline-block; padding: 2px 10px; border-radius: 8px; font-size: 12px; }
.tag-red { background: #FFF1F0; color: #FF4D4F; }
.tag-orange { background: #FFFBE6; color: #FAAD14; }

.empty-state { text-align: center; padding: 60px 20px; color: #999; }
.empty-icon { font-size: 48px; margin-bottom: 12px; }

.export-section { text-align: center; margin-top: 10px; }
.export-btn { background: linear-gradient(135deg, #FF6B6B, #FF8E8E); color: white; border: none; border-radius: 25px; padding: 14px 40px; font-size: 15px; cursor: pointer; }
.export-btn:hover { transform: scale(1.03); }
</style>
