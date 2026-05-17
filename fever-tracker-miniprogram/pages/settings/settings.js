const app = getApp();

Page({
  data: {
    userInfo: null,
    children: []
  },

  onShow() {
    const userInfo = app.globalData.userInfo;
    const children = app.globalData.children || [];
    this.setData({ userInfo, children });
  },

  goToTimeline(e) {
    const childId = e.currentTarget.dataset.id;
    wx.navigateTo({ url: `/pages/timeline/timeline?childId=${childId}` });
  },

  goToAddChild() {
    wx.navigateTo({ url: '/pages/child-edit/child-edit' });
  },

  about() {
    wx.showModal({
      title: '宝宝发烧记录',
      content: '一款帮助父母记录孩子发烧情况的微信小程序。\n\n功能：\n• 语音快速录入体温和用药\n• 体温趋势图表\n• 数据导出分享给医生\n\nv1.0.0',
      showCancel: false
    });
  }
});
