import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/services/api'

export const useAuthStore = defineStore('auth', () => {
  const currentUser = ref(null)
  const currentViewUserId = ref(null)
  const familyMembers = ref([])
  const token = ref(localStorage.getItem('hydroremind_token'))

  const isAuthenticated = computed(() => !!token.value && !!currentUser.value)

  async function login(email, password) {
    const response = await api.login(email, password)
    token.value = response.token
    api.setToken(response.token)
    currentUser.value = response.user
    currentViewUserId.value = response.user.id
    return response
  }

  async function register(name, email, password) {
    const response = await api.register(name, email, password)
    token.value = response.token
    api.setToken(response.token)
    currentUser.value = response.user
    currentViewUserId.value = response.user.id
    return response
  }

  async function logout() {
    token.value = null
    localStorage.removeItem('hydroremind_token')
    currentUser.value = null
    currentViewUserId.value = null
    familyMembers.value = []
  }

  async function loadUser() {
    if (!token.value) return
    
    try {
      const response = await api.getUser()
      currentUser.value = response
      if (!currentViewUserId.value) {
        currentViewUserId.value = response.id
      }
      await loadFamilyMembers()
    } catch (error) {
      console.error('Failed to load user:', error)
      await logout()
    }
  }

  async function loadFamilyMembers() {
    familyMembers.value = []
    if (!currentUser.value?.family_id) {
      currentViewUserId.value = currentUser.value?.id
      return
    }

    try {
      const response = await api.getFamilyMembers()
      familyMembers.value = response.members || []
      if (!familyMembers.value.find(m => m.id === currentViewUserId.value)) {
        currentViewUserId.value = currentUser.value.id
      }
    } catch (error) {
      console.error('Failed to load family members:', error)
      familyMembers.value = []
    }
  }

  function setCurrentViewUserId(userId) {
    if (userId === null || (typeof userId === 'string' && userId.trim())) {
      currentViewUserId.value = userId
    }
  }

  function getViewUserId() {
    if (!currentViewUserId.value && currentUser.value) {
      return currentUser.value.id
    }
    return currentViewUserId.value
  }

  return {
    currentUser,
    currentViewUserId,
    familyMembers,
    token,
    isAuthenticated,
    login,
    register,
    logout,
    loadUser,
    loadFamilyMembers,
    setCurrentViewUserId,
    getViewUserId
  }
})