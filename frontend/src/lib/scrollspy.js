import { ref } from 'vue'

// Id of the one-page section currently in view (set by Home.vue, read by TopNavbar.vue)
export const activeSection = ref('')

export const prefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches

export function scrollToSection(id){
  const el = document.getElementById(id)
  if(!el) return false
  el.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth', block: 'start' })
  return true
}
