<template>
  <section class="login-page" aria-labelledby="login-title">
    <div class="login-card">
      <div class="login-head">
        <span class="login-mark" aria-hidden="true">{{ profile.initials }}</span>
        <h1 id="login-title">Editor's Login</h1>
        <p class="login-sub">Sign in to update your portfolio content.</p>
      </div>

      <form class="login-form" @submit.prevent="login" novalidate>
        <div class="field">
          <label for="login-email">Email</label>
          <div class="input-wrap">
            <i class="fas fa-envelope field-icon" aria-hidden="true"></i>
            <input
              id="login-email"
              v-model.trim="email"
              type="email"
              autocomplete="username"
              placeholder="you@example.com"
              required
              :aria-invalid="!!error"
            />
          </div>
        </div>

        <div class="field">
          <label for="login-password">Password</label>
          <div class="input-wrap">
            <i class="fas fa-key field-icon" aria-hidden="true"></i>
            <input
              id="login-password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="current-password"
              placeholder="Your password"
              required
              :aria-invalid="!!error"
            />
            <button
              type="button"
              class="reveal-btn"
              :aria-label="showPassword ? 'Hide password' : 'Show password'"
              :aria-pressed="showPassword"
              @click="showPassword = !showPassword"
            >
              <i :class="showPassword ? 'fas fa-eye-slash' : 'fas fa-eye'" aria-hidden="true"></i>
            </button>
          </div>
        </div>

        <p v-if="error" class="login-error" role="alert">
          <i class="fas fa-circle-exclamation" aria-hidden="true"></i> {{ error }}
        </p>

        <button class="submit-btn" type="submit" :disabled="submitting">
          <span v-if="submitting" class="spinner" aria-hidden="true"></span>
          {{ submitting ? 'Signing in…' : 'Sign in' }}
        </button>
        <p v-if="slow" class="login-hint" role="status">
          Waking up the server (free hosting) — this can take up to a minute.
        </p>
      </form>

      <RouterLink to="/" class="back-link">
        <i class="fas fa-arrow-left" aria-hidden="true"></i> Back to portfolio
      </RouterLink>
    </div>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter, RouterLink } from 'vue-router'
import { login as loginApi, isAuthenticated } from '../lib/auth.js'
import { profile } from '../content/profile.js'

const router = useRouter()
const email = ref('')
const password = ref('')
const error = ref('')
const showPassword = ref(false)
const submitting = ref(false)
const slow = ref(false)

async function login(){
  if(submitting.value) return
  error.value = ''
  if(!email.value || !password.value){
    error.value = 'Please enter your email and password.'
    return
  }
  submitting.value = true
  const slowTimer = setTimeout(() => { slow.value = true }, 4000)
  try{
    const ok = await loginApi(email.value, password.value)
    if(ok){
      router.push('/')
    } else {
      error.value = 'Login failed. Check your email and password.'
    }
  } finally {
    clearTimeout(slowTimer)
    submitting.value = false
    slow.value = false
  }
}

if(isAuthenticated()){
  router.push('/')
}
</script>

<style scoped>
.login-page {
  min-height: calc(100vh - 120px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 32px 0;
}

.login-card {
  width: min(420px, 100%);
  background: var(--surface);
  border: 1px solid var(--surface-border);
  border-radius: 24px;
  padding: clamp(28px, 5vw, 40px);
  box-shadow: var(--shadow);
  -webkit-backdrop-filter: blur(8px);
  backdrop-filter: blur(8px);
}

.login-head { text-align: center; margin-bottom: 28px; }
.login-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 64px;
  height: 64px;
  border-radius: 20px;
  background: var(--hero-gradient);
  color: #fff;
  font-size: 1.4rem;
  font-weight: 800;
  letter-spacing: -0.03em;
  box-shadow: 0 0 0 3px var(--gold), var(--shadow);
}
.login-head h1 {
  margin: 18px 0 6px;
  font-size: 1.75rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}
.login-sub { margin: 0; color: var(--muted); }

.login-form { display: flex; flex-direction: column; gap: 18px; }
.field label {
  display: block;
  margin-bottom: 8px;
  font-size: .9rem;
  font-weight: 600;
  color: var(--text-secondary);
}
.input-wrap { position: relative; display: flex; align-items: center; }
.field-icon {
  position: absolute;
  left: 14px;
  color: var(--muted);
  font-size: .9rem;
  pointer-events: none;
}
.input-wrap input {
  width: 100%;
  min-height: 48px;
  padding: 12px 14px 12px 40px;
  border-radius: 12px;
  border: 1px solid var(--surface-border);
  background: var(--bg-primary);
  color: var(--text-primary);
  font: inherit;
  transition: border-color .2s ease, box-shadow .2s ease;
}
.input-wrap input[type="password"],
.input-wrap input#login-password { padding-right: 48px; }
.input-wrap input::placeholder { color: var(--muted); opacity: .8; }
.input-wrap input:hover { border-color: var(--muted); }
.input-wrap input:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 4px var(--accent-soft);
}
.input-wrap input[aria-invalid="true"] { border-color: var(--danger-text); }

.reveal-btn {
  position: absolute;
  right: 6px;
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
}
.reveal-btn:hover { color: var(--accent); background: var(--accent-soft); }

.login-error {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  padding: 10px 12px;
  border-radius: 10px;
  background: color-mix(in srgb, var(--danger-text) 12%, transparent);
  color: var(--danger-text);
  font-size: .9rem;
}

.submit-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 48px;
  margin-top: 4px;
  border: none;
  border-radius: 999px;
  background: var(--accent);
  color: var(--accent-contrast);
  font: inherit;
  font-weight: 700;
  font-size: 1rem;
  cursor: pointer;
  transition: background .2s ease, transform .2s ease;
}
.submit-btn:hover:not(:disabled) { background: var(--accent-hover); transform: translateY(-1px); }
.submit-btn:disabled { opacity: .75; cursor: progress; }

.spinner {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 2px solid currentColor;
  border-right-color: transparent;
}
@media (prefers-reduced-motion: no-preference) {
  .spinner { animation: spin .8s linear infinite; }
}
@keyframes spin { to { transform: rotate(360deg); } }

.login-hint { margin: -6px 0 0; text-align: center; font-size: .85rem; color: var(--muted); }

.back-link {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 24px;
  min-height: 24px;
  color: var(--muted);
  font-size: .9rem;
  text-decoration: none;
}
.back-link:hover { color: var(--accent); }
</style>
