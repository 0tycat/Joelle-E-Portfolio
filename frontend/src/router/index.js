import { createRouter, createWebHistory } from 'vue-router'
import Home from '../pages/Home.vue'

// Public site = one scrolling page at "/".
// Editing also happens there: when signed in, the owner edits, adds and
// reorders entries through pop-up modals (src/components/editor/).
// The old editor pages (Resume.vue, Projects.vue, EPortfolio.vue) are
// unpublished: no longer routed, their URLs redirect to the matching section.
const routes = [
  { path: '/', component: Home },

  { path: '/login', component: () => import('../pages/Login.vue') },

  // Old URLs → matching section of the one-pager (keeps previously shared links / bookmarks working)
  { path: '/resume', redirect: { path: '/', hash: '#experience' } },
  { path: '/projects', redirect: { path: '/', hash: '#projects' } },
  { path: '/activities', redirect: { path: '/', hash: '#experience' } },
  { path: '/portfolio', redirect: '/' },
  { path: '/experience', redirect: { path: '/', hash: '#experience' } },
  { path: '/community', redirect: { path: '/', hash: '#experience' } },
  { path: '/skills', redirect: { path: '/', hash: '#skills' } },
  { path: '/education', redirect: { path: '/', hash: '#education' } },

  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const reduceMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition){
    // 'instant' so page changes / back-button restores don't animate (html has smooth scrolling)
    if(savedPosition) return { ...savedPosition, behavior: 'instant' }
    if(to.hash){
      const behavior = reduceMotion() ? 'instant' : 'smooth'
      // Give a freshly-mounted page a moment to render its sections
      const delay = from.path === to.path ? 0 : 120
      return new Promise((resolve) => {
        setTimeout(() => {
          // getElementById never throws (querySelector does for hashes like "#1")
          let id = to.hash.slice(1)
          try{ id = decodeURIComponent(id) }catch{ /* keep raw */ }
          const el = id ? document.getElementById(id) : null
          resolve(el ? { el, top: 80, behavior } : { top: 0, behavior: 'instant' })
        }, delay)
      })
    }
    return { top: 0, behavior: 'instant' }
  }
})

// After a redeploy, old lazy-loaded chunks disappear; reload the target page instead of failing silently
router.onError((err, to) => {
  if(/Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module/i.test(err?.message || '')){
    window.location.assign(to.fullPath)
  }
})

export default router
