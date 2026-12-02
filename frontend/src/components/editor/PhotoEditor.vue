<template>
  <Teleport to="body">
    <Transition name="ee-fade">
      <div
        v-if="open"
        class="ee-backdrop"
        @pointerdown="onBackdropDown"
        @click="onBackdropClick"
        @dragover.prevent
        @drop.prevent
      >
        <div
          ref="dialogRef"
          class="ee-card pe-card"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="`${uid}-title`"
          :aria-describedby="`${uid}-hint`"
          :aria-busy="busy ? 'true' : 'false'"
          tabindex="-1"
          @dragenter.prevent="onDragEnter"
          @dragover.prevent="onDragOver"
          @dragleave="onDragLeave"
          @drop.prevent="onDrop"
        >
          <header class="ee-head">
            <div class="ee-head-text">
              <p class="ee-kicker">Hero</p>
              <h2 :id="`${uid}-title`" class="ee-title">Profile photo</h2>
            </div>
            <button
              type="button"
              class="ee-close"
              aria-label="Close"
              :disabled="busy"
              @click="requestClose"
            >
              <i class="fas fa-xmark" aria-hidden="true"></i>
            </button>
          </header>

          <div ref="bodyRef" class="ee-body">
            <!-- Drop target is the whole dialog; the circle just shows it -->
            <div class="pe-preview" :class="{ 'is-dragging': dragging, 'is-new': !!newPhoto }">
              <img
                v-if="shownSrc"
                :src="shownSrc"
                :alt="newPhoto ? 'Preview of the new photo' : alt"
                class="pe-img"
                @error="failedSrc = shownSrc"
              />
              <div v-else class="pe-monogram" aria-hidden="true">{{ initials }}</div>
              <div v-if="processing" class="pe-overlay" aria-hidden="true">
                <span class="ee-spinner"></span>
              </div>
              <div v-else-if="dragging" class="pe-overlay" aria-hidden="true">
                <i class="fas fa-file-arrow-down"></i>
              </div>
            </div>

            <p class="pe-status" role="status" aria-live="polite">{{ statusText }}</p>

            <div class="pe-actions">
              <button
                ref="chooseBtnRef"
                type="button"
                class="ee-btn ee-btn-ghost"
                :disabled="busy"
                :aria-disabled="processing ? 'true' : undefined"
                @click="pick"
              >
                <i class="fas fa-upload" aria-hidden="true"></i>
                {{ newPhoto || currentPhoto ? 'Choose a different photo' : 'Choose photo' }}
              </button>
              <button
                v-if="newPhoto"
                type="button"
                class="ee-btn ee-btn-ghost"
                :disabled="busy"
                @click="undoPick"
              >
                <i class="fas fa-rotate-left" aria-hidden="true"></i> Undo
              </button>
            </div>
            <p :id="`${uid}-hint`" class="pe-hint">
              JPG, PNG or WebP. You can also drag a photo onto this window. It's cropped to a square
              from the centre and resized to {{ OUTPUT_SIZE }} × {{ OUTPUT_SIZE }} px.
            </p>

            <input
              ref="inputRef"
              class="visually-hidden"
              type="file"
              accept="image/jpeg,image/png,image/webp,image/*"
              tabindex="-1"
              aria-hidden="true"
              @change="onPick"
            />

            <p v-if="pickError" class="pe-warning" role="alert">
              <i class="fas fa-circle-exclamation" aria-hidden="true"></i> {{ pickError }}
            </p>

            <div v-if="formError" class="ee-alert" role="alert">
              <i class="fas fa-circle-exclamation" aria-hidden="true"></i>
              <div>
                <p class="ee-alert-msg">{{ formError }}</p>
                <p v-if="sessionExpired" class="ee-alert-msg">
                  <a href="/login" target="_blank" rel="noopener">Log in again in a new tab</a>,
                  then come back and try again. Your new photo is kept here.
                </p>
              </div>
            </div>
          </div>

          <footer class="ee-foot" :class="{ 'is-confirming': confirmRemove }">
            <template v-if="confirmRemove">
              <p :id="`${uid}-rm-q`" class="ee-confirm-text" aria-live="polite">
                Remove your profile photo? Visitors will see {{ afterRemoveText }} instead.
              </p>
              <div class="ee-foot-actions">
                <button
                  ref="keepBtnRef"
                  type="button"
                  class="ee-btn ee-btn-ghost"
                  :disabled="removing"
                  :aria-describedby="`${uid}-rm-q`"
                  @click="cancelRemove"
                >
                  Keep it
                </button>
                <button
                  type="button"
                  class="ee-btn ee-btn-danger-solid"
                  :aria-disabled="removing ? 'true' : undefined"
                  :aria-describedby="`${uid}-rm-q`"
                  @click="doRemove"
                >
                  <span v-if="removing" class="ee-spinner" aria-hidden="true"></span>
                  {{ removing ? 'Removing…' : 'Yes, remove photo' }}
                </button>
              </div>
            </template>
            <template v-else>
              <button
                v-if="currentPhoto"
                ref="removeBtnRef"
                type="button"
                class="ee-btn ee-btn-danger"
                :disabled="busy"
                @click="askRemove"
              >
                <i class="fas fa-trash" aria-hidden="true"></i> Remove photo
              </button>
              <div class="ee-foot-actions">
                <button type="button" class="ee-btn ee-btn-ghost" :disabled="busy" @click="requestClose">Cancel</button>
                <!-- aria-disabled while saving so keyboard focus stays on the button -->
                <button
                  type="button"
                  class="ee-btn ee-btn-primary"
                  :disabled="!newPhoto"
                  :aria-disabled="busy || processing ? 'true' : undefined"
                  @click="save"
                >
                  <span v-if="saving" class="ee-spinner" aria-hidden="true"></span>
                  {{ saving ? 'Saving…' : 'Save' }}
                </button>
              </div>
            </template>
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { saveProfilePhoto, removeProfilePhoto, SESSION_EXPIRED_MSG } from '../../lib/api.js'
import { lockScroll, unlockScroll } from '../../lib/scrollLock.js'
import { formatBytes } from './fileUtils.js'

