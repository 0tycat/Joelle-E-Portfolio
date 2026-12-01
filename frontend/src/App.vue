<template>
  <div class="app">
    <a href="#main" class="skip-link">Skip to content</a>
    <TopNavbar />
    <main id="main" class="content" tabindex="-1">
      <router-view />
    </main>

    <!-- Session Timeout Warning Modal -->
    <div v-if="showSessionWarning" class="session-modal-overlay">
      <div
        class="session-modal"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="session-modal-title"
        aria-describedby="session-modal-desc"
      >
        <div id="session-modal-title" class="session-modal-header">
          <i class="fas fa-exclamation-triangle" aria-hidden="true"></i>
          Session Expiring
        </div>
        <div id="session-modal-desc" class="session-modal-content">
          Your session will expire in 5 minutes due to inactivity. Click below to stay logged in.
        </div>
        <div class="session-modal-actions">
          <button ref="stayBtnRef" class="btn" @click="handleStayLoggedIn">Stay Logged In</button>
          <button class="btn secondary" @click="handleLogoutNow">Logout Now</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted, onBeforeUnmount } from 'vue'
import './lib/theme.js' // applies the saved theme on startup
import { logout, initializeAuth } from './lib/auth.js'
import { useSessionTimeout } from './lib/sessionTimeout.js'
import TopNavbar from './components/TopNavbar.vue'
import '@fortawesome/fontawesome-free/css/all.min.css'

const showSessionWarning = ref(false)
const stayBtnRef = ref(null)
let focusBeforeWarning = null

// Use session timeout composable
useSessionTimeout()

// Handle session warning events
const handleSessionWarning = (event) => {
  if(!showSessionWarning.value){
    const active = document.activeElement
    focusBeforeWarning = active instanceof HTMLElement && active !== document.body ? active : null
  }
  showSessionWarning.value = true
  // Move keyboard focus to the warning so it can be answered (it sits above any editor pop-up)
  nextTick(() => stayBtnRef.value?.focus())
}

const handleSessionExpired = (event) => {
  showSessionWarning.value = false
  focusBeforeWarning = null
  // User will be logged out automatically by the composable
}

const handleStayLoggedIn = () => {
  showSessionWarning.value = false
  // Activity tracking will automatically reset the timer
  const el = focusBeforeWarning
  focusBeforeWarning = null
  if(el && el.isConnected) nextTick(() => el.focus({ preventScroll: true }))
}

const handleLogoutNow = () => {
  showSessionWarning.value = false
  logout()
}

onMounted(async () => {
  // Initialize auth on app startup - validate tokens and potentially refresh them
  await initializeAuth()

  window.addEventListener('session:warning', handleSessionWarning)
  window.addEventListener('session:expired', handleSessionExpired)
})

onBeforeUnmount(() => {
  window.removeEventListener('session:warning', handleSessionWarning)
  window.removeEventListener('session:expired', handleSessionExpired)
})
</script>

<style scoped>
/* Layout for .app/.content lives in styles.css (the document scrolls, not an inner div) */
.content:focus {
  outline: none;
}

.session-modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.session-modal {
  background: var(--bg-secondary, #1e1e2e);
  border: 1px solid var(--border-color, #3a3a4a);
  border-radius: 8px;
  padding: 24px;
  max-width: 400px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5);
}

.session-modal-header {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 18px;
  font-weight: bold;
  color: #ff9800;
  margin-bottom: 16px;
}

.session-modal-header i {
  font-size: 24px;
}

.session-modal-content {
  color: var(--text-secondary, #b0b0c0);
  margin-bottom: 24px;
  line-height: 1.5;
}

.session-modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

.session-modal-actions .btn {
  padding: 8px 16px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-weight: 600;
  transition: all 0.3s;
}

.session-modal-actions .btn {
  background: #4CAF50;
  color: white;
}

.session-modal-actions .btn:hover {
  background: #45a049;
}

.session-modal-actions .btn.secondary {
  background: #757575;
  color: white;
}

.session-modal-actions .btn.secondary:hover {
  background: #616161;
}
</style>
