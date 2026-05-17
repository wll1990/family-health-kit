const api = require('../../utils/api');
const timeUtils = require('../../utils/time-utils');

Page({
  data: {
    children: [],
    loading: true
  },

  onShow() {
    this.loadChildren();
  },

  async loadChildren() {
    this.setData({ loading: true });
    try {
      const data = await api.getFamilyMembers();
      const children = data.members.filter(m => m.is_child);

      // 获取每个孩子的最新体温状态
      const childrenWithStatus = await Promise.all(
        children.map(async (child) => {
          try {
            const status = await api.getFeverStatus(child.id);
            return {
              ...child,
              latestTemp: status.latest_temperature,
              hasFever: status.has_active_fever,
              feverTrend: status.trend,
              totalRecords: status.total_records
            };
          } catch (e) {
            return {
              ...child,
              latestTemp: null,
              hasFever: false,
              feverTrend: 'unknown',
              totalRecords: 0
            };
          }
        })
      );

      this.setData({ children: childrenWithStatus, loading: false });
    } catch (e) {
      this.setData({ loading: false });
      if (e.message.includes('未加入任何家庭组')) {
        wx.showModal({
          title: '提示',
          content: '请先在网页版创建家庭并添加宝宝',
          showCancel: false
        });
      }
    }
  },

  getTempClass(temp) {
    if (temp == null) return 'temp-normal';
    if (temp > 38.5) return 'temp-high';
    if (temp >= 37.3) return 'temp-low';
    return 'temp-normal';
  },

  getTempBgClass(temp) {
    if (temp == null) return 'temp-bg-normal';
    if (temp > 38.5) return 'temp-bg-high';
    if (temp >= 37.3) return 'temp-bg-low';
    return 'temp-bg-normal';
  },

  getTempStatusText(temp) {
    if (temp == null) return '暂无记录';
    if (temp > 38.5) return `${temp}°C · 高烧`;
    if (temp >= 37.3) return `${temp}°C · 低烧`;
    return `${temp}°C · 正常`;
  },

  goToTimeline(e) {
    const childId = e.currentTarget.dataset.id;
    wx.navigateTo({ url: `/pages/timeline/timeline?childId=${childId}` });
  },

  goToRecord(e) {
    const childId = e.currentTarget.dataset.id;
    const app = getApp();
    app.globalData.currentChildId = childId;
    wx.switchTab({ url: '/pages/record/record' });
  },

  goToAddChild() {
    wx.navigateTo({ url: '/pages/child-edit/child-edit' });
  }
});