const props = defineProps({
  open: { type: Boolean, default: false },
  // Photo saved in the database (data URL), or null
  currentPhoto: { type: String, default: null },
  // Static photo from content/profile.js, shown when nothing is saved ('' = none)
  fallbackPhoto: { type: String, default: '' },
  initials: { type: String, default: '' },
  alt: { type: String, default: '' },
  // Element to focus on close (the hero's camera button). Used when the browser
  // didn't focus the button on click (Safari), so focus still goes back to it.
  returnFocus: { default: null }
})
// saved: the new photo (data URL), or null after Remove
const emit = defineEmits(['close', 'saved'])

const uid = `pe-${Math.random().toString(36).slice(2, 9)}`

const MAX_SOURCE_BYTES = 15 * 1024 * 1024 // reject bigger originals before decoding
const OUTPUT_SIZE = 512                    // px, square
const TARGET_BYTES = 1.5 * 1024 * 1024     // the server allows 2 MB; keep well under
const QUALITIES = [0.85, 0.75, 0.65, 0.5]
const UNSUPPORTED_MSG = 'This image format isn’t supported — try JPG or PNG.'

// ── State ────────────────────────────────────────────────────────────────────
const newPhoto = ref('')       // processed JPEG data URL, not saved yet
const newSize = ref(0)         // bytes of newPhoto's JPEG
const processing = ref(false)
const pickError = ref('')
const formError = ref('')
const sessionExpired = ref(false)
const saving = ref(false)
const removing = ref(false)
const confirmRemove = ref(false)
const dragging = ref(false)
const failedSrc = ref('')      // a src whose <img> failed to load → show the monogram

