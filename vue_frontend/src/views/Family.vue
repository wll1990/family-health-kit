<template>
  <div class="family-page">
    <div v-if="!authStore.currentUser?.family_id" class="no-family-section">
      <div class="family-illustration">👨‍👩‍👧‍👦</div>
      <h2 class="section-title">创建或加入家庭组</h2>
      <p class="section-desc">与家人一起记录饮水习惯，互相鼓励，共同健康</p>
      
      <div class="action-buttons">
        <button class="btn btn-primary" @click="showCreateModal = true">创建家庭组</button>
        <button class="btn btn-secondary" @click="showJoinModal = true">加入家庭组</button>
      </div>
    </div>
    
    <div v-else class="has-family-section">
      <div class="family-header">
        <h2 class="section-title">我的家庭</h2>
        <button class="btn btn-outline" @click="showInviteModal = true">邀请成员</button>
      </div>
      
      <div class="family-members-list">
        <div
          v-for="member in familyMembers"
          :key="member.id"
          class="member-card"
        >
          <span class="member-avatar">{{ getAvatar(member.id) }}</span>
          <div class="member-info">
            <div class="member-name">
              {{ member.name }}
              <span v-if="member.id === authStore.currentUser?.id" class="self-badge">(我)</span>
              <span v-if="member.role === 'admin'" class="admin-badge">管理员</span>
            </div>
            <div class="member-details">
              <span v-if="member.is_child">👶 儿童</span>
              <span class="daily-goal">目标: {{ member.daily_goal }}ml</span>
            </div>
          </div>
        </div>
      </div>

      <div v-if="authStore.currentUser?.role === 'admin'" class="add-member-section">
        <h3 class="section-title">添加家庭成员</h3>
        <div class="add-member-form">
          <div class="form-row">
            <input v-model="newMember.name" placeholder="成员名称" class="name-input" />
            <label class="child-toggle">
              <input type="checkbox" v-model="newMember.isChild" />
              <span>👶 儿童</span>
            </label>
          </div>
          <div class="form-row">
            <div class="goal-input-wrap">
              <span class="input-label">每日目标</span>
              <input v-model.number="newMember.dailyGoal" type="number" min="500" max="5000" />
              <span class="unit">ml</span>
            </div>
          </div>
          <button class="btn btn-primary" @click="addMember" :disabled="!newMember.name">
            ➕ 添加成员
          </button>
        </div>
      </div>

      <button class="btn btn-danger" @click="showLeaveModal = true">退出家庭组</button>
    </div>
    
    <div v-if="showCreateModal" class="modal-overlay" @click.self="showCreateModal = false">
      <div class="modal-content">
        <h3>创建家庭组</h3>
        <div class="form-group">
          <label>家庭名称</label>
          <input v-model="familyName" placeholder="输入家庭名称" />
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showCreateModal = false">取消</button>
          <button class="btn btn-primary" @click="createFamily">创建</button>
        </div>
      </div>
    </div>
    
    <div v-if="showJoinModal" class="modal-overlay" @click.self="showJoinModal = false">
      <div class="modal-content">
        <h3>加入家庭组</h3>
        <div class="form-group">
          <label>邀请码</label>
          <input v-model="inviteCode" placeholder="输入邀请码" />
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showJoinModal = false">取消</button>
          <button class="btn btn-primary" @click="joinFamily">加入</button>
        </div>
      </div>
    </div>
    
    <div v-if="showInviteModal" class="modal-overlay" @click.self="showInviteModal = false">
      <div class="modal-content">
        <h3>邀请家人加入</h3>
        <div class="invite-code-display">
          <span class="code-label">您的邀请码</span>
          <span class="code-value">{{ inviteCodeValue }}</span>
          <button class="copy-btn" @click="copyInviteCode">复制</button>
        </div>
        <p class="invite-hint">让家人在"加入家庭组"页面输入此邀请码</p>
        <div class="modal-actions">
          <button class="btn btn-primary" @click="showInviteModal = false">确定</button>
        </div>
      </div>
    </div>
    
    <div v-if="showToast" class="toast" :class="toastType">
      {{ toastMessage }}
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/services/api'

const authStore = useAuthStore()

const familyMembers = computed(() => authStore.familyMembers)

const showCreateModal = ref(false)
const showJoinModal = ref(false)
const showInviteModal = ref(false)
const showLeaveModal = ref(false)

const familyName = ref('')
const inviteCode = ref('')
const inviteCodeValue = ref('')

const newMember = ref({
  name: '',
  isChild: false,
  dailyGoal: 1500
})

const showToast = ref(false)
const toastMessage = ref('')
const toastType = ref('success')

function getAvatar(userId) {
  const avatars = ['👨', '👩', '👧', '👦', '👴', '👵']
  const hash = String(userId).split('').reduce((acc, char) => acc + char.charCodeAt(0), 0)
  return avatars[hash % avatars.length]
}

async function createFamily() {
  try {
    await api.createFamily(familyName.value || '我的家庭')
    showToastMessage('家庭组创建成功！', 'success')
    showCreateModal.value = false
    familyName.value = ''
    await authStore.loadUser()
  } catch (error) {
    showToastMessage(error.message, 'error')
  }
}

async function joinFamily() {
  try {
    await api.joinFamily(inviteCode.value)
    showToastMessage('加入成功！', 'success')
    showJoinModal.value = false
    inviteCode.value = ''
    await authStore.loadUser()
  } catch (error) {
    showToastMessage(error.message, 'error')
  }
}

