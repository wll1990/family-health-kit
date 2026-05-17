// 宝宝发烧记录 - 微信小程序入口
const api = require('./utils/api');

App({
  globalData: {
    token: '',
    userInfo: null,
    currentChildId: '', // 上次选择的孩子
    children: []
  },

  onLaunch() {
    // 检查存储的 token
    const token = wx.getStorageSync('token');
    if (token) {
      this.globalData.token = token;
      this.loadUserInfo();
    } else {
      this.wechatLogin();
    }
  },

  wechatLogin() {
    wx.showLoading({ title: '登录中...', mask: true });
    wx.login({
      success: (res) => {
        if (res.code) {
          api.request('/api/auth/wechat-login', {
            method: 'POST',
            data: { code: res.code }
          }).then((data) => {
            this.globalData.token = data.token;
            this.globalData.userInfo = data.user;
            wx.setStorageSync('token', data.token);
            this.loadFamilyMembers();
            wx.hideLoading();
          }).catch((err) => {
            wx.hideLoading();
            wx.showToast({ title: '登录失败: ' + err.message, icon: 'none' });
          });
        }
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({ title: '微信登录失败，请重试', icon: 'none' });
      }
    });
  },

  loadUserInfo() {
    api.request('/api/user/me').then((data) => {
      this.globalData.userInfo = data;
      this.loadFamilyMembers();
    }).catch(() => {
      // Token expired, re-login
      wx.removeStorageSync('token');
      this.globalData.token = '';
      this.wechatLogin();
    });
  },

  loadFamilyMembers() {
    api.request('/api/family/members').then((data) => {
      this.globalData.children = data.members.filter(m => m.is_child);
      if (this.globalData.children.length > 0 && !this.globalData.currentChildId) {
        this.globalData.currentChildId = this.globalData.children[0].id;
      }
    }).catch(() => {});
  }
});
