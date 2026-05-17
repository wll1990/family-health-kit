<template>
  <div class="family-selector" v-if="authStore.currentUser">
    <div v-if="!authStore.currentUser.family_id" class="no-family">
      <span class="family-icon">👨‍👩‍👧‍👦</span>
      <span class="family-text">还没有家庭组</span>
      <a href="/family" class="family-link">创建或加入家庭组</a>
    </div>
    
    <div v-else-if="familyMembers.length === 0" class="no-members">
      <span class="family-icon">👥</span>
      <span class="family-text">暂无家庭成员</span>
    </div>
    
    <div v-else class="family-container">
      <span class="family-label">👨‍👩‍👧‍👦 选择成员:</span>
      <div class="family-members-list">
        <button 
          v-for="member in familyMembers" 
          :key="member.id"
          class="family-member-btn"
          :class="{ active: isSelected(member.id) }"
          @click="selectMember(member.id)"
        >
          <span class="member-avatar">{{ getAvatar(member.id) }}</span>
          <span class="member-name">{{ getMemberName(member) }}</span>
          <span v-if="member.is_child" class="child-badge">👶</span>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()

const familyMembers = computed(() => authStore.familyMembers)

function isSelected(memberId) {
  const viewUserId = authStore.getViewUserId()
  return String(viewUserId) === String(memberId)
}

function selectMember(memberId) {
  authStore.setCurrentViewUserId(memberId)
}

function getAvatar(userId) {
  const avatars = ['👨', '👩', '👧', '👦', '👴', '👵']
  const hash = String(userId).split('').reduce((acc, char) => acc + char.charCodeAt(0), 0)
  return avatars[hash % avatars.length]
}

function getMemberName(member) {
  if (String(member.id) === String(authStore.currentUser?.id)) {
    return '我'
  }
  return member.name || '成员'
}
</script>

<style scoped>
.family-selector {
  margin-bottom: 20px;
}

.no-family {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 15px;
  background: white;
  border-radius: 15px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.family-icon {
  font-size: 28px;
  margin-bottom: 8px;
}

.family-text {
  font-size: 14px;
  color: #666;
  margin-bottom: 10px;
}

.family-link {
  padding: 8px 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 20px;
  font-size: 14px;
  text-decoration: none;
}

.no-members {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 15px;
  background: white;
  border-radius: 15px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.family-container {
  background: white;
  border-radius: 15px;
  padding: 15px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.family-label {
  font-size: 14px;
  color: #666;
  margin-bottom: 10px;
  display: block;
}

.family-members-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.family-member-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 15px;
  background: #f5f7fa;
  border: 2px solid transparent;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.3s;
}

.family-member-btn:hover {
  background: #eef1f8;
}

.family-member-btn.active {
  background: #eef1f8;
  border-color: #667eea;
}

.member-avatar {
  font-size: 20px;
}

.member-name {
  font-size: 14px;
  color: #333;
}

.child-badge {
  font-size: 14px;
}
</style>