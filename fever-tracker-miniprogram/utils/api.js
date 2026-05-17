// API 请求封装
const BASE_URL = 'http://localhost:5000'; // 开发环境，生产环境改为正式域名

function request(endpoint, options = {}) {
  const token = wx.getStorageSync('token');

  return new Promise((resolve, reject) => {
    wx.request({
      url: `${BASE_URL}${endpoint}`,
      method: options.method || 'GET',
      header: {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {})
      },
      data: options.data,
      success(res) {
        if (res.statusCode === 401) {
          wx.removeStorageSync('token');
          const app = getApp();
          app.globalData.token = '';
          app.wechatLogin();
          reject(new Error('登录已过期，请重试'));
        } else if (res.statusCode >= 400) {
          const msg = (res.data && res.data.detail) ? res.data.detail : '请求失败';
          reject(new Error(msg));
        } else {
          resolve(res.data);
        }
      },
      fail(err) {
        wx.showToast({ title: '网络错误，请检查网络', icon: 'none' });
        reject(err);
      }
    });
  });
}

// 上传文件
function uploadFile(endpoint, filePath, name = 'audio') {
  const token = wx.getStorageSync('token');

  return new Promise((resolve, reject) => {
    wx.uploadFile({
      url: `${BASE_URL}${endpoint}`,
      filePath: filePath,
      name: name,
      header: {
        ...(token ? { 'Authorization': `Bearer ${token}` } : {})
      },
      success(res) {
        if (res.statusCode === 200) {
          try {
            resolve(JSON.parse(res.data));
          } catch (e) {
            reject(new Error('返回数据格式错误'));
          }
        } else {
          reject(new Error('上传失败'));
        }
      },
      fail(err) {
        wx.showToast({ title: '网络错误', icon: 'none' });
        reject(err);
      }
    });
  });
}

// --- 发烧记录 API ---

function addFeverRecord(data) {
  return request('/api/fever/records', { method: 'POST', data });
}

function getFeverRecords(childId, params = {}) {
  const query = Object.entries(params)
    .filter(([, v]) => v != null)
    .map(([k, v]) => `${k}=${encodeURIComponent(v)}`)
    .join('&');
  const qs = query ? `?${query}` : '';
  return request(`/api/fever/records/${childId}${qs}`);
}

function getFeverRecordDetail(childId, recordId) {
  return request(`/api/fever/records/${childId}/${recordId}`);
}

function updateFeverRecord(childId, recordId, data) {
  return request(`/api/fever/records/${childId}/${recordId}`, { method: 'PUT', data });
}

function deleteFeverRecord(childId, recordId) {
  return request(`/api/fever/records/${childId}/${recordId}`, { method: 'DELETE' });
}

function getFeverStatus(childId) {
  return request(`/api/fever/stats/${childId}/current`);
}

function getFeverChartData(childId, fromDate, toDate) {
  const params = {};
  if (fromDate) params.from_date = fromDate;
  if (toDate) params.to_date = toDate;
  const query = Object.entries(params)
    .map(([k, v]) => `${k}=${encodeURIComponent(v)}`)
    .join('&');
  return request(`/api/fever/stats/${childId}/chart${query ? '?' + query : ''}`);
}

function exportFeverText(childId) {
  return request(`/api/fever/records/${childId}/export-text`);
}

// 家庭成员
function getFamilyMembers() {
  return request('/api/family/members');
}

function addFamilyMember(data) {
  return request('/api/family/members', { method: 'POST', data });
}

module.exports = {
  request,
  uploadFile,
  addFeverRecord,
  getFeverRecords,
  getFeverRecordDetail,
  updateFeverRecord,
  deleteFeverRecord,
  getFeverStatus,
  getFeverChartData,
  exportFeverText,
  getFamilyMembers,
  addFamilyMember
};
