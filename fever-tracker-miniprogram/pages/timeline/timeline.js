const api = require('../../utils/api');
const timeUtils = require('../../utils/time-utils');

Page({
  data: {
    childId: '',
    childName: '',
    records: [],
    groupedRecords: [],
    status: null,
    showChart: true,
    chartImagePath: '',

    loading: true,
    refreshing: false
  },

  onLoad(options) {
    if (options.childId) {
      this.setData({ childId: options.childId });
    }
  },

  onShow() {
    if (this.data.childId) {
      this.loadData();
    }
  },

  async loadData() {
    this.setData({ loading: true });
    try {
      const [recordsRes, statusRes] = await Promise.all([
        api.getFeverRecords(this.data.childId, { page_size: 100 }),
        api.getFeverStatus(this.data.childId)
      ]);

      const grouped = timeUtils.groupByDate(recordsRes.records);
      const records = recordsRes.records;

      this.setData({
        childName: recordsRes.child_name,
        records,
        groupedRecords: grouped,
        status: statusRes,
        loading: false
      });

      // 在数据更新后绘制图表
      if (records.length > 0) {
        setTimeout(() => this.drawChart(), 300);
      }
    } catch (e) {
      this.setData({ loading: false });
      wx.showToast({ title: '加载失败: ' + e.message, icon: 'none' });
    }
  },

  async onPullDownRefresh() {
    this.setData({ refreshing: true });
    await this.loadData();
    this.setData({ refreshing: false });
    wx.stopPullDownRefresh();
  },

  // 图表区域：用canvas简单绘制温度折线
  toggleChart() {
    this.setData({ showChart: !this.data.showChart });
  },

  drawChart() {
    if (this.data.records.length === 0) return;

    const query = wx.createSelectorQuery().in(this);
    query.select('#tempChart').fields({ node: true, size: true }).exec((res) => {
      if (!res[0] || !res[0].node) return;
      const canvas = res[0].node;
      const ctx = canvas.getContext('2d');
      const dpr = wx.getSystemInfoSync().pixelRatio;
      const width = res[0].width;
      const height = res[0].height;
      canvas.width = width * dpr;
      canvas.height = height * dpr;
      ctx.scale(dpr, dpr);

      const records = [...this.data.records].reverse(); // 时间升序

      const padding = { top: 30, bottom: 30, left: 60, right: 20 };
      const chartW = width - padding.left - padding.right;
      const chartH = height - padding.top - padding.bottom;

      const temps = records.map(r => r.temperature);
      const minTemp = Math.min(35.5, Math.floor(Math.min(...temps)));
      const maxTemp = Math.max(42.0, Math.ceil(Math.max(...temps)));
      const tempRange = maxTemp - minTemp;

      // 背景
      ctx.fillStyle = '#1a1a2e';
      ctx.fillRect(0, 0, width, height);

      // 参考线（37.3低烧，38.5高烧）
      const drawRefLine = (temp, color, label) => {
        const y = padding.top + chartH - ((temp - minTemp) / tempRange) * chartH;
        ctx.strokeStyle = color;
        ctx.setLineDash([4, 4]);
        ctx.beginPath();
        ctx.moveTo(padding.left, y);
        ctx.lineTo(padding.left + chartW, y);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = color;
        ctx.font = '10px sans-serif';
        ctx.fillText(label, padding.left + 4, y - 4);
      };
      drawRefLine(37.3, '#FAAD14', '37.3');
      drawRefLine(38.5, '#FF4D4F', '38.5');

      // Y轴标注
      ctx.fillStyle = '#999';
      ctx.font = '10px sans-serif';
      for (let t = Math.ceil(minTemp); t <= Math.floor(maxTemp); t += 0.5) {
        const y = padding.top + chartH - ((t - minTemp) / tempRange) * chartH;
        ctx.fillText(`${t}`, padding.left - 30, y + 3);
      }

      // 折线
      if (records.length >= 2) {
        ctx.strokeStyle = '#FF6B6B';
        ctx.lineWidth = 2;
        ctx.lineJoin = 'round';
        ctx.lineCap = 'round';
        ctx.beginPath();
        records.forEach((r, i) => {
          const x = padding.left + (i / Math.max(1, records.length - 1)) * chartW;
          const y = padding.top + chartH - ((r.temperature - minTemp) / tempRange) * chartH;
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.stroke();

        // 数据点
        records.forEach((r, i) => {
          const x = padding.left + (i / Math.max(1, records.length - 1)) * chartW;
          const y = padding.top + chartH - ((r.temperature - minTemp) / tempRange) * chartH;
          const color = r.temperature > 38.5 ? '#FF4D4F' : r.temperature >= 37.3 ? '#FAAD14' : '#52C41A';

          ctx.fillStyle = '#1a1a2e';
          ctx.beginPath();
          ctx.arc(x, y, 6, 0, Math.PI * 2);
          ctx.fill();

          ctx.fillStyle = color;
          ctx.beginPath();
          ctx.arc(x, y, 4, 0, Math.PI * 2);
          ctx.fill();

          // 用药标注
          if (r.medicine) {
            ctx.fillStyle = '#FF6B6B';
            ctx.font = 'bold 9px sans-serif';
            ctx.fillText(`💊${r.medicine}`, x - 15, y - 10);
          }
        });
      }

      // 标题
      ctx.fillStyle = '#fff';
      ctx.font = 'bold 12px sans-serif';
      ctx.fillText(`${this.data.childName} 体温趋势`, padding.left, 18);
    });
  },

  // 详情
  goToDetail(e) {
    const recordId = e.currentTarget.dataset.id;
    wx.navigateTo({
      url: `/pages/detail/detail?childId=${this.data.childId}&recordId=${recordId}`
    });
  },

  // 导出
  async exportText() {
    wx.showLoading({ title: '生成中...' });
    try {
      const res = await api.exportFeverText(this.data.childId);
      wx.hideLoading();
      wx.setClipboardData({
        data: res.text,
        success: () => {
          wx.showToast({ title: '已复制到剪贴板', icon: 'success' });
        }
      });
    } catch (e) {
      wx.hideLoading();
      wx.showToast({ title: '导出失败', icon: 'none' });
    }
  },

  getTempClass(temp) {
    if (temp > 38.5) return 'temp-high';
    if (temp >= 37.3) return 'temp-low';
    return 'temp-normal';
  },

  getTrendText(trend) {
    const map = { rising: '上升中 ↑', falling: '下降中 ↓', stable: '稳定 →', unknown: '--' };
    return map[trend] || '--';
  }
});