const dialogRef = ref(null)
const bodyRef = ref(null)
const inputRef = ref(null)
const chooseBtnRef = ref(null)
const removeBtnRef = ref(null)
const keepBtnRef = ref(null)

const busy = computed(() => saving.value || removing.value)
const isDirty = computed(() => !!newPhoto.value)

const shownSrc = computed(() => {
  const src = newPhoto.value || props.currentPhoto || props.fallbackPhoto || ''
  return src && src !== failedSrc.value ? src : ''
})

const afterRemoveText = computed(() =>
  props.fallbackPhoto ? 'the default photo' : `the “${props.initials || 'initials'}” circle`
)

const statusText = computed(() => {
  if(processing.value) return 'Preparing the photo…'
  if(newPhoto.value) return `New photo ready (${OUTPUT_SIZE} × ${OUTPUT_SIZE}, ${formatBytes(newSize.value)}). Press Save to use it.`
  if(props.currentPhoto) return 'This is your current photo.'
  if(props.fallbackPhoto) return 'Showing the default photo. Choose one to replace it.'
  return 'No photo yet: visitors see your initials.'
})

function friendlyMessage(err){
  const msg = err?.message || ''
  if(err?.name === 'AbortError') return 'The server took too long to answer. Please try again.'
  if(err instanceof TypeError && /fetch|network|load failed/i.test(msg)){
    return 'Could not reach the server. Check your connection and try again (the server may be waking up).'
  }
  return msg || 'Something went wrong. Please try again.'
}

// ── Open / init ──────────────────────────────────────────────────────────────
let pickToken = 0 // a photo still being processed when the dialog closes / a newer one is picked is dropped

function init(){
  pickToken++
  newPhoto.value = ''
  newSize.value = 0
  processing.value = false
  pickError.value = ''
  formError.value = ''
  sessionExpired.value = false
  saving.value = false
  removing.value = false
  confirmRemove.value = false
  dragging.value = false
  dragDepth = 0
  failedSrc.value = ''
}

// ── Choosing and processing a photo ──────────────────────────────────────────
function pick(){
  if(busy.value || processing.value) return
  pickError.value = ''
  inputRef.value?.click()
}

function onPick(e){
  const f = e.target.files?.[0]
  e.target.value = '' // allow picking the same file again
  if(f) usePhoto(f)
}

async function undoPick(){
  pickToken++
  newPhoto.value = ''
  newSize.value = 0
  pickError.value = ''
  // The Undo button goes away: keep keyboard focus in the same place
  await nextTick()
  chooseBtnRef.value?.focus()
}

// Decode to something drawable. createImageBitmap first (applies EXIF rotation),
// then an <img> from an object URL for browsers without it / that reject the file there.
async function decodeImage(file){
  if(typeof createImageBitmap === 'function'){
    try{ return await createImageBitmap(file, { imageOrientation: 'from-image' }) }
    catch{ /* try <img> below */ }
  }
  const url = URL.createObjectURL(file)
  try{
    return await new Promise((resolve, reject) => {
      const img = new Image()
      img.onload = () => resolve(img)
      img.onerror = () => reject(new Error('decode failed'))
      img.src = url
    })
  }finally{
    // Safe once loaded: drawImage uses the decoded image, not the URL
    URL.revokeObjectURL(url)
  }
}

function canvasToBlob(canvas, quality){
  return new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', quality))
}

function blobToDataUrl(blob){
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = () => reject(reader.error || new Error('read failed'))
    reader.readAsDataURL(blob)
  })
}

