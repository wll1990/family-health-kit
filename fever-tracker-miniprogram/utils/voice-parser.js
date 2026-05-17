/**
 * 智能语音解析器 — 纯规则匹配，不依赖大模型
 *
 * 设计原则：
 *   - 所有模式独立匹配，顺序无关
 *   - 覆盖常见近义词、口语化表达
 *   - 宁可漏提（留给用户手动填）也不要提错
 */

// ---- 体温 ----
const TEMP_PATTERNS = [
  // 精确数字 + 度 + 小数
  (t) => { const m = t.match(/(\d{2})度(\d)/); return m && inRange(parseInt(m[1]) + parseInt(m[2]) / 10) },
  // 数字 + 点 + 小数
  (t) => { const m = t.match(/(\d{2})\.(\d)/); return m && inRange(parseInt(m[1]) + parseInt(m[2]) / 10) },
  // 数字 + 度半
  (t) => { const m = t.match(/(\d{2})度半/); return m && inRange(parseInt(m[1]) + 0.5) },
  // 数字 + 度（无小数）
  (t) => { const m = t.match(/(\d{2})度/); return m && inRange(parseInt(m[1])) },
  // 烧到/发烧 + 数字 + 度
  (t) => { const m = t.match(/[烧发]到(\d{2})度/); return m && inRange(parseInt(m[1])) },
  // 体温 + 数字
  (t) => { const m = t.match(/体温[^\d]*(\d{2})[\.点度](\d)?/); return m && inRange(parseInt(m[1]) + (m[2] ? parseInt(m[2]) / 10 : 0)) },
  // 量了 + 数字
  (t) => { const m = t.match(/量了[^\d]*(\d{2})[\.点度](\d)?/); return m && inRange(parseInt(m[1]) + (m[2] ? parseInt(m[2]) / 10 : 0)) },
  // 数字 + ℃（全角符号）
  (t) => { const m = t.match(/(\d{2})[\.点](\d)\s*[℃C]/); return m && inRange(parseInt(m[1]) + parseInt(m[2]) / 10) },
  // 三十七度五 / 三十九度二 / 三十八度 等中文数字
  (t) => { const m = t.match(/三十([七八九])度([零一二三四五六七八九]?)/); return m && inRange(30 + ({七:7,八:8,九:9}[m[1]]||0) + (m[2] ? cnDigit(m[2]) / 10 : 0)) },
  // 四十度
  (t) => { const m = t.match(/四十度([零一二三四五六七八九]?)/); return m && inRange(40 + (m[1] ? ({'一':1,'二':2,'三':3,'四':4,'五':5}[m[1]]||0) / 10 : 0)) },
  // 模糊表达
  (t) => /低烧/.test(t) ? 37.8 : null,
  (t) => /高烧/.test(t) ? 39.0 : null,
  (t) => /退烧/.test(t) ? 36.8 : null,
  (t) => /发烧/.test(t) ? 38.5 : null,
]

// ---- 用药 ----
const MEDICINE_MAP = [
  { name: '布洛芬', keys: ['布洛芬', '美林', '布洛芬混悬液'] },
  { name: '对乙酰氨基酚', keys: ['对乙酰', '泰诺林', '泰诺', '扑热息痛', '对乙酰氨基酚'] },
  { name: '退热栓', keys: ['退热栓', '退烧栓', '栓剂', '塞的药', '屁屁栓', '退热栓剂'] },
  { name: '退烧药', keys: ['退烧药', '退热药'] },
  { name: '小柴胡', keys: ['小柴胡'] },
  { name: '退热贴', keys: ['退热贴', '降温贴', '冰冰贴'] },
  { name: '吃了药', keys: ['吃了药', '喂了药', '给药'] },
]

// ---- 症状 ----
const SYMPTOM_MAP = [
  { name: '咳嗽', keys: ['咳嗽', '咳了', '干咳', '咳得', '咳醒', '有点咳', '咳'] },
  { name: '流鼻涕', keys: ['流鼻涕', '鼻塞', '鼻涕', '鼻子不通', '不通气', '流鼻水', '鼻子堵'] },
  { name: '精神不佳', keys: ['精神不好', '没精神', '蔫', '嗜睡', '犯困', '没劲', '没力', '打蔫', '软绵绵', '没力气', '老想睡'] },
  { name: '食欲不振', keys: ['没胃口', '不吃', '不吃饭', '不吃奶', '不爱吃', '食欲不振', '不想吃', '吃不下', '没食欲'] },
  { name: '腹泻', keys: ['拉肚子', '腹泻', '拉稀', '拉水', '稀便', '水样便'] },
  { name: '呕吐', keys: ['吐了', '呕吐', '恶心', '干呕', '吐奶', '作呕'] },
  { name: '哭闹', keys: ['哭闹', '一直哭', '闹人', '哭', '闹', '吵闹', '不安'] },
  { name: '出汗', keys: ['出汗', '退烧出汗', '冒汗', '发汗', '一身汗'] },
  { name: '喉咙痛', keys: ['喉咙痛', '嗓子疼', '嗓子痛', '喉咙不舒服'] },
  { name: '身上烫', keys: ['身上烫', '额头烫', '全身烫', '身体发烫'] },
  { name: '打喷嚏', keys: ['打喷嚏', '喷嚏'] },
  { name: '没尿', keys: ['没尿', '尿少', '不尿', '尿黄'] },
]

