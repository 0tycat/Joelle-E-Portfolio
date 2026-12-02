<template>
  <Teleport to="body">
    <Transition name="rm-fade">
      <div
        v-if="open"
        class="rm-backdrop"
        @pointerdown="onBackdropDown"
        @click="onBackdropClick"
      >
        <div
          ref="dialogRef"
          class="rm-card"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="`${uid}-kicker ${uid}-title`"
          tabindex="-1"
        >
          <header class="rm-head">
            <div class="rm-head-text">
              <p :id="`${uid}-kicker`" class="rm-kicker">
                {{ reflections.length > 1 ? `My ${reflections.length} reflections on` : 'My reflection on' }}
              </p>
              <h2 :id="`${uid}-title`" class="rm-title">{{ context || 'this entry' }}</h2>
            </div>
            <button type="button" class="rm-close" aria-label="Close reflection" @click="emit('close')">
              <i class="fas fa-xmark" aria-hidden="true"></i>
            </button>
          </header>

          <!-- In the Tab order (and focused on open) so arrow keys / Page Down can always scroll the text -->
          <div
            ref="bodyRef"
            class="rm-body"
            tabindex="0"
            role="region"
            :aria-labelledby="`${uid}-title`"
          >
            <article
              v-for="r in entries"
              :key="r.id"
              class="rm-entry"
              :aria-labelledby="`${uid}-r${r.id}`"
            >
              <p v-if="r.archived || r.activity_type || r.dates" class="rm-meta">
                <!-- Editor only: visitors are never sent archived reflections -->
                <span v-if="r.archived" class="rm-pill rm-pill-archived">
                  <i class="fas fa-box-archive" aria-hidden="true"></i> Archived<span class="visually-hidden"> (hidden from visitors)</span>
                </span>
                <span v-if="r.activity_type" class="rm-pill">{{ r.activity_type }}</span>
                <span v-if="r.dates">{{ r.dates }}</span>
              </p>
              <h3 :id="`${uid}-r${r.id}`" class="rm-entry-title">{{ r.activity_name || 'Reflection' }}</h3>
              <p v-if="r.organisation_module" class="rm-org">{{ r.organisation_module }}</p>

              <section v-for="s in r.sections" :key="s.key" class="rm-section">
                <h4>{{ s.label }}</h4>
                <RichText :text="s.text" class="rm-text" />
              </section>

              <!-- Links only: stored evidence files aren't offered (their download endpoint is unreliable) -->
              <section v-if="r.links.length" class="rm-section">
                <h4>Evidence</h4>
                <ul class="rm-links">
                  <li v-for="(l, li) in r.links" :key="`${li}-${l.url}`">
                    <a :href="l.url" target="_blank" rel="noopener noreferrer">
                      <i class="fas fa-arrow-up-right-from-square" aria-hidden="true"></i> {{ l.label }}
                      <span class="visually-hidden">(opens in a new tab)</span>
                    </a>
                  </li>
                </ul>
              </section>

              <div v-if="canEdit" class="rm-edit-row">
                <button
                  type="button"
                  class="rm-edit"
                  :aria-label="`Edit reflection ${r.activity_name || ''}`.trim()"
                  @click="emit('edit', r.id)"
                >
                  <i class="fas fa-pen" aria-hidden="true"></i> Edit reflection
                </button>
              </div>
            </article>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import RichText from './RichText.js'
import { dateRange } from '../lib/date.js'
import { parseEvidenceLinks } from '../lib/text.js'
import { lockScroll, unlockScroll } from '../lib/scrollLock.js'

const props = defineProps({
  open: { type: Boolean, default: false },
  // e_portfolio rows, already in display order
  reflections: { type: Array, default: () => [] },
  // The card these reflections belong to, e.g. "Associate Part Time Retailer · UNIQLO JEM"
  context: { type: String, default: '' },
  canEdit: { type: Boolean, default: false }
})
const emit = defineEmits(['close', 'edit'])

const uid = `rm-${Math.random().toString(36).slice(2, 9)}`
const dialogRef = ref(null)
const bodyRef = ref(null)

const SECTIONS = [
  ['description', 'Context'],
  ['what_i_did', 'What I did'],
  ['skills_tools_acquired', 'Skills & tools'],
  ['takeaways', 'What I learned'],
  ['relevance_career', 'Relevance to my career']
]