// Centre-crop to a square, scale to at most OUTPUT_SIZE, export JPEG under TARGET_BYTES
async function processImage(file){
  const source = await decodeImage(file)
  try{
    const w = source.naturalWidth || source.width
    const h = source.naturalHeight || source.height
    if(!w || !h) throw new Error('empty image')
    const side = Math.min(w, h)
    const out = Math.min(OUTPUT_SIZE, side)
    const canvas = document.createElement('canvas')
    canvas.width = out
    canvas.height = out
    const ctx = canvas.getContext('2d')
    if(!ctx) throw new Error('no canvas')
    ctx.fillStyle = '#ffffff' // transparent PNG areas would turn black in a JPEG
    ctx.fillRect(0, 0, out, out)
    ctx.imageSmoothingEnabled = true
    ctx.imageSmoothingQuality = 'high'
    ctx.drawImage(source, (w - side) / 2, (h - side) / 2, side, side, 0, 0, out, out)
    for(const q of QUALITIES){
      const blob = await canvasToBlob(canvas, q)
      if(!blob) throw new Error('export failed')
      if(blob.size <= TARGET_BYTES) return { dataUrl: await blobToDataUrl(blob), size: blob.size }
    }
    throw Object.assign(new Error('too big'), { tooBig: true })
  }finally{
    if(typeof source.close === 'function') source.close() // ImageBitmap
  }
}

async function usePhoto(file){
  if(busy.value) return
  pickError.value = ''
  formError.value = ''
  sessionExpired.value = false
  if(file.type && !file.type.startsWith('image/')){
    pickError.value = 'Please choose an image file (JPG, PNG or WebP).'
    return
  }
  if(file.size > MAX_SOURCE_BYTES){
    pickError.value = `That image is ${formatBytes(file.size)}. Please choose one under ${formatBytes(MAX_SOURCE_BYTES)}.`
    return
  }
  const token = ++pickToken
  processing.value = true
  try{
    const { dataUrl, size } = await processImage(file)
    if(token !== pickToken || !props.open) return
    newPhoto.value = dataUrl
    newSize.value = size
  }catch(err){
    if(token !== pickToken) return
    pickError.value = err?.tooBig
      ? 'This photo is still too large after resizing. Please try a different one.'
      : UNSUPPORTED_MSG // HEIC (outside Safari), corrupt or non-image files
  }finally{
    if(token === pickToken) processing.value = false
  }
}

// Drag-and-drop anywhere on the dialog. dragenter/leave fire for every child, hence the depth count.
let dragDepth = 0
function hasFiles(e){ return Array.from(e.dataTransfer?.types || []).includes('Files') }
function onDragEnter(e){
  if(!hasFiles(e) || busy.value) return
  dragDepth++
  dragging.value = true
}
function onDragOver(e){
  if(e.dataTransfer) e.dataTransfer.dropEffect = hasFiles(e) && !busy.value ? 'copy' : 'none'
}
function onDragLeave(e){
  if(!hasFiles(e)) return
  dragDepth = Math.max(0, dragDepth - 1)
  if(!dragDepth) dragging.value = false
}
function onDrop(e){
  dragDepth = 0
  dragging.value = false
  const f = e.dataTransfer?.files?.[0]
  if(f && !busy.value && !processing.value) usePhoto(f)
}

// ── Save / remove ────────────────────────────────────────────────────────────
async function scrollToAlert(){
  await nextTick()
  bodyRef.value?.querySelector('.ee-alert')?.scrollIntoView({ block: 'nearest' })
}

async function save(){
  if(busy.value || processing.value || !newPhoto.value) return
  formError.value = ''
  sessionExpired.value = false
  saving.value = true
  try{
    const photo = await saveProfilePhoto(newPhoto.value)
    newPhoto.value = '' // saved: nothing left to lose
    emit('saved', photo)
    emit('close')
  }catch(err){
    // 409 "…isn't set up yet: run …", 413 and 400 are shown as the server wrote them
    sessionExpired.value = err?.message === SESSION_EXPIRED_MSG
    formError.value = `Couldn’t save the photo: ${friendlyMessage(err)}`
    scrollToAlert()
  }finally{
    saving.value = false
  }
}

async function askRemove(){
  formError.value = ''
  confirmRemove.value = true
  await nextTick()
  keepBtnRef.value?.focus()
}
async function cancelRemove(){
  confirmRemove.value = false
  await nextTick()
  removeBtnRef.value?.focus()
}
async function doRemove(){
  if(removing.value) return
  removing.value = true
  formError.value = ''
  sessionExpired.value = false
  try{
    await removeProfilePhoto()
    newPhoto.value = ''
    emit('saved', null)
    emit('close')
  }catch(err){
    sessionExpired.value = err?.message === SESSION_EXPIRED_MSG
    formError.value = `Couldn’t remove the photo: ${friendlyMessage(err)}`
    // Re-enable the Remove button before focusing it (a disabled button can't take focus)
    removing.value = false
    confirmRemove.value = false
    await nextTick()
    removeBtnRef.value?.focus()
    scrollToAlert()
  }finally{
    removing.value = false
  }
}

// ── Close, focus trap, scroll lock ───────────────────────────────────────────
function requestClose(){
  if(busy.value) return
  if(isDirty.value && !window.confirm('You haven’t saved the new photo. Close and discard it?')) return
  emit('close')
}

let downOnBackdrop = false
function onBackdropDown(e){ downOnBackdrop = e.target === e.currentTarget }
function onBackdropClick(e){
  // Only when both press and release happen on the backdrop (not a text-selection drag)
  if(downOnBackdrop && e.target === e.currentTarget) requestClose()
  downOnBackdrop = false
}

const FOCUSABLE = [
  'a[href]', 'button:not([disabled])', 'input:not([disabled]):not([type="hidden"])',
  'select:not([disabled])', 'textarea:not([disabled])', '[tabindex]'
].join(',')

function focusables(){
  const root = dialogRef.value
  if(!root) return []
  return Array.from(root.querySelectorAll(FOCUSABLE)).filter((el) =>
    el.getAttribute('tabindex') !== '-1' && el.getClientRects().length > 0
  )
}

function onKeydown(e){
  if(!props.open) return
  // The session-expiry warning (App.vue) sits on top: let it have the keyboard
  if(document.querySelector('.session-modal-overlay')) return
  if(e.key === 'Escape' || e.key === 'Esc'){
    e.preventDefault()
    e.stopPropagation()
    if(confirmRemove.value && !removing.value){ cancelRemove(); return }
    requestClose()
    return
  }
  if(e.key !== 'Tab') return
  const list = focusables()
  if(!list.length){ e.preventDefault(); dialogRef.value?.focus(); return }
  const first = list[0]
  const last = list[list.length - 1]
  const active = document.activeElement
  const inside = dialogRef.value?.contains(active)
  if(e.shiftKey && (active === first || !inside || active === dialogRef.value)){
    e.preventDefault()
    last.focus()
  } else if(!e.shiftKey && (active === last || !inside)){
    e.preventDefault()
    first.focus()
  }
}

let locked = false
function setLocked(on){
  if(on === locked) return
  locked = on
  on ? lockScroll() : unlockScroll()
}

// Unsaved photo: ask before a reload / tab close, or before leaving the page in the app
const LEAVE_MESSAGE = 'You haven’t saved the new photo. Leave and discard it?'
function onBeforeUnload(e){
  if(props.open && isDirty.value){
    e.preventDefault()
    e.returnValue = ''
  }
}
onBeforeRouteLeave(() => {
  if(props.open && isDirty.value && !window.confirm(LEAVE_MESSAGE)) return false
})

let opener = null
async function onOpen(){
  const active = document.activeElement
  opener = active instanceof HTMLElement && active !== document.body ? active : null
  if(!opener && props.returnFocus instanceof HTMLElement) opener = props.returnFocus
  init()
  setLocked(true)
  document.addEventListener('keydown', onKeydown, true)
  window.addEventListener('beforeunload', onBeforeUnload)
  await nextTick()
  const first = chooseBtnRef.value || dialogRef.value
  first?.focus({ preventScroll: true })
}

