<template>
  <section>
    <h2>Editor's Login</h2>
    <form class="card" @submit.prevent="login">
      <label for="login-email">Email</label>
      <input id="login-email" class="input" v-model="email" type="email" autocomplete="username" placeholder="you@example.com" />
      <label for="login-password" style="margin-top:8px; display:block">Password</label>
      <div class="password-row">
        <input
          id="login-password"
          class="input"
          v-model="password"
          :type="showPassword ? 'text' : 'password'"
          autocomplete="current-password"
          placeholder="••••••••"
        />
        <button type="button" class="toggle" @click="showPassword = !showPassword">
          {{ showPassword ? 'Hide' : 'Show' }}
        </button>
      </div>
      <div style="margin-top:12px">
        <button class="btn" type="submit">Login</button>
      </div>
      <p v-if="error" role="alert" style="color:var(--danger-text)">{{ error }}</p>
    </form>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login as loginApi, isAuthenticated } from '../lib/auth.js'

const router = useRouter()
const email = ref('')
const password = ref('')
const error = ref('')
const showPassword = ref(false)

async function login(){
  error.value = ''
  const ok = await loginApi(email.value, password.value)
  if(ok){
    router.push('/')
  } else {
    error.value = 'Login failed. Check credentials.'
  }
}

if(isAuthenticated()){
  router.push('/')
}
</script>

<style scoped>
.password-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.password-row .input {
  flex: 1;
}

.toggle {
  padding: 8px 12px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: var(--bg-secondary);
  color: var(--text-primary);
  cursor: pointer;
  font-weight: 600;
}
</style>