const entries = computed(() => props.reflections.map((r) => ({
  id: r.id,
  archived: r.archived === true,
  activity_name: r.activity_name,
  activity_type: r.activity_type,
  organisation_module: r.organisation_module,
  dates: dateRange(r.start_date, r.finish_date),
  sections: SECTIONS
    .filter(([key]) => typeof r[key] === 'string' && r[key].trim())
    .map(([key, label]) => ({ key, label, text: r[key] })),
  links: parseEvidenceLinks(r.artefacts_evidence_links_texts)
})))

// ── Backdrop ─────────────────────────────────────────────────────────────────
let downOnBackdrop = false
function onBackdropDown(e){ downOnBackdrop = e.target === e.currentTarget }
function onBackdropClick(e){
  // Only when both press and release happen on the backdrop (not a text-selection drag)
  if(downOnBackdrop && e.target === e.currentTarget) emit('close')
  downOnBackdrop = false
}

// ── Keyboard: Escape closes, Tab stays inside ────────────────────────────────
const FOCUSABLE = 'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])'
function focusables(){
  const root = dialogRef.value
  if(!root) return []
  return Array.from(root.querySelectorAll(FOCUSABLE)).filter((el) => el.getClientRects().length > 0)
}

function onKeydown(e){
  if(!props.open) return
  // The session-expiry warning (App.vue) sits on top: let it have the keyboard
  if(document.querySelector('.session-modal-overlay')) return
  if(e.key === 'Escape' || e.key === 'Esc'){
    e.preventDefault()
    e.stopPropagation()
    emit('close')
    return
  }
  if(e.key !== 'Tab') return
  // Move focus ourselves so it can never leave the dialog (focus may also be on the
  // dialog itself, which isn't in the Tab order)
  e.preventDefault()
  const list = focusables()
  if(!list.length){ dialogRef.value?.focus(); return }
  const active = document.activeElement
  let i = list.indexOf(active)
  if(i === -1){
    const inside = dialogRef.value?.contains(active)
    const after = inside ? list.findIndex((el) => active.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING) : -1
    if(e.shiftKey) i = after === -1 ? list.length : after
    else i = after === -1 ? -1 : after - 1
  }
  const next = e.shiftKey ? (i - 1 + list.length) % list.length : (i + 1) % list.length
  list[next].focus()
}

// ── Open / close: focus, scroll lock ─────────────────────────────────────────
let locked = false
function setLocked(on){
  if(on === locked) return
  locked = on
  on ? lockScroll() : unlockScroll()
}

let opener = null
async function onOpen(){
  opener = document.activeElement instanceof HTMLElement && document.activeElement !== document.body
    ? document.activeElement : null
  setLocked(true)
  document.addEventListener('keydown', onKeydown, true)
  await nextTick()
  if(!props.open) return
  const target = bodyRef.value || dialogRef.value
  if(bodyRef.value) bodyRef.value.scrollTop = 0
  target?.focus({ preventScroll: true })
}

function onClosed(){
  setLocked(false)
  document.removeEventListener('keydown', onKeydown, true)
  const el = opener
  opener = null
  // Synchronous on purpose: the page may open the editor right after this closes, and the
  // editor remembers whatever has focus as the place to return to
  if(el && el.isConnected){
    try{ el.focus({ preventScroll: true }) }catch{ /* ignore */ }
    return
  }
  // No opener to return to: the dialog stays in the DOM during its leave transition, so drop
  // focus now (to body) and the page can pick a sensible element instead
  const active = document.activeElement
  if(active instanceof HTMLElement && dialogRef.value?.contains(active)) active.blur()
}

watch(() => props.open, (now, before) => {
  if(now) onOpen()
  else if(before) onClosed()
}, { immediate: true })

onBeforeUnmount(() => {
  if(props.open) onClosed()
})
</script>

<style scoped>
.rm-backdrop {
  position: fixed;
  inset: 0;
  z-index: 2000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  background: rgba(2, 6, 23, 0.62);
  -webkit-backdrop-filter: blur(4px);
  backdrop-filter: blur(4px);
  overscroll-behavior: contain;
}

.rm-card {
  position: relative;
  display: flex;
  flex-direction: column;
  width: min(720px, 100%);
  max-height: 85vh;
  max-height: 85dvh;
  border-radius: 20px;
  border: 1px solid var(--surface-border);
  background: linear-gradient(var(--surface), var(--surface)), var(--bg-secondary);
  color: var(--text-primary);
  box-shadow: var(--shadow), 0 30px 80px -30px rgba(0, 0, 0, 0.55);
  overflow: hidden;
}
.rm-card:focus { outline: none; }