function onClosed(){
  pickToken++
  setLocked(false)
  document.removeEventListener('keydown', onKeydown, true)
  window.removeEventListener('beforeunload', onBeforeUnload)
  const el = opener
  opener = null
  if(el && el.isConnected){
    nextTick(() => { try{ el.focus({ preventScroll: true }) }catch{ /* ignore */ } })
  }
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
/* Dialog chrome mirrors EntryEditor.vue (same class names, styles copied because both are scoped) */
.ee-backdrop {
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

.ee-card {
  position: relative;
  display: flex;
  flex-direction: column;
  width: min(480px, 100%);
  max-height: min(90vh, 900px);
  max-height: min(90dvh, 900px);
  border-radius: 20px;
  border: 1px solid var(--surface-border);
  background: linear-gradient(var(--surface), var(--surface)), var(--bg-secondary);
  color: var(--text-primary);
  box-shadow: var(--shadow), 0 30px 80px -30px rgba(0, 0, 0, 0.55);
  overflow: hidden;
}
.ee-card:focus { outline: none; }

.ee-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 20px 20px 16px 24px;
  border-bottom: 1px solid var(--surface-border);
}
.ee-kicker {
  margin: 0 0 2px;
  font-size: .75rem;
  font-weight: 700;
  letter-spacing: .08em;
  text-transform: uppercase;
  color: var(--accent);
}
.ee-title {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}
.ee-close {
  flex: 0 0 auto;
  width: 40px;
  height: 40px;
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
.ee-close:hover:not(:disabled) { color: var(--accent); background: var(--accent-soft); }
.ee-close:disabled { opacity: .5; cursor: not-allowed; }

.ee-body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 20px 24px 24px;
}

.ee-alert {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-top: 20px;
  padding: 12px 14px;
  border-radius: 12px;
  border: 1px solid color-mix(in srgb, var(--danger-text) 35%, transparent);
  background: color-mix(in srgb, var(--danger-text) 12%, transparent);
  color: var(--danger-text);
  font-size: .9rem;
}
.ee-alert > i { margin-top: 3px; }
.ee-alert-msg { margin: 0; }
.ee-alert-msg + .ee-alert-msg { margin-top: 6px; }
.ee-alert a { color: inherit; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; }

.ee-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  padding: 14px 20px 14px 24px;
  border-top: 1px solid var(--surface-border);
  background: linear-gradient(var(--surface), var(--surface)), var(--bg-secondary);
}
.ee-foot-actions { display: flex; gap: 10px; margin-left: auto; flex-wrap: wrap; justify-content: flex-end; }
.ee-foot.is-confirming {
  background:
    linear-gradient(color-mix(in srgb, var(--danger-text) 10%, transparent), color-mix(in srgb, var(--danger-text) 10%, transparent)),
    linear-gradient(var(--surface), var(--surface)),
    var(--bg-secondary);
}
.ee-confirm-text { margin: 0; flex: 1 1 220px; font-size: .92rem; color: var(--text-primary); }

.ee-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 44px;
  padding: 10px 20px;
  border-radius: 999px;
  border: 1px solid transparent;
  font: inherit;
  font-weight: 700;
  font-size: .95rem;
  cursor: pointer;
  transition: background .2s ease, border-color .2s ease, color .2s ease, transform .2s ease;
}
.ee-btn:disabled { opacity: .7; cursor: not-allowed; }
.ee-btn-primary { background: var(--accent); color: var(--accent-contrast); min-width: 120px; }
.ee-btn-primary:hover:not(:disabled):not([aria-disabled="true"]) { background: var(--accent-hover); transform: translateY(-1px); }
.ee-btn-primary:disabled { opacity: .55; cursor: not-allowed; }
.ee-btn[aria-disabled="true"] { opacity: .75; cursor: progress; }
.ee-btn-ghost { background: transparent; border-color: var(--surface-border); color: var(--text-primary); }
.ee-btn-ghost:hover:not(:disabled) { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }
.ee-btn-danger { background: transparent; color: var(--danger-text); padding-left: 14px; padding-right: 14px; }
.ee-btn-danger:hover:not(:disabled) { background: color-mix(in srgb, var(--danger-text) 12%, transparent); }
.ee-btn-danger-solid { background: var(--danger-text); color: var(--bg-primary); }
.ee-btn-danger-solid:hover:not(:disabled):not([aria-disabled="true"]) { filter: brightness(1.08); transform: translateY(-1px); }

