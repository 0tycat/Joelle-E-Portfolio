import { ref, watch } from 'vue'

// Colour palettes now live in styles.css under :root[data-theme="dark" | "light"].
// index.html applies the saved/system theme before first paint (no flash);
// this module only keeps the toggle state in sync.

function readStored(){
  try{ return localStorage.getItem('theme') }catch{ return null }
}

const stored = readStored()
const prefersDark =
  typeof window !== 'undefined' &&
  window.matchMedia &&
  window.matchMedia('(prefers-color-scheme: dark)').matches

const isDark = ref(stored ? stored === 'dark' : prefersDark)

function applyTheme(dark){
  document.documentElement.dataset.theme = dark ? 'dark' : 'light'
}

applyTheme(isDark.value)

// Registered once at module level (previously every useTheme() call added a watcher)
watch(isDark, (dark) => {
  try{ localStorage.setItem('theme', dark ? 'dark' : 'light') }catch{ /* storage blocked */ }
  applyTheme(dark)
})

export function useTheme(){
  const toggleTheme = () => { isDark.value = !isDark.value }
  return { isDark, toggleTheme }
}