/* Header (stays put while the body scrolls) */
.rm-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 20px 20px 16px 24px;
  border-bottom: 1px solid var(--surface-border);
}
.rm-head-text { min-width: 0; }
.rm-kicker {
  margin: 0 0 2px;
  font-size: .75rem;
  font-weight: 700;
  letter-spacing: .08em;
  text-transform: uppercase;
  color: var(--accent);
}
.rm-title {
  margin: 0;
  font-size: 1.3rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.3;
  color: var(--text-primary);
  overflow-wrap: anywhere;
}
.rm-close {
  flex: 0 0 auto;
  width: 44px;
  height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 12px;
  background: transparent;
  color: var(--muted);
  font-size: 1.15rem;
  cursor: pointer;
  transition: background .2s ease, color .2s ease;
}
.rm-close:hover { color: var(--accent); background: var(--accent-soft); }

/* Scrolling body */
.rm-body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 8px 24px 24px;
  overflow-wrap: anywhere;
}
.rm-body:focus { outline: none; }
.rm-body:focus-visible { outline: 3px solid var(--focus); outline-offset: -3px; }

.rm-entry { padding: 16px 0 4px; }
.rm-entry + .rm-entry { margin-top: 12px; border-top: 1px solid var(--surface-border); padding-top: 24px; }

.rm-meta {
  margin: 0 0 6px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: .85rem;
  color: var(--muted);
}
.rm-pill {
  font-size: .75rem;
  font-weight: 700;
  padding: 2px 10px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
}
/* Same look as the page's "Archived" pill: high-contrast text in both themes */
.rm-pill-archived {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: 1px dashed var(--muted);
  background: var(--bg-primary);
  color: var(--text-primary);
}
.rm-pill-archived i { font-size: .7rem; color: var(--muted); }
.rm-entry-title {
  margin: 0;
  font-size: 1.2rem;
  font-weight: 700;
  color: var(--text-primary);
}
.rm-org { margin: 4px 0 0; font-weight: 600; color: var(--text-secondary); }

.rm-section { margin-top: 18px; }
.rm-section h4 {
  margin: 0 0 6px;
  font-size: .8rem;
  font-weight: 700;
  letter-spacing: .06em;
  text-transform: uppercase;
  color: var(--text-primary);
}
/* RichText renders <p> or <ul class="bullets"> (its root gets this scope; the <li>s need :deep) */
.rm-text { margin: 0; color: var(--text-secondary); line-height: 1.65; }
.rm-text :deep(li) { margin: 3px 0; }
ul.rm-text { padding-left: 1.2em; }

.rm-links {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 8px 20px;
}
.rm-links a {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 32px;
  color: var(--accent);
  font-weight: 600;
  text-decoration: none;
}
.rm-links a:hover { text-decoration: underline; text-underline-offset: 3px; }

.rm-edit-row { margin-top: 18px; }
.rm-edit {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 36px;
  padding: 6px 14px;
  border-radius: 999px;
  border: 1px solid var(--accent);
  background: transparent;
  color: var(--accent);
  font: inherit;
  font-size: .85rem;
  font-weight: 600;
  cursor: pointer;
  transition: background .2s ease;
}
.rm-edit:hover { background: var(--accent-soft); }

@media (pointer: coarse) {
  .rm-links a, .rm-edit { min-height: 44px; }
}

/* Motion (only when the user hasn't asked for less) */
@media (prefers-reduced-motion: no-preference) {
  .rm-fade-enter-active, .rm-fade-leave-active { transition: opacity .2s ease; }
  .rm-fade-enter-active .rm-card, .rm-fade-leave-active .rm-card { transition: transform .22s ease, opacity .22s ease; }
  .rm-fade-enter-from .rm-card, .rm-fade-leave-to .rm-card { transform: translateY(12px) scale(.98); opacity: 0; }
}
@media (prefers-reduced-motion: reduce) {
  .rm-close, .rm-edit { transition: none; }
}
.rm-fade-enter-from, .rm-fade-leave-to { opacity: 0; }

/* Phones: full-screen sheet */
@media (max-width: 560px) {
  .rm-backdrop { padding: 0; align-items: stretch; }
  .rm-card {
    width: 100%;
    max-height: none;
    height: 100%;
    border-radius: 0;
    border: none;
  }
  .rm-head { padding: 12px 8px 12px 16px; }
  .rm-body { padding: 4px 16px calc(24px + env(safe-area-inset-bottom, 0px)); }
}

@media print {
  .rm-backdrop { display: none; }
}
</style>
