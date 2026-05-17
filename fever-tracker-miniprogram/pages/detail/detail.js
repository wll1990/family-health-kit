const api = require('../../utils/api');
const timeUtils = require('../../utils/time-utils');

Page({
  data: {
    childId: '',
    recordId: '',
    record: null,
    loading: true,
    editing: false,
    editTemp: '',
    editMedicine: '',
    editSymptoms: '',
    editNotes: '',
    editTime: ''
  },

  onLoad(options) {
    this.setData({
      childId: options.childId || '',
      recordId: options.recordId || ''
    });
    this.loadRecord();
  },

  async loadRecord() {
    try {
      const record = await api.getFeverRecordDetail(this.data.childId, this.data.recordId);
      record.recordTimeStr = timeUtils.formatDateTime(record.record_time);
      record.tempClass = this.getTempClass(record.temperature);

      this.setData({
        record,
        loading: false
      });
    } catch (e) {
      this.setData({ loading: false });
      wx.showToast({ title: '加载失败', icon: 'none' });
    }
  },

  startEdit() {
    const r = this.data.record;
    this.setData({
      editing: true,
      editTemp: String(r.temperature),
      editMedicine: r.medicine || '',
      editSymptoms: r.symptoms || '',
      editNotes: r.notes || '',
      editTime: timeUtils.formatTime(new Date(r.record_time))
    });
  },

  cancelEdit() {
    this.setData({ editing: false });
  },

  async saveEdit() {
    const temp = parseFloat(this.data.editTemp);
    if (isNaN(temp) || temp < 34 || temp > 43) {
      wx.showToast({ title: '体温范围34-43', icon: 'none' });
      return;
    }

    wx.showLoading({ title: '保存中...' });
    try {
      const recordTime = new Date(this.data.record.record_time);
      const [h, m] = this.data.editTime.split(':').map(n => parseInt(n));
      recordTime.setHours(h, m, 0, 0);

      await api.updateFeverRecord(this.data.childId, this.data.recordId, {
        temperature: temp,
        record_time: recordTime.toISOString(),
        medicine: this.data.editMedicine || null,
        symptoms: this.data.editSymptoms || null,
        notes: this.data.editNotes || null
      });
      wx.hideLoading();
      wx.showToast({ title: '更新成功', icon: 'success' });
      this.setData({ editing: false });
      this.loadRecord();
    } catch (e) {
      wx.hideLoading();
      wx.showToast({ title: '保存失败', icon: 'none' });
    }
  },

  deleteRecord() {
    wx.showModal({
      title: '确认删除',
      content: '删除后无法恢复',
      confirmColor: '#FF4D4F',
      success: async (res) => {
        if (res.confirm) {
          try {
            await api.deleteFeverRecord(this.data.childId, this.data.recordId);
            wx.showToast({ title: '已删除', icon: 'success' });
            setTimeout(() => wx.navigateBack(), 1500);
          } catch (e) {
            wx.showToast({ title: '删除失败', icon: 'none' });
          }
        }
      }
    });
  },

  getTempClass(temp) {
    if (temp > 38.5) return 'temp-high';
    if (temp >= 37.3) return 'temp-low';
    return 'temp-normal';
  },

  onTempEditInput(e) { this.setData({ editTemp: e.detail.value }); },
  onMedEditInput(e) { this.setData({ editMedicine: e.detail.value }); },
  onSymEditInput(e) { this.setData({ editSymptoms: e.detail.value }); },
  onNotesEditInput(e) { this.setData({ editNotes: e.detail.value }); },
  onTimeEditChange(e) { this.setData({ editTime: e.detail.value }); }
});