async function addMember() {
  if (!newMember.value.name.trim()) return
  try {
    await api.addFamilyMember(
      newMember.value.name.trim(),
      newMember.value.isChild,
      newMember.value.dailyGoal
    )
    showToastMessage(`${newMember.value.name} 已添加到家庭`, 'success')
    newMember.value = { name: '', isChild: false, dailyGoal: 1500 }
    await authStore.loadUser()
    await authStore.loadFamilyMembers()
  } catch (error) {
    showToastMessage(error.message, 'error')
  }
}

async function copyInviteCode() {
  try {
    await navigator.clipboard.writeText(inviteCodeValue.value)
    showToastMessage('邀请码已复制', 'success')
  } catch (error) {
    showToastMessage('复制失败', 'error')
  }
}

function showToastMessage(message, type = 'success') {
  toastMessage.value = message
  toastType.value = type
  showToast.value = true
  
  setTimeout(() => {
    showToast.value = false
  }, 3000)
}

onMounted(() => {
  authStore.loadFamilyMembers()
})
</script>

<style scoped>
.family-page {
  padding-bottom: 20px;
}

.no-family-section {
  text-align: center;
  padding: 40px 20px;
}

.family-illustration {
  font-size: 80px;
  margin-bottom: 20px;
}

.section-title {
  font-size: 22px;
  font-weight: 600;
  color: #333;
  margin-bottom: 10px;
}

.section-desc {
  font-size: 14px;
  color: #666;
  margin-bottom: 30px;
}

.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 15px;
  max-width: 250px;
  margin: 0 auto;
}

.btn {
  padding: 14px 24px;
  border-radius: 12px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
  border: none;
}

.btn-primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.btn-primary:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
}

.btn-secondary {
  background: #f5f7fa;
  color: #333;
}

.btn-secondary:hover {
  background: #eef1f8;
}

.btn-outline {
  background: transparent;
  border: 2px solid #667eea;
  color: #667eea;
}

.btn-outline:hover {
  background: #f0f4ff;
}

.btn-danger {
  background: #fff5f5;
  color: #e57373;
  margin-top: 20px;
  width: 100%;
}

.btn-danger:hover {
  background: #ffebee;
}

.has-family-section {
  background: white;
  border-radius: 20px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.family-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.family-members-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.member-card {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 15px;
}

.member-avatar {
  font-size: 32px;
}

.member-info {
  flex: 1;
}

.member-name {
  font-size: 16px;
  font-weight: 600;
  color: #333;
  margin-bottom: 5px;
}

.self-badge,
.admin-badge {
  font-size: 12px;
  color: #667eea;
  margin-left: 8px;
}

.admin-badge {
  color: #ff9800;
}

.member-details {
  font-size: 13px;
  color: #999;
}

.daily-goal {
  margin-left: 10px;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  padding: 30px;
  border-radius: 20px;
  width: 90%;
  max-width: 400px;
}

.modal-content h3 {
  font-size: 20px;
  font-weight: 600;
  color: #333;
  margin-bottom: 20px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  font-size: 14px;
  color: #666;
  margin-bottom: 8px;
}

.form-group input {
  width: 100%;
  padding: 12px 16px;
  border: 2px solid #e0e0e0;
  border-radius: 10px;
  font-size: 16px;
  outline: none;
}

.form-group input:focus {
  border-color: #667eea;
}

.modal-actions {
  display: flex;
  gap: 15px;
  margin-top: 25px;
}

.modal-actions .btn {
  flex: 1;
}

.invite-code-display {
  text-align: center;
  padding: 20px;
  background: #f8f9fa;
  border-radius: 15px;
  margin-bottom: 15px;
}

.code-label {
  display: block;
  font-size: 14px;
  color: #999;
  margin-bottom: 10px;
}

.code-value {
  display: block;
  font-size: 28px;
  font-weight: 700;
  color: #667eea;
  font-family: monospace;
  letter-spacing: 3px;
}

.copy-btn {
  margin-top: 15px;
  padding: 10px 20px;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
}

.invite-hint {
  font-size: 13px;
  color: #999;
  text-align: center;
}

.toast {
  position: fixed;
  bottom: 100px;
  left: 50%;
  transform: translateX(-50%);
  padding: 12px 24px;
  border-radius: 10px;
  color: white;
  font-size: 14px;
  z-index: 1001;
}

.toast.success {
  background: linear-gradient(135deg, #66bb6a 0%, #43a047 100%);
}

.toast.error {
  background: linear-gradient(135deg, #ef5350 0%, #e53935 100%);
}

.add-member-section {
  background: #f8f9fa;
  border-radius: 15px;
  padding: 20px;
  margin-bottom: 20px;
}

.add-member-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.form-row {
  display: flex;
  gap: 12px;
  align-items: center;
}

.name-input {
  flex: 1;
  padding: 12px 16px;
  border: 2px solid #e0e0e0;
  border-radius: 10px;
  font-size: 16px;
  outline: none;
}

.name-input:focus {
  border-color: #667eea;
}

.child-toggle {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: #666;
  cursor: pointer;
  white-space: nowrap;
}

.child-toggle input[type="checkbox"] {
  width: 18px;
  height: 18px;
  accent-color: #667eea;
}

.goal-input-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.input-label {
  font-size: 14px;
  color: #666;
  white-space: nowrap;
}

.goal-input-wrap input {
  flex: 1;
  padding: 10px 12px;
  border: 2px solid #e0e0e0;
  border-radius: 10px;
  font-size: 16px;
  outline: none;
  width: 100px;
}

.goal-input-wrap input:focus {
  border-color: #667eea;
}

.goal-input-wrap .unit {
  font-size: 14px;
  color: #999;
}
</style>