// ---- 时间 ----
function parseTimeOffset(text) {
  const now = new Date()

  // 精确时间：凌晨/夜里/早上/下午 X点
  const hourMatch = text.match(/(凌晨|夜里|半夜|晚上|早上|早晨|上午|下午|中午)?(\d{1,2})点(\d{1,2})?分?/)
  if (hourMatch) {
    let hour = parseInt(hourMatch[2])
    const prefix = hourMatch[1] || ''
    if (prefix.includes('下午') && hour < 12) hour += 12
    if (prefix.includes('中午') && hour < 12) hour += 12
    if ((prefix.includes('凌晨') || prefix.includes('夜里') || prefix.includes('半夜')) && hour >= 8) {
      // 凌晨时间如凌晨1点，保持原hour
    }
    const min = hourMatch[3] ? parseInt(hourMatch[3]) : 0
    const target = new Date(now)
    target.setHours(hour, min, 0, 0)
    if (target > now) target.setDate(target.getDate() - 1)
    return Math.round((now - target) / 60000)
  }

  // 相对时间
  if (/(\d+)个半?小时前/.test(text)) return parseInt(text.match(/(\d+)个半?小时前/)[1]) * 60
  if (/半小时前/.test(text)) return 30
  if (/(\d+)分钟前/.test(text)) return parseInt(text.match(/(\d+)分钟前/)[1])
  if (/刚才|刚刚|现在|才量的|刚量的/.test(text)) return 0
  if (/昨晚|昨天晚上/.test(text)) return 8 * 60  // 默认昨晚8点
  if (/今天早上|今天早晨/.test(text)) return estimateFromNow(now, 7, 0)
  if (/今天上午/.test(text)) return estimateFromNow(now, 9, 0)
  if (/今天下午/.test(text)) return estimateFromNow(now, 15, 0)
  if (/今天晚上/.test(text)) return estimateFromNow(now, 20, 0)

  return 0
}

function estimateFromNow(now, h, m) {
  const target = new Date(now)
  target.setHours(h, m, 0, 0)
  if (target > now) target.setDate(target.getDate() - 1)
  return Math.round((now - target) / 60000)
}

// ---- 工具 ----
function inRange(v) { return v >= 34 && v <= 43 ? v : null }

function cnDigit(c) {
  const map = { '零':0,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9 }
  return map[c] ?? 0
}

// ---- 主入口 ----
function parseFeverVoice(text) {
  const result = {
    temperature: null,
    medicine: null,
    symptoms: [],
    timeOffsetMinutes: 0,
    notes: text,
    confidence: 0
  }

  if (!text || !text.trim()) return result

  const t = text.trim()

  // 1. 体温（所有模式都试一遍，找第一个匹配的）
  for (const pattern of TEMP_PATTERNS) {
    const val = pattern(t)
    if (val !== null && val !== undefined) {
      result.temperature = val
      result.confidence += val >= 38.5 || val <= 37.2 ? 0.35 : 0.2
      break
    }
  }

  // 2. 用药（所有药都检查，取第一个匹配的）
  for (const med of MEDICINE_MAP) {
    for (const kw of med.keys) {
      if (t.includes(kw)) {
        result.medicine = med.name
        if (med.name !== '吃了药' && med.name !== '退烧药') {
          result.confidence += 0.25
        } else {
          result.confidence += 0.1
        }
        break
      }
    }
    if (result.medicine) break
  }

  // 3. 症状（所有症状独立检查，可以多选）
  for (const sym of SYMPTOM_MAP) {
    for (const kw of sym.keys) {
      if (t.includes(kw)) {
        if (!result.symptoms.includes(sym.name)) {
          result.symptoms.push(sym.name)
        }
        result.confidence += 0.08
        break
      }
    }
  }

  // 4. 时间偏移
  result.timeOffsetMinutes = parseTimeOffset(t)
  if (result.timeOffsetMinutes > 0) {
    result.confidence += 0.05
  }

  return result
}

module.exports = { parse: parseFeverVoice, getRecordTime }
