const API_BASE = '/api'

let token = localStorage.getItem('hydroremind_token')

function setToken(newToken) {
  token = newToken
  localStorage.setItem('hydroremind_token', newToken)
}

async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`
  const headers = {
    'Content-Type': 'application/json'
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const response = await fetch(url, {
    method: options.method || 'GET',
    headers,
    body: options.body ? JSON.stringify(options.body) : null
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || data.error || '请求失败')
  }

  return data
}

export default {
  setToken,
  
  async login(email, password) {
    return await request('/auth/login', {
      method: 'POST',
      body: { email, password }
    })
  },

  async register(name, email, password) {
    return await request('/auth/register', {
      method: 'POST',
      body: { name, email, password }
    })
  },

  async getUser() {
    return await request('/user/me')
  },

  async getTodayRecords(userId = null) {
    let url = '/records/today'
    if (userId) {
      url += `?user_id=${userId}`
    }
    return await request(url)
  },

  async addRecord(amount, userId = null) {
    const body = { amount }
    if (userId) {
      body.user_id = userId
    }
    return await request('/records', {
      method: 'POST',
      body
    })
  },

  async deleteRecord(id) {
    return await request(`/records/${id}`, {
      method: 'DELETE'
    })
  },

  async getDateRecords(date, userId = null) {
    let url = `/records/date?date=${date}`
    if (userId) {
      url += `&user_id=${userId}`
    }
    return await request(url)
  },

  async getOverview(userId = null) {
    let url = '/stats/overview'
    if (userId) {
      url += `?user_id=${userId}`
    }
    return await request(url)
  },

  async getWeeklyStats(userId = null) {
    let url = '/stats/weekly'
    if (userId) {
      url += `?user_id=${userId}`
    }
    return await request(url)
  },

  async getMonthlyStats(year, month, userId = null) {
    let url = `/stats/monthly?year=${year}&month=${month}`
    if (userId) {
      url += `&user_id=${userId}`
    }
    return await request(url)
  },

  async createFamily(name) {
    return await request('/family/group', {
      method: 'POST',
      body: { name }
    })
  },

  async joinFamily(inviteCode) {
    return await request('/family/join', {
      method: 'POST',
      body: { invite_code: inviteCode }
    })
  },

  async getFamilyMembers() {
    return await request('/family/members')
  },

  async addFamilyMember(name, isChild = false, dailyGoal = 1500, cupSize = 200) {
    return await request('/family/members', {
      method: 'POST',
      body: { name, is_child: isChild, daily_goal: dailyGoal, cup_size: cupSize }
    })
  },

  // --- 发烧记录 ---

  async addFeverRecord(data) {
    return await request('/fever/records', {
      method: 'POST',
      body: data
    })
  },

  async getFeverRecords(childId, params = {}) {
    const query = Object.entries(params)
      .filter(([, v]) => v != null)
      .map(([k, v]) => `${k}=${encodeURIComponent(v)}`)
      .join('&')
    return await request(`/fever/records/${childId}${query ? '?' + query : ''}`)
  },

  async getFeverStatus(childId) {
    return await request(`/fever/stats/${childId}/current`)
  },

  async getFeverChartData(childId, fromDate, toDate) {
    const params = []
    if (fromDate) params.push(`from_date=${encodeURIComponent(fromDate)}`)
    if (toDate) params.push(`to_date=${encodeURIComponent(toDate)}`)
    const qs = params.length ? '?' + params.join('&') : ''
    return await request(`/fever/stats/${childId}/chart${qs}`)
  },

  async exportFeverText(childId) {
    return await request(`/fever/records/${childId}/export-text`)
  }
}