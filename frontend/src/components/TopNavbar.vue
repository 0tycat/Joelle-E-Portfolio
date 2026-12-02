<template>
  <header class="top-navbar" :class="{ scrolled }">
    <nav class="navbar-container" aria-label="Primary">
      <!-- Brand -->
      <a href="/" class="brand-text" @click.prevent="goSection('')">
        <span class="brand-mark" aria-hidden="true">{{ profile.initials }}</span>
        <span class="brand-copy">
          <span class="brand-name">{{ profile.name }}</span>
          <span class="brand-tagline">Information Systems · {{ profile.schoolShort }}</span>
        </span>
      </a>

      <div class="navbar-actions">
        <!-- Theme Toggle (always visible) -->
        <button
          class="theme-toggle-navbar"
          @click="toggleTheme"
          :aria-label="isDark ? 'Switch to light mode' : 'Switch to dark mode'"
          :title="isDark ? 'Switch to light mode' : 'Switch to dark mode'"
        >
          <i :class="isDark ? 'fas fa-sun' : 'fas fa-moon'" aria-hidden="true"></i>
        </button>

        <!-- Menu Toggle for Mobile -->
        <button
          class="navbar-toggle"
          @click="isOpen = !isOpen"
          :aria-expanded="isOpen"
          aria-controls="primary-menu"
          aria-label="Toggle menu"
        >
          <span></span>
          <span></span>
          <span></span>
        </button>
      </div>

      <!-- Navigation Links -->
      <ul id="primary-menu" class="navbar-menu" :class="{ active: isOpen }">
        <li v-for="s in sections" :key="s.id" class="nav-item">
          <a
            :href="`/#${s.id}`"
            class="nav-link"
            :class="{ active: onHome && activeSection === s.id }"
            :aria-current="onHome && activeSection === s.id ? 'true' : undefined"
            @click.prevent="goSection(s.id)"
          >{{ s.label }}</a>
        </li>

        <li v-if="profile.resumeUrl" class="nav-item">
          <a :href="profile.resumeUrl" target="_blank" rel="noopener" class="btn-nav btn-resume" @click="closeMenu">
            <i class="fas fa-file-arrow-down" aria-hidden="true"></i> Résumé
          </a>
        </li>

        <!-- Editor's Login (visitors) / editor-mode badge + Logout (when signed in) -->
        <li v-if="!isAuthed" class="nav-item auth-item">
          <RouterLink to="/login" class="btn-nav btn-login" @click="closeMenu">
            <i class="fas fa-lock" aria-hidden="true"></i> Editor's Login
          </RouterLink>
        </li>
        <template v-else>
          <!-- Non-interactive status: tells the owner the on-page edit buttons are active -->
          <li class="nav-item editor-item">
            <span class="editor-badge">
              <i class="fas fa-pen" aria-hidden="true"></i> Editor mode
            </span>
          </li>
          <li class="nav-item auth-item">
            <button class="btn-nav btn-logout" @click="logout">Logout</button>
          </li>
        </template>
      </ul>
    </nav>
  </header>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter, RouterLink } from 'vue-router'
import { isAuthed, logout as doLogout } from '../lib/auth.js'
import { useTheme } from '../lib/theme.js'
import { activeSection, scrollToSection } from '../lib/scrollspy.js'
import { profile } from '../content/profile.js'

const sections = [
  { id: 'about', label: 'About' },
  { id: 'projects', label: 'Projects' },
  { id: 'experience', label: 'Experience' },
  { id: 'activities', label: 'Activities' },
  { id: 'skills', label: 'Skills' },
  { id: 'contact', label: 'Contact' }
]

const route = useRoute()
const router = useRouter()
const isOpen = ref(false)
const scrolled = ref(false)
const { isDark, toggleTheme } = useTheme()
const onHome = computed(() => route.path === '/')

function closeMenu(){
  isOpen.value = false
}

// On the home page: smooth-scroll to the section. Elsewhere: go home, then scroll.
function goSection(id){
  closeMenu()
  if(onHome.value){
    if(!id){
      window.scrollTo({ top: 0, behavior: 'smooth' })
      try{ history.replaceState({ ...(history.state || {}) }, '', '/') }catch{ /* ignore */ }
      return
    }
    if(scrollToSection(id)){
      try{ history.replaceState({ ...(history.state || {}) }, '', `#${id}`) }catch{ /* ignore */ }
    }
    return
  }
  router.push(id ? { path: '/', hash: `#${id}` } : '/')
}

async function logout(){
  await doLogout()
  closeMenu()
  router.push('/')
}

function onScroll(){ scrolled.value = window.scrollY > 8 }
function onKeydown(e){ if(e.key === 'Escape' && isOpen.value) closeMenu() }
watch(() => route.fullPath, closeMenu)
onMounted(() => {
  window.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('keydown', onKeydown)
  onScroll()
})
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('keydown', onKeydown)
})
</script>

<style scoped>
.top-navbar {
  position: sticky;
  top: 0;
  z-index: 999;
  background: var(--bg-primary); /* fallback for browsers without color-mix */
  background: color-mix(in srgb, var(--bg-primary) 82%, transparent);
  -webkit-backdrop-filter: saturate(160%) blur(10px);
  backdrop-filter: saturate(160%) blur(10px);
  border-bottom: 1px solid transparent;
  transition: border-color .25s ease, box-shadow .25s ease;
}
.top-navbar.scrolled {
  border-bottom-color: var(--surface-border);
  box-shadow: 0 6px 20px -14px rgba(0, 0, 0, 0.45);
}