.ee-spinner {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 2px solid currentColor;
  border-right-color: transparent;
}

/* ── Photo-specific ── */
.pe-preview {
  position: relative;
  width: min(240px, 62vw);
  aspect-ratio: 1;
  margin: 4px auto 0;
  border-radius: 50%;
  border: 6px solid var(--surface);
  box-shadow: 0 0 0 3px var(--gold), var(--shadow);
  overflow: hidden;
  background: var(--bg-primary);
}
.pe-preview.is-dragging { box-shadow: 0 0 0 3px var(--accent), 0 0 0 9px var(--accent-soft), var(--shadow); }
.pe-img { display: block; width: 100%; height: 100%; object-fit: cover; }
.pe-monogram {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  background: var(--hero-gradient);
  color: #fff;
  font-size: clamp(3rem, 2rem + 4vw, 4.75rem);
  font-weight: 800;
  letter-spacing: -0.04em;
}
.pe-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(2, 6, 23, 0.55);
  color: #fff;
  font-size: 2rem;
}
.pe-overlay .ee-spinner { width: 32px; height: 32px; border-width: 3px; }

.pe-status {
  margin: 18px 0 0;
  text-align: center;
  font-size: .92rem;
  font-weight: 600;
  color: var(--text-secondary);
}
.pe-actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 14px; }
.pe-hint { margin: 12px 0 0; text-align: center; font-size: .82rem; color: var(--muted); }
.pe-warning {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin: 12px 0 0;
  font-size: .88rem;
  font-weight: 600;
  color: var(--danger-text);
  text-align: center;
}

/* Motion (only when the user hasn't asked for less) */
@media (prefers-reduced-motion: no-preference) {
  .ee-spinner { animation: pe-spin .8s linear infinite; }
  .ee-fade-enter-active, .ee-fade-leave-active { transition: opacity .2s ease; }
  .ee-fade-enter-active .ee-card, .ee-fade-leave-active .ee-card { transition: transform .22s ease, opacity .22s ease; }
  .ee-fade-enter-from .ee-card, .ee-fade-leave-to .ee-card { transform: translateY(12px) scale(.98); opacity: 0; }
}
@media (prefers-reduced-motion: reduce) {
  .ee-btn, .ee-close { transition: none; }
  .ee-btn:hover:not(:disabled) { transform: none; }
}
.ee-fade-enter-from, .ee-fade-leave-to { opacity: 0; }
@keyframes pe-spin { to { transform: rotate(360deg); } }

/* Phones: full-screen sheet */
@media (max-width: 559.98px) {
  .ee-backdrop { padding: 0; align-items: stretch; }
  .ee-card {
    width: 100%;
    max-height: none;
    height: 100%;
    border-radius: 0;
    border: none;
  }
  .ee-head { padding: 16px 12px 12px 16px; }
  .ee-body { padding: 18px 16px 20px; }
  .ee-foot { padding: 12px 16px calc(12px + env(safe-area-inset-bottom, 0px)); }
  .ee-foot-actions { width: 100%; }
  .ee-foot-actions .ee-btn { flex: 1 1 0; }
  .ee-foot:not(.is-confirming) .ee-btn-danger { order: 2; flex: 1 1 0; }
  .ee-confirm-text { flex-basis: 100%; }
}
</style>
