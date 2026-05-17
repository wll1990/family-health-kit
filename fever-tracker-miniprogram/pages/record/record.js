const api = require('../../utils/api');
const voiceParser = require('../../utils/voice-parser');

Page({
  data: {
    children: [],
    selectedChildId: '',
    selectedChildName: '',
    selectedChildIndex: 0,
    showChildPicker: false,

    // 录音状态
    isRecording: false,
    recordSeconds: 0,
    recordTimer: null,
    hasRecordPermission: false,

    // 语音识别结果
    voiceMode: false,
    voiceText: '',
    parsedResult: null,
    parsing: false,

    // 手动表单
    temperature: '',
    medicine: '',
    symptoms: [],
    notes: '',
    recordTime: '',

    // 快捷选择
    tempPresets: ['36.5', '37.0', '37.5', '38.0', '38.5', '39.0', '39.5', '40.0'],
    medicinePresets: [
      { name: '美林(布洛芬)', value: '布洛芬' },
      { name: '泰诺林', value: '对乙酰氨基酚' },
      { name: '退热栓', value: '退热栓' },
      { name: '其他', value: '' }
    ],
    symptomOptions: [
      { name: '咳嗽', checked: false },
      { name: '流鼻涕', checked: false },
      { name: '精神不佳', checked: false },
      { name: '食欲不振', checked: false },
      { name: '腹泻', checked: false },
      { name: '呕吐', checked: false }
    ],

    saving: false
  },

  onLoad() {
    this.recorderManager = wx.getRecorderManager();
    this.initRecorderEvents();
    this.checkRecordPermission();
  },

  onShow() {
    this.loadChildren();
    const app = getApp();
    if (app.globalData.currentChildId) {
      this.setData({ selectedChildId: app.globalData.currentChildId });
    }
    // 默认时间设为现在
    this.setData({ recordTime: this.formatTimeStr(new Date()) });
  },

  onHide() {
    this.stopRecording();
  },

  onUnload() {
    this.stopRecording();
    if (this.data.recordTimer) clearInterval(this.data.recordTimer);
  },

  // --- 孩子选择 ---
  async loadChildren() {
    try {
      const data = await api.getFamilyMembers();
      const children = data.members.filter(m => m.is_child);
      const app = getApp();
      const currentId = app.globalData.currentChildId;

      let selectedIndex = 0;
      if (currentId) {
        const idx = children.findIndex(c => c.id === currentId);
        if (idx >= 0) selectedIndex = idx;
      }

      this.setData({
        children,
        selectedChildId: children[selectedIndex] ? children[selectedIndex].id : '',
        selectedChildName: children[selectedIndex] ? children[selectedIndex].name : '',
        selectedChildIndex: selectedIndex
      });
    } catch (e) {
      wx.showToast({ title: '加载宝宝列表失败', icon: 'none' });
    }
  },

  toggleChildPicker() {
    this.setData({ showChildPicker: !this.data.showChildPicker });
  },

  selectChild(e) {
    const idx = e.currentTarget.dataset.index;
    const child = this.data.children[idx];
    const app = getApp();
    app.globalData.currentChildId = child.id;
    this.setData({
      selectedChildId: child.id,
      selectedChildName: child.name,
      selectedChildIndex: idx,
      showChildPicker: false
    });
  },

  // --- 录音 ---
  checkRecordPermission() {
    wx.getSetting({
      success: (res) => {
        this.setData({ hasRecordPermission: !!res.authSetting['scope.record'] });
      }
    });
  },

  requestRecordPermission() {
    wx.authorize({
      scope: 'scope.record',
      success: () => {
        this.setData({ hasRecordPermission: true });
        wx.showToast({ title: '麦克风已就绪', icon: 'success' });
      },
      fail: () => {
        wx.showModal({
          title: '需要麦克风权限',
          content: '请在设置中开启麦克风权限，以便使用语音记录功能',
          confirmText: '去设置',
          success: (res) => {
            if (res.confirm) wx.openSetting();
          }
        });
      }
    });
  },

  initRecorderEvents() {
    // 录音开始
    this.recorderManager.onStart(() => {
      this.setData({ isRecording: true, recordSeconds: 0 });
      const timer = setInterval(() => {
        this.setData({ recordSeconds: this.data.recordSeconds + 1 });
      }, 1000);
      this.setData({ recordTimer: timer });
    });

    // 录音停止
    this.recorderManager.onStop((res) => {
      this.setData({ isRecording: false });
      if (this.data.recordTimer) {
        clearInterval(this.data.recordTimer);
        this.setData({ recordTimer: null });
      }
      if (res.tempFilePath) {
        this.processVoiceRecording(res.tempFilePath);
      }
    });

    // 录音错误
    this.recorderManager.onError((res) => {
      this.setData({ isRecording: false });
      if (this.data.recordTimer) clearInterval(this.data.recordTimer);
      wx.showToast({ title: '录音失败，请重试', icon: 'none' });
    });
  },

  startRecording() {
    if (!this.data.selectedChildId) {
      wx.showToast({ title: '请先选择宝宝', icon: 'none' });
      return;
    }
    if (!this.data.hasRecordPermission) {
      this.requestRecordPermission();
      return;
    }
    wx.vibrateShort({ type: 'light' });
    this.recorderManager.start({
      format: 'mp3',
      sampleRate: 16000,
      numberOfChannels: 1,
      encodeBitRate: 48000,
      duration: 60000
    });
  },

  stopRecording() {
    if (this.data.isRecording) {
      wx.vibrateShort({ type: 'light' });
      this.recorderManager.stop();
    }
  },

  // --- 语音处理 ---
  async processVoiceRecording(tempFilePath) {
    wx.showLoading({ title: '识别中...' });

    // MVP方案：将文字输入区域展示给用户，用户可以直接说出内容后手动输入文字，解析器自动提取
    // 当后端配置了腾讯云ASR后，可以替换为真实语音识别
    this.setData({
      voiceMode: true,
      voiceText: '',
      parsing: false
    });
    wx.hideLoading();

    // 提示用户手动输入听到的内容
    wx.showToast({ title: '请在下方输入您说的话', icon: 'none', duration: 2000 });
  },

  // 用户输入语音文字后解析
  onVoiceTextInput(e) {
    const text = e.detail.value;
    this.setData({ voiceText: text });

    if (text.length > 0) {
      const parsed = voiceParser.parse(text);
      this.setData({
        parsedResult: parsed,
        // 自动填充表单
        temperature: parsed.temperature != null ? String(parsed.temperature) : this.data.temperature,
        medicine: parsed.medicine || this.data.medicine,
        symptoms: parsed.symptoms.length > 0 ? parsed.symptoms : this.data.symptoms,
        notes: parsed.notes || ''
      });

      // 更新症状勾选
      if (parsed.symptoms.length > 0) {
        const symptomOptions = this.data.symptomOptions.map(s => ({
          ...s,
          checked: parsed.symptoms.includes(s.name)
        }));
        this.setData({ symptomOptions });
      }

      // 时间偏移
      if (parsed.timeOffsetMinutes > 0) {
        const recordTime = voiceParser.getRecordTime(parsed);
        this.setData({ recordTime: this.formatTimeStr(recordTime) });
      }
    } else {
      this.setData({ parsedResult: null });
    }
  },

  dismissVoiceMode() {
    this.setData({
      voiceMode: false,
      voiceText: '',
      parsedResult: null
    });
  },

  confirmParsedResult() {
    wx.showToast({ title: '已填入下方表单，确认后保存', icon: 'success' });
    this.dismissVoiceMode();
  },

  // --- 手动表单 ---
  selectTempPreset(e) {
    this.setData({ temperature: e.currentTarget.dataset.temp });
  },

  onTempInput(e) {
    this.setData({ temperature: e.detail.value });
  },

  selectMedicine(e) {
    const med = e.currentTarget.dataset.med;
    if (med === '') {
      // "其他" - 弹出输入框
      this.setData({ medicine: '' });
    } else {
      this.setData({ medicine: med });
    }
  },

  onMedicineInput(e) {
    this.setData({ medicine: e.detail.value });
  },

  toggleSymptom(e) {
    const index = e.currentTarget.dataset.index;
    const symptomOptions = [...this.data.symptomOptions];
    symptomOptions[index].checked = !symptomOptions[index].checked;
    const symptoms = symptomOptions.filter(s => s.checked).map(s => s.name);
    this.setData({ symptomOptions, symptoms });
  },

  onNotesInput(e) {
    this.setData({ notes: e.detail.value });
  },

  onTimeChange(e) {
    this.setData({ recordTime: e.detail.value });
  },

  setToNow() {
    this.setData({ recordTime: this.formatTimeStr(new Date()) });
  },

  // --- 保存 ---
  async saveRecord() {
    if (!this.data.selectedChildId) {
      wx.showToast({ title: '请选择宝宝', icon: 'none' });
      return;
    }
    const temp = parseFloat(this.data.temperature);
    if (isNaN(temp) || temp < 34 || temp > 43) {
      wx.showToast({ title: '请输入有效的体温(34-43°C)', icon: 'none' });
      return;
    }

    this.setData({ saving: true });

    try {
      const now = new Date();
      const [h, m] = this.data.recordTime.split(':').map(n => parseInt(n));
      const recordTime = new Date(now.getFullYear(), now.getMonth(), now.getDate(), h, m);
      const recordTimeStr = recordTime.toISOString();

      await api.addFeverRecord({
        user_id: this.data.selectedChildId,
        temperature: temp,
        record_time: recordTimeStr,
        medicine: this.data.medicine || null,
        symptoms: this.data.symptoms.join(',') || null,
        notes: this.data.notes || null,
        voice_text: this.data.voiceText || null,
        record_type: this.data.voiceText ? 'voice' : 'manual'
      });

      wx.vibrateShort({ type: 'heavy' });
      wx.showToast({ title: '记录成功', icon: 'success' });

      // 重置表单
      this.setData({
        temperature: '',
        medicine: '',
        symptoms: [],
        notes: '',
        voiceText: '',
        voiceMode: false,
        parsedResult: null,
        symptomOptions: this.data.symptomOptions.map(s => ({ ...s, checked: false })),
        saving: false
      });
      this.setData({ recordTime: this.formatTimeStr(new Date()) });
    } catch (e) {
      this.setData({ saving: false });
      wx.showToast({ title: '保存失败: ' + e.message, icon: 'none' });
    }
  },

  formatTimeStr(date) {
    const h = String(date.getHours()).padStart(2, '0');
    const m = String(date.getMinutes()).padStart(2, '0');
    return `${h}:${m}`;
  }
});