.navbar-container {
  max-width: 1160px;
  margin: 0 auto;
  padding: 0 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  height: 68px;
}

.brand-text {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text-primary);
  text-decoration: none;
  flex-shrink: 0;
  margin-right: auto;
}
.brand-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 12px;
  background: var(--hero-gradient);
  color: #fff;
  font-weight: 800;
  font-size: .95rem;
  letter-spacing: -0.02em;
  box-shadow: 0 0 0 2px var(--gold);
}
.brand-copy { display: flex; flex-direction: column; line-height: 1.15; }
.brand-name { font-size: 1rem; font-weight: 800; letter-spacing: -0.01em; }
.brand-tagline { font-size: .75rem; font-weight: 500; color: var(--muted); }
.brand-text:hover .brand-name { color: var(--accent); }

.navbar-menu {
  display: flex;
  list-style: none;
  margin: 0;
  padding: 0;
  gap: 2px;
  align-items: center;
}
.nav-item { display: flex; align-items: center; }

.nav-link {
  position: relative;
  display: flex;
  align-items: center;
  min-height: 40px;
  padding: 8px 12px;
  color: var(--text-secondary);
  text-decoration: none;
  font-size: .95rem;
  font-weight: 500;
  border-radius: 8px;
  transition: color .2s ease, background .2s ease;
}
.nav-link:hover { color: var(--text-primary); background: var(--accent-soft); }
/* Active = colour + weight + underline (not colour alone) */
.nav-link.active,
.nav-link.router-link-active {
  color: var(--accent);
  font-weight: 700;
}
.nav-link.active::after {
  content: '';
  position: absolute;
  left: 12px; right: 12px; bottom: 4px;
  height: 2px;
  border-radius: 2px;
  background: var(--accent);
}
/* "Editor mode" status pill (plain text, not a control) */
.editor-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: 8px;
  padding: 5px 12px;
  font-size: .8rem;
  font-weight: 700;
  letter-spacing: .01em;
  white-space: nowrap;
  color: var(--accent);
  background: var(--accent-soft);
  border: 1px solid var(--accent);
  border-radius: 999px;
  cursor: default;
  user-select: none;
}
.editor-badge i { font-size: .72rem; }

.btn-nav {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 38px;
  padding: 8px 16px;
  font-size: .9rem;
  font-weight: 600;
  border-radius: 999px;
  cursor: pointer;
  text-decoration: none;
  font-family: inherit;
}
.btn-resume {
  margin-left: 8px;
  background: var(--accent);
  color: var(--accent-contrast);
  border: none;
}
.btn-resume:hover { background: var(--accent-hover); }
.btn-login {
  margin-left: 6px;
  background: transparent;
  color: var(--text-secondary);
  border: 1px solid var(--surface-border);
}
.btn-login:hover { color: var(--accent); border-color: var(--accent); }
.btn-logout {
  margin-left: 6px;
  background: transparent;
  color: var(--text-secondary);
  border: 1px solid var(--surface-border);
}
.btn-logout:hover { color: var(--text-primary); border-color: var(--accent); }

.navbar-actions { display: flex; align-items: center; gap: 8px; order: 3; }

.theme-toggle-navbar {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  background: none;
  border: 1px solid var(--surface-border);
  border-radius: 10px;
  color: var(--text-primary);
  cursor: pointer;
  font-size: 16px;
  transition: background .2s ease, border-color .2s ease;
}
.theme-toggle-navbar:hover { background: var(--accent-soft); border-color: var(--accent); }

.navbar-toggle {
  display: none;
  flex-direction: column;
  justify-content: center;
  gap: 5px;
  width: 40px;
  height: 40px;
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 8px;
}
.navbar-toggle span {
  width: 24px;
  height: 2px;
  background: var(--text-primary);
  border-radius: 2px;
}

/* Mid widths: six section links + editor controls only fit with tighter spacing */
@media (min-width: 961px) and (max-width: 1100px) {
  .brand-tagline { display: none; }
  .nav-link { padding: 8px 9px; }
  .nav-link.active::after { left: 9px; right: 9px; }
}

/* Mobile / tablet: hamburger menu */
@media (max-width: 960px) {
  .navbar-toggle { display: flex; }
  .brand-tagline { display: none; }

  .navbar-menu {
    position: absolute;
    top: 68px;
    left: 0;
    right: 0;
    flex-direction: column;
    align-items: stretch;
    gap: 0;
    background: var(--bg-primary);
    border-bottom: 1px solid var(--surface-border);
    max-height: 0;
    overflow: hidden;
    visibility: hidden;
    transition: max-height .3s ease, visibility .3s;
    padding: 0;
  }
  .navbar-menu.active {
    max-height: 600px;
    visibility: visible;
    padding: 8px 0 12px;
  }
  .nav-link {
    width: 100%;
    padding: 12px 20px;
    border-radius: 0;
  }
  /* keep the focus ring inside the clipped menu */
  .nav-link:focus-visible, .btn-nav:focus-visible { outline-offset: -3px; }
  .nav-link.active::after { left: 20px; right: auto; width: 24px; }
  .btn-nav { margin: 8px 20px 0; justify-content: center; width: calc(100% - 40px); }
  .editor-badge { margin: 8px 20px 0; justify-content: center; width: calc(100% - 40px); }
}
</style>
