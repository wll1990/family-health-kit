const api = require('../../utils/api');

Page({
  data: {
    name: '',
    gender: 'unknown',
    birthDate: '',
    saving: false
  },

  onNameInput(e) {
    this.setData({ name: e.detail.value });
  },

  selectGender(e) {
    this.setData({ gender: e.currentTarget.dataset.gender });
  },

  onDateChange(e) {
    this.setData({ birthDate: e.detail.value });
  },

  async save() {
    if (!this.data.name.trim()) {
      wx.showToast({ title: '请输入宝宝名字', icon: 'none' });
      return;
    }

    this.setData({ saving: true });
    try {
      await api.addFamilyMember({
        name: this.data.name.trim(),
        is_child: true,
        daily_goal: 1200,
        cup_size: 200
      });

      wx.showToast({ title: '添加成功', icon: 'success' });

      // 刷新全局数据
      const app = getApp();
      app.loadFamilyMembers();

      setTimeout(() => wx.navigateBack(), 1500);
    } catch (e) {
      this.setData({ saving: false });
      wx.showToast({ title: '添加失败: ' + e.message, icon: 'none' });
    }
  }
});
