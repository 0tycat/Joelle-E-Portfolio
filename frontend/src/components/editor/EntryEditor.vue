<template>
  <Teleport to="body">
    <Transition name="ee-fade">
      <div
        v-if="open && schema"
        class="ee-backdrop"
        @pointerdown="onBackdropDown"
        @click="onBackdropClick"
      >
        <div
          ref="dialogRef"
          class="ee-card"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="`${uid}-title`"
          :aria-busy="busy ? 'true' : 'false'"
          tabindex="-1"
        >
          <header class="ee-head">
            <div class="ee-head-text">
              <p class="ee-kicker">{{ schema.title }}</p>
              <h2 :id="`${uid}-title`" class="ee-title">{{ heading }}</h2>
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

          <form :id="`${uid}-form`" ref="bodyRef" class="ee-body" novalidate @submit.prevent="save()">
            <p v-if="!isNew && archived" class="ee-archived-note">
              <i class="fas fa-box-archive" aria-hidden="true"></i>
              <span>
                <strong>Archived — hidden from visitors.</strong>
                Only you can see it while signed in. Choose Unarchive to show it on the site again.
              </span>
            </p>
            <p class="ee-required-note"><span aria-hidden="true">*</span> Required</p>

            <div class="ee-grid">
              <div
                v-for="f in fields"
                :key="f.key"
                class="ee-field"
                :class="{ 'is-half': f.half, 'is-invalid': !!errors[f.key] }"
              >
                <label :for="fieldId(f.key)">
                  {{ f.label }}<span v-if="f.required" class="ee-req" aria-hidden="true"> *</span>
                </label>

                <textarea
                  v-if="f.type === 'textarea'"
                  :id="fieldId(f.key)"
                  v-model="form[f.key]"
                  class="ee-input ee-textarea"
                  :rows="rowsFor(f)"
                  :placeholder="f.placeholder"
                  :required="!!f.required"
                  :aria-required="f.required ? 'true' : undefined"
                  :aria-invalid="errors[f.key] ? 'true' : undefined"
                  :aria-describedby="describedBy(f)"
                  :readonly="busy"
                  @keydown="f.bullets && onBulletKeydown($event)"
                  @focus="f.bullets && onBulletFocus(f)"
                  @blur="f.bullets && onBulletBlur(f)"
                ></textarea>

                <div v-else-if="f.type === 'select'" class="ee-select-wrap">
                  <select
                    :id="fieldId(f.key)"
                    v-model="form[f.key]"
                    class="ee-input ee-select"
                    :required="!!f.required"
                    :aria-required="f.required ? 'true' : undefined"
                    :aria-invalid="errors[f.key] ? 'true' : undefined"
                    :aria-describedby="describedBy(f)"
                    :disabled="busy || optionState[f.key]?.loading"
                  >
                    <option v-if="!hasBlankOption(f)" value="" :disabled="!!f.required">
                      {{ optionState[f.key]?.loading ? 'Loading…' : (f.placeholder || 'Choose…') }}
                    </option>
                    <option v-for="o in optionsFor(f)" :key="o.value" :value="o.value">{{ o.label }}</option>
                  </select>
                  <i class="fas fa-chevron-down ee-select-caret" aria-hidden="true"></i>
                </div>

                <input
                  v-else
                  :id="fieldId(f.key)"
                  v-model="form[f.key]"
                  class="ee-input"
                  :type="f.type === 'date' ? 'date' : f.type === 'url' ? 'url' : 'text'"
                  :inputmode="f.type === 'url' ? 'url' : undefined"
                  :placeholder="f.type === 'date' ? undefined : f.placeholder"
                  :list="f.suggestions ? `${fieldId(f.key)}-list` : undefined"
                  :required="!!f.required"
                  :aria-required="f.required ? 'true' : undefined"
                  :aria-invalid="errors[f.key] ? 'true' : undefined"
                  :aria-describedby="describedBy(f)"
                  :readonly="busy"
                  autocomplete="off"
                  spellcheck="true"
                />
                <datalist v-if="f.suggestions" :id="`${fieldId(f.key)}-list`">
                  <option v-for="s in f.suggestions" :key="s" :value="s"></option>
                </datalist>

                <p v-if="optionState[f.key]?.error" class="ee-field-error" role="alert">
                  <i class="fas fa-circle-exclamation" aria-hidden="true"></i>
                  {{ optionState[f.key].error }}
                  <button type="button" class="ee-link-btn" @click="loadOptions(true)">Try again</button>
                </p>
                <p v-if="f.help" :id="`${fieldId(f.key)}-help`" class="ee-help">{{ f.help }}</p>
                <p v-if="errors[f.key]" :id="`${fieldId(f.key)}-err`" class="ee-field-error">
                  <i class="fas fa-circle-exclamation" aria-hidden="true"></i> {{ errors[f.key] }}
                </p>
              </div>
            </div>

            <section v-if="schema.logo" class="ee-section" :aria-labelledby="`${uid}-logo-h`">
              <h3 :id="`${uid}-logo-h`" class="ee-section-title">Logo</h3>
              <LogoField
                v-model:file="logoFile"
                v-model:removed="logoRemoved"
                :current-src="logoCurrent"
                :loading="logoLoading"
                :disabled="busy"
                :max-bytes="LOGO_MAX_BYTES"
              />
            </section>

            <section v-if="schema.files" class="ee-section" :aria-labelledby="`${uid}-files-h`">
              <h3 :id="`${uid}-files-h`" class="ee-section-title">Files and images</h3>
              <FilesField
                v-model:removed="removedFiles"
                v-model:queued="queuedFiles"
                :existing="existingFiles"
                :loading="filesLoading"
                :load-error="filesError"
                :disabled="busy"
                :max-bytes="FILE_MAX_BYTES"
                :list-label="`Files attached to this ${schema.singular}`"
                @open="openExisting"
              />
            </section>

            <div v-if="formError" class="ee-alert" role="alert">
              <i class="fas fa-circle-exclamation" aria-hidden="true"></i>
              <div>
                <p class="ee-alert-msg">{{ formError }}</p>
                <p v-if="sessionExpired" class="ee-alert-msg">
                  <a href="/login" target="_blank" rel="noopener">Log in again in a new tab</a>,
                  then come back and press Save. Your edits are kept here.
                </p>
              </div>
            </div>
          </form>

          <footer class="ee-foot" :class="{ 'is-confirming': confirmDelete }">
            <template v-if="confirmDelete">
              <p :id="`${uid}-del-q`" class="ee-confirm-text" aria-live="polite">
                Delete <strong>{{ entryName }}</strong> permanently? This can't be undone.
              </p>
              <div class="ee-foot-actions">
                <button
                  ref="keepBtnRef"
                  type="button"
                  class="ee-btn ee-btn-ghost"
                  :disabled="deleting"
                  :aria-describedby="`${uid}-del-q`"
                  @click="cancelDelete"
                >
                  Keep it
                </button>
                <button
                  type="button"
                  class="ee-btn ee-btn-danger-solid"
                  :aria-disabled="deleting ? 'true' : undefined"
                  :aria-describedby="`${uid}-del-q`"
                  @click="doDelete"
                >
                  <span v-if="deleting" class="ee-spinner" aria-hidden="true"></span>
                  {{ deleting ? 'Deleting…' : 'Yes, delete permanently' }}
                </button>
              </div>
            </template>
            <template v-else>
              <button
                v-if="!isNew"
                ref="deleteBtnRef"
                type="button"
                class="ee-btn ee-btn-danger"
                :disabled="busy"
                @click="askDelete"
              >
                <i class="fas fa-trash" aria-hidden="true"></i> Delete
              </button>
              <!-- Saves straight away (together with any unsaved edits); the editor stays open -->
              <button
                v-if="!isNew"
                type="button"
                class="ee-btn ee-btn-ghost ee-btn-archive"
                :aria-disabled="busy ? 'true' : undefined"
                @click="toggleArchived"
              >
                <span v-if="archiving" class="ee-spinner" aria-hidden="true"></span>
                <i v-else :class="archived ? 'fas fa-box-open' : 'fas fa-box-archive'" aria-hidden="true"></i>
                {{ archiveLabel }}
              </button>
              <div class="ee-foot-actions">
                <button type="button" class="ee-btn ee-btn-ghost" :disabled="busy" @click="requestClose">Cancel</button>
                <button type="submit" :form="`${uid}-form`" class="ee-btn ee-btn-primary" :aria-disabled="busy ? 'true' : undefined">
                  <span v-if="saving" class="ee-spinner" aria-hidden="true"></span>
                  {{ saving ? (savingStep || 'Saving…') : 'Save' }}
                </button>
              </div>
            </template>
            <!-- Always rendered so screen readers announce archive / unarchive results -->
            <p class="ee-foot-status" role="status" aria-live="polite">{{ archiveStatus }}</p>
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { COLLECTIONS } from '../../lib/editorSchemas.js'
import {
  createEntry, updateEntry, deleteEntry, newIdFrom, fetchEntry,
  uploadEntryFiles, clearEntryFiles, uploadEntryLogo, clearEntryLogo,
  SESSION_EXPIRED_MSG, FILE_MAX_BYTES, LOGO_MAX_BYTES
} from '../../lib/api.js'
import { lockScroll, unlockScroll } from '../../lib/scrollLock.js'
import { parseStoredFiles, describeStored, storedToFile, openStored, logoSrc } from './fileUtils.js'
import LogoField from './LogoField.vue'
import FilesField from './FilesField.vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  // Key of COLLECTIONS: projects | activities | work | community | education | skills
  collection: { type: String, default: 'projects' },
  // Row to edit (needs at least `id` + the schema fields); null = create a new entry
  item: { type: Object, default: null },
  // New entries only: starting values for schema fields, e.g. { linked_entry: 'work:6' }.
  // They count as the untouched state, so closing without typing doesn't ask to discard.
  initial: { type: Object, default: null }
})
// saved:   { collection, id, partial?, keepOpen? }  — partial: true when the row was written but a
//          later step (logo/files) failed and the editor was then closed; keepOpen: true after
//          Archive / Unarchive (refresh the page behind, but leave the editor open)
// deleted: { collection, id }
const emit = defineEmits(['close', 'saved', 'deleted'])

const uid = `ee-${Math.random().toString(36).slice(2, 9)}`
const schema = computed(() => COLLECTIONS[props.collection] || null)
const fields = computed(() => schema.value?.fields || [])

// ── State ────────────────────────────────────────────────────────────────────
const form = reactive({})
const errors = reactive({})
const optionState = reactive({})
const formError = ref('')
const sessionExpired = ref(false)
const saving = ref(false)
const savingStep = ref('')
const deleting = ref(false)
const confirmDelete = ref(false)
const currentId = ref(null)       // id being edited (also set right after a create)
const partialSaved = ref(false)   // row written, but a later step failed
const baseline = ref('')          // normalised payload JSON of the last saved/loaded values
const archived = ref(false)       // row's archived flag (hidden from visitors when true)
const archiving = ref(false)
const archiveStatus = ref('')     // short confirmation for the footer's live region
let originalRow = null

const logoCurrent = ref('')
const logoFile = ref(null)
const logoRemoved = ref(false)
const logoLoading = ref(false)

const storedFiles = ref([])       // raw stored strings (base64 / hex)
const filesLoading = ref(false)
const filesError = ref('')
const removedFiles = ref([])
const queuedFiles = ref([])

const dialogRef = ref(null)
const bodyRef = ref(null)
const deleteBtnRef = ref(null)
const keepBtnRef = ref(null)

const busy = computed(() => saving.value || deleting.value || archiving.value)
const isNew = computed(() => currentId.value == null)
const heading = computed(() => `${isNew.value ? 'Add' : 'Edit'} ${schema.value?.singular || 'entry'}`)
const entryName = computed(() => {
  const s = schema.value
  if(!s) return 'this entry'
  return s.displayName({ ...(originalRow || {}), ...form })
})
const existingFiles = computed(() => storedFiles.value.map((s, i) => describeStored(s, i)))

const fieldsDirty = computed(() => JSON.stringify(normalise(form)) !== baseline.value)
const isDirty = computed(() =>
  fieldsDirty.value ||
  !!logoFile.value || logoRemoved.value ||
  removedFiles.value.length > 0 || queuedFiles.value.length > 0
)
const archiveLabel = computed(() => {
  if(archiving.value) return archived.value ? 'Unarchiving…' : 'Archiving…'
  // Unsaved edits go out with the archive change (see toggleArchived), so say so
  if(isDirty.value) return archived.value ? 'Save & unarchive' : 'Save & archive'
  return archived.value ? 'Unarchive' : 'Archive'
})

// ── Helpers ──────────────────────────────────────────────────────────────────
function fieldId(key){ return `${uid}-${key}` }

function describedBy(f){
  const ids = []
  if(f.help) ids.push(`${fieldId(f.key)}-help`)
  if(errors[f.key]) ids.push(`${fieldId(f.key)}-err`)
  return ids.length ? ids.join(' ') : undefined
}

function rowsFor(f){
  const lines = String(form[f.key] || '').split('\n').length
  return Math.min(16, Math.max(f.rows || 3, lines + 1))
}

function toFormValue(f, v){
  if(v == null) return ''
  if(f.type === 'date') return String(v).slice(0, 10)
  return String(v)
}

// Tidy a textarea: unify newlines, drop trailing spaces, and (bullet fields) empty bullets
function cleanText(v, bullets){
  let lines = String(v).replace(/\r\n?/g, '\n').split('\n').map((l) => l.replace(/\s+$/, ''))
  if(bullets) lines = lines.filter((l) => !/^\s*[•\-*]?\s*$/.test(l))
  return lines.join('\n').trim()
}

// Form values → API payload (empty → null, ints cast, links get https://)
function normalise(values){
  const out = {}
  for(const f of fields.value){
    let v = values[f.key]
    if(typeof v === 'string'){
      v = f.type === 'textarea' ? cleanText(v, f.bullets) : v.trim()
      if(f.type === 'url' && v && !/^[a-z][a-z0-9+.-]*:/i.test(v)) v = `https://${v}`
    }
    if(v === '' || v === undefined) v = null
    if(v != null && f.cast === 'int'){
      const n = Number(v)
      if(Number.isInteger(n)) v = n
    }
    out[f.key] = v
  }
  return out
}

function resetBaseline(){ baseline.value = JSON.stringify(normalise(form)) }

function clearObject(obj){ for(const k of Object.keys(obj)) delete obj[k] }

function friendlyMessage(err){
  const msg = err?.message || ''
  if(err?.name === 'AbortError') return 'The server took too long to answer. Please try again.'
  if(err instanceof TypeError && /fetch|network|load failed/i.test(msg)){
    return 'Could not reach the server. Check your connection and try again (the server may be waking up).'
  }
  return msg || 'Something went wrong. Please try again.'
}

// ── Open / init ──────────────────────────────────────────────────────────────
let loadToken = 0
let initKey = ''
function entryKey(){ return `${props.collection}:${props.item?.id ?? 'new'}` }

function init(){
  const s = schema.value
  const item = props.item
  loadToken++
  pendingReload = null
  initKey = entryKey()
  originalRow = item ? { ...item } : null
  currentId.value = item?.id ?? null

  clearObject(form)
  clearObject(errors)
  const start = item || props.initial
  for(const f of fields.value) form[f.key] = toFormValue(f, start?.[f.key])
  resetBaseline()

  formError.value = ''
  sessionExpired.value = false
  saving.value = false
  savingStep.value = ''
  deleting.value = false
  confirmDelete.value = false
  partialSaved.value = false
  archived.value = item?.archived === true
  archiving.value = false
  archiveStatus.value = ''

  logoFile.value = null
  logoRemoved.value = false
  logoLoading.value = false
  logoCurrent.value = s?.logo ? logoSrc(item?.[s.logoKey]) : ''

  storedFiles.value = []
  removedFiles.value = []
  queuedFiles.value = []
  filesError.value = ''
  filesLoading.value = false

  if(!s) return
  loadOptions()
  // The page strips file blobs (and very large logos) from the rows it caches,
  // so fetch the live row for anything we can't see in `item`.
  const needsFiles = s.files
  const needsLogo = s.logo && !(item && s.logoKey in item)
  if(currentId.value != null && (needsFiles || needsLogo)) loadFullRow({ files: needsFiles, logo: needsLogo })
}

let saveSeq = 0          // bumps on every save attempt
let pendingReload = null // row load that finished during a save; re-run once it's done

async function loadFullRow({ files, logo }){
  const token = ++loadToken
  const seq = saveSeq
  const s = schema.value
  const id = currentId.value
  let deferred = false
  if(files) filesLoading.value = true
  if(logo) logoLoading.value = true
  try{
    const row = await fetchEntry(s.apiCollection, id)
    if(token !== loadToken || !props.open) return
    if(saving.value || archiving.value || seq !== saveSeq){
      // A save ran meanwhile, so this row may be stale. Keep the loading state
      // (adding files stays blocked) and fetch again once the save is over.
      deferred = true
      if(saving.value || archiving.value) pendingReload = { files, logo }
      else loadFullRow({ files, logo })
      return
    }
    originalRow = { ...(originalRow || {}), ...row }
    archived.value = row?.archived === true
    if(files) storedFiles.value = parseStoredFiles(row?.[s.fileKey])
    if(s.logo && !logoFile.value && !logoRemoved.value) logoCurrent.value = logoSrc(row?.[s.logoKey])
    // The cached row may be stale: take the live values unless the user already started typing
    if(!fieldsDirty.value){
      for(const f of fields.value) form[f.key] = toFormValue(f, row?.[f.key])
      resetBaseline()
    }
  }catch(err){
    if(token !== loadToken) return
    if(files){
      filesError.value = `Couldn't load the attached files (${friendlyMessage(err)}). ` +
        'You can still edit the text; close and reopen this to manage files.'
    }
  }finally{
    if(token === loadToken && !deferred){
      filesLoading.value = false
      logoLoading.value = false
    }
  }
}

async function loadOptions(retry = false){
  for(const f of fields.value){
    if(f.type !== 'select') continue
    if(Array.isArray(f.options)){
      optionState[f.key] = { loading: false, error: '', items: f.options }
      continue
    }
    if(typeof f.options !== 'function') continue
    const prev = optionState[f.key]
    // `fresh` loaders run on every open (their choices change, e.g. the list of entries)
    if(prev?.items?.length && !retry && !f.fresh) continue
    optionState[f.key] = { loading: true, error: '', items: prev?.items || [] }
    try{
      const items = await f.options()
      optionState[f.key] = { loading: false, error: '', items: Array.isArray(items) ? items : [] }
    }catch(err){
      optionState[f.key] = { loading: false, error: `Couldn't load the choices (${friendlyMessage(err)}).`, items: [] }
    }
  }
}

// Loaded options, plus the current value if it isn't among them (so it isn't silently lost)
function optionsFor(f){
  const items = (optionState[f.key]?.items || []).map((o) => ({ value: String(o.value), label: o.label }))
  const v = form[f.key]
  if(v !== '' && v != null && !optionState[f.key]?.loading && !items.some((o) => o.value === String(v))){
    const label = originalRow?.[`${f.key}_label`] || `Current (${v})`
    return [{ value: String(v), label }, ...items]
  }
  return items
}
// A loader may offer its own '' choice (e.g. "Not linked"); then the generic placeholder is dropped
function hasBlankOption(f){
  return (optionState[f.key]?.items || []).some((o) => String(o.value) === '')
}

// ── Validation ───────────────────────────────────────────────────────────────
const END_FOR_START = { end_date: 'start_date', finish_date: 'start_date' }

function validate(){
  clearObject(errors)
  const values = normalise(form)
  for(const f of fields.value){
    const v = values[f.key]
    if(f.required && (v == null || v === '')){
      errors[f.key] = f.type === 'select' ? 'Please choose an option.' : 'Please fill this in.'
      continue
    }
    if(v != null && f.type === 'url' && /\s/.test(v)){
      errors[f.key] = 'Links can’t contain spaces. Paste the full address, e.g. https://example.com.'
    }
    if(v != null && f.type === 'date' && !/^\d{4}-\d{2}-\d{2}$/.test(v)){
      errors[f.key] = 'Please pick a full date.'
    }
    const startKey = END_FOR_START[f.key]
    if(startKey && v && values[startKey] && v < values[startKey] && !errors[f.key]){
      errors[f.key] = 'The end date is before the start date.'
    }
  }
  return fields.value.find((f) => errors[f.key])?.key || null
}

function focusField(key){
  const el = document.getElementById(fieldId(key))
  if(!el) return
  el.focus({ preventScroll: true })
  el.scrollIntoView({ block: 'center', behavior: prefersReducedMotion() ? 'auto' : 'smooth' })
}

function prefersReducedMotion(){
  return typeof window !== 'undefined' && window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

// Live-clear a field's error once it's fixed
watch(form, () => {
  for(const key of Object.keys(errors)){
    const f = fields.value.find((x) => x.key === key)
    if(f && String(form[key] || '').trim() && errors[key] === 'Please fill this in.') delete errors[key]
    if(f && f.type === 'select' && form[key] !== '' && errors[key] === 'Please choose an option.') delete errors[key]
  }
})

// ── Bullet textareas ─────────────────────────────────────────────────────────
function insertText(el, text, start, end){
  el.setRangeText(text, start, end, 'end')
  el.dispatchEvent(new Event('input', { bubbles: true }))
}

function onBulletKeydown(e){
  if(e.key !== 'Enter' || e.shiftKey || e.altKey || e.ctrlKey || e.metaKey || e.isComposing || busy.value) return
  const el = e.target
  const { selectionStart: start, selectionEnd: end, value } = el
  const lineStart = value.lastIndexOf('\n', start - 1) + 1
  const line = value.slice(lineStart, start)
  if(start === end && /^\s*•\s*$/.test(line)){
    // Enter on an empty bullet ends the list
    e.preventDefault()
    insertText(el, '', lineStart, start)
  } else if(/^\s*•/.test(line) || value.trim() === ''){
    e.preventDefault()
    insertText(el, '\n• ', start, end)
  }
}

function onBulletFocus(f){
  if(!busy.value && !String(form[f.key] || '').trim()) form[f.key] = '• '
}
function onBulletBlur(f){
  if(/^\s*•?\s*$/.test(String(form[f.key] || ''))) form[f.key] = ''
}

// ── Save ─────────────────────────────────────────────────────────────────────
// extra: non-form fields to write with an EXISTING entry's details in the same PUT
// (only { archived } from toggleArchived). When given, the editor stays open afterwards.
async function save(extra = null){
  if(busy.value || !schema.value) return
  formError.value = ''
  sessionExpired.value = false
  archiveStatus.value = ''
  const bad = validate()
  if(bad){
    focusField(bad)
    return
  }

  const s = schema.value
  const api = s.apiCollection
  saveSeq++
  saving.value = true
  savingStep.value = 'Saving…'
  let step = 'details'
  const uploaded = { files: false, logo: false }
  try{
    const payload = normalise(form)
    let id = currentId.value
    if(id == null){
      const res = await createEntry(api, payload)
      id = newIdFrom(res)
      if(id == null) throw new Error('The entry was saved, but the server did not return its id. Refresh the page to see it.')
      currentId.value = id
      partialSaved.value = true
    } else {
      // Send only what changed (PUT with no fields is a 400, and untouched
      // empty fields don't need to be written)
      const before = JSON.parse(baseline.value || '{}')
      const changes = {}
      for(const [k, v] of Object.entries(payload)){
        if(JSON.stringify(v) !== JSON.stringify(before[k])) changes[k] = v
      }
      if(extra) Object.assign(changes, extra)
      if(Object.keys(changes).length){
        await updateEntry(api, id, changes)
        partialSaved.value = true
        if(typeof extra?.archived === 'boolean') setArchivedState(extra.archived)
      }
    }
    resetBaseline()
    originalRow = { ...(originalRow || {}), ...payload, id }

    if(s.logo && (logoFile.value || logoRemoved.value)){
      step = 'logo'
      if(logoFile.value){
        savingStep.value = 'Uploading logo…'
        await uploadEntryLogo(api, id, logoFile.value)
        logoFile.value = null
        uploaded.logo = true
      } else {
        savingStep.value = 'Removing logo…'
        await clearEntryLogo(api, id)
        logoCurrent.value = ''
        logoRemoved.value = false
      }
      partialSaved.value = true
    }

    if(s.files && (queuedFiles.value.length || removedFiles.value.length)){
      step = 'files'
      savingStep.value = queuedFiles.value.length ? 'Uploading files…' : 'Removing files…'
      // The backend replaces ALL stored files on upload, so send kept + new together
      const kept = storedFiles.value
        .map((v, i) => ({ v, i }))
        .filter(({ i }) => !removedFiles.value.includes(i))
      let keptFiles
      try{
        keptFiles = kept.map(({ v, i }) => storedToFile(v, i))
      }catch{
        throw new Error('Couldn’t read the existing files, so nothing was changed. Close and reopen this, then try again.')
      }
      const outgoing = [...keptFiles, ...queuedFiles.value]
      if(outgoing.length) await uploadEntryFiles(api, id, outgoing)
      else await clearEntryFiles(api, id, storedFiles.value.length)
      storedFiles.value = kept.map(({ v }) => v)
      removedFiles.value = []
      queuedFiles.value = []
      partialSaved.value = true
      uploaded.files = true
    }

    partialSaved.value = false
    saving.value = false
    savingStep.value = ''
    if(extra && (uploaded.files || uploaded.logo)){
      // The editor stays open, but storedFiles / logoCurrent don't include what was
      // just uploaded. Re-read the live row (runs from `finally`, once saving is
      // over) so a later save doesn't send a stale file list and drop the new files.
      pendingReload = {
        files: uploaded.files || !!pendingReload?.files,
        logo: uploaded.logo || !!pendingReload?.logo,
      }
    }
    if(typeof extra?.archived === 'boolean') archiveStatus.value = `Changes saved. ${archiveMessage(extra.archived)}`
    emit('saved', { collection: props.collection, id, ...(extra ? { keepOpen: true } : {}) })
  }catch(err){
    const msg = friendlyMessage(err)
    sessionExpired.value = err?.message === SESSION_EXPIRED_MSG
    formError.value =
      step === 'logo' ? `Your details were saved, but the logo couldn’t be updated: ${msg}` :
      step === 'files' ? `Your details were saved, but the files couldn’t be updated: ${msg}` :
      msg
    await nextTick()
    bodyRef.value?.querySelector('.ee-alert')?.scrollIntoView({ block: 'nearest' })
  }finally{
    saving.value = false
    savingStep.value = ''
    runPendingReload()
  }
}

function runPendingReload(){
  if(!pendingReload) return
  const again = pendingReload
  pendingReload = null
  if(props.open && currentId.value != null) loadFullRow(again)
}

// ── Archive / unarchive (existing entries) ───────────────────────────────────
// Archived rows stay in the database; the API just stops sending them to visitors.
function setArchivedState(value){
  archived.value = value
  originalRow = { ...(originalRow || {}), archived: value }
}
function archiveMessage(value){
  const what = schema.value?.singular || 'entry'
  return value
    ? `Archived. Visitors can no longer see this ${what}.`
    : `Unarchived. This ${what} is visible to visitors again.`
}

async function toggleArchived(){
  if(busy.value || isNew.value || !schema.value) return
  const next = !archived.value
  // Unsaved edits are never silently dropped: they go out in the same request
  // (the button says "Save & archive"), through the normal save and its validation
  if(isDirty.value) return save({ archived: next })

  formError.value = ''
  sessionExpired.value = false
  archiveStatus.value = ''
  archiving.value = true
  saveSeq++ // a row load still in flight is now stale (see loadFullRow)
  const id = currentId.value
  try{
    await updateEntry(schema.value.apiCollection, id, { archived: next })
    setArchivedState(next)
    archiveStatus.value = archiveMessage(next)
    emit('saved', { collection: props.collection, id, keepOpen: true })
  }catch(err){
    // e.g. 409 "Archiving isn't set up yet: run …" is shown as the server wrote it
    sessionExpired.value = err?.message === SESSION_EXPIRED_MSG
    formError.value = `Couldn’t ${next ? 'archive' : 'unarchive'}: ${friendlyMessage(err)}`
    await nextTick()
    bodyRef.value?.querySelector('.ee-alert')?.scrollIntoView({ block: 'nearest' })
  }finally{
    archiving.value = false
    runPendingReload()
  }
}

// ── Delete (two-step) ────────────────────────────────────────────────────────
async function askDelete(){
  formError.value = ''
  confirmDelete.value = true
  await nextTick()
  keepBtnRef.value?.focus()
}
async function cancelDelete(){
  confirmDelete.value = false
  await nextTick()
  deleteBtnRef.value?.focus()
}
async function doDelete(){
  if(deleting.value || currentId.value == null) return
  deleting.value = true
  formError.value = ''
  sessionExpired.value = false
  const id = currentId.value
  try{
    await deleteEntry(schema.value.apiCollection, id)
    partialSaved.value = false
    // Nothing left to lose: don't nag about unsaved edits
    logoFile.value = null
    logoRemoved.value = false
    removedFiles.value = []
    queuedFiles.value = []
    resetBaseline()
    emit('deleted', { collection: props.collection, id })
  }catch(err){
    sessionExpired.value = err?.message === SESSION_EXPIRED_MSG
    formError.value = `Couldn’t delete: ${friendlyMessage(err)}`
  }finally{
    deleting.value = false
  }
}

// ── Files ────────────────────────────────────────────────────────────────────
function openExisting(index){
  const s = storedFiles.value[index]
  if(!s) return
  try{ openStored(s) }
  catch{ formError.value = 'That file couldn’t be opened.' }
}

// ── Close, focus trap, scroll lock ───────────────────────────────────────────
function requestClose(){
  if(busy.value) return
  if(isDirty.value && !window.confirm('You have unsaved changes. Close and discard them?')) return
  if(partialSaved.value && currentId.value != null){
    emit('saved', { collection: props.collection, id: currentId.value, partial: true })
  }
  partialSaved.value = false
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
    if(confirmDelete.value && !deleting.value){ cancelDelete(); return }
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

function focusFirst(){
  const target =
    // Skip disabled fields (a select is disabled while its choices load)
    bodyRef.value?.querySelector('input:not([type="hidden"]):not([tabindex="-1"]):not([disabled]), textarea:not([disabled]), select:not([disabled])') ||
    dialogRef.value
  target?.focus({ preventScroll: true })
}

let locked = false
function setLocked(on){
  if(on === locked) return
  locked = on
  on ? lockScroll() : unlockScroll()
}

// Unsaved edits: ask before a reload / tab close, or before leaving the page in the app
// (browser or Android Back, a link), not only on the editor's own close buttons.
const LEAVE_MESSAGE = 'You have unsaved changes in the editor. Leave and discard them?'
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
  opener = document.activeElement instanceof HTMLElement && document.activeElement !== document.body
    ? document.activeElement : null
  init()
  if(!schema.value){
    console.warn(`[EntryEditor] unknown collection "${props.collection}"`)
    return
  }
  setLocked(true)
  document.addEventListener('keydown', onKeydown, true)
  window.addEventListener('beforeunload', onBeforeUnload)
  await nextTick()
  focusFirst()
}

function onClosed(){
  loadToken++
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

// Opening a different entry (or collection) without closing first
watch(() => [props.collection, props.item?.id], async () => {
  if(!props.open || entryKey() === initKey) return
  init()
  await nextTick()
  focusFirst()
})

onBeforeUnmount(() => {
  if(props.open) onClosed()
})
</script>

<style scoped>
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
  width: min(680px, 100%);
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

/* Header */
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

/* Scrolling body */
.ee-body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 16px 24px 24px;
}
.ee-required-note { margin: 0 0 12px; font-size: .8rem; color: var(--muted); }
.ee-required-note span, .ee-req { color: var(--danger-text); }

/* Editing an archived entry */
.ee-archived-note {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin: 0 0 14px;
  padding: 10px 14px;
  border-radius: 12px;
  border: 1px dashed var(--muted);
  background: var(--bg-primary);
  color: var(--text-primary);
  font-size: .9rem;
  line-height: 1.5;
}
.ee-archived-note > i { margin-top: 4px; color: var(--muted); }

.ee-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px 16px;
}
.ee-field { grid-column: 1 / -1; min-width: 0; }
.ee-field.is-half { grid-column: span 1; }

.ee-field label {
  display: block;
  margin-bottom: 8px;
  font-size: .9rem;
  font-weight: 600;
  color: var(--text-secondary);
}

/* Inputs mirror the Login page */
.ee-input {
  display: block;
  width: 100%;
  min-height: 48px;
  padding: 12px 14px;
  border-radius: 12px;
  border: 1px solid var(--surface-border);
  background: var(--bg-primary);
  color: var(--text-primary);
  font: inherit;
  line-height: 1.5;
  transition: border-color .2s ease, box-shadow .2s ease;
}
.ee-input::placeholder { color: var(--muted); opacity: .8; }
.ee-input:hover:not(:disabled) { border-color: var(--muted); }
.ee-input:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 4px var(--accent-soft);
}
.ee-input[aria-invalid="true"] { border-color: var(--danger-text); }
.ee-input[aria-invalid="true"]:focus { box-shadow: 0 0 0 4px color-mix(in srgb, var(--danger-text) 18%, transparent); }
.ee-input:disabled { opacity: .7; cursor: not-allowed; }
.ee-input[readonly] { opacity: .8; cursor: progress; }
.ee-textarea { resize: vertical; min-height: 96px; }
.ee-input[type="date"] { min-width: 0; }
.ee-input[type="date"]::-webkit-calendar-picker-indicator { cursor: pointer; opacity: .75; }

.ee-select-wrap { position: relative; }
.ee-select {
  -webkit-appearance: none;
  appearance: none;
  padding-right: 40px;
  cursor: pointer;
}
.ee-select option { background: var(--bg-primary); color: var(--text-primary); }
.ee-select-caret {
  position: absolute;
  right: 14px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--muted);
  font-size: .8rem;
  pointer-events: none;
}

.ee-help { margin: 6px 0 0; font-size: .82rem; color: var(--muted); }
.ee-field-error {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin: 6px 0 0;
  font-size: .85rem;
  font-weight: 600;
  color: var(--danger-text);
}

.ee-section {
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid var(--surface-border);
}
.ee-section-title {
  margin: 0 0 12px;
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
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

.ee-link-btn {
  padding: 0;
  border: none;
  background: none;
  color: var(--accent);
  font: inherit;
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
}

/* Footer (stays put while the body scrolls) */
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
.ee-btn-primary:disabled, .ee-btn[aria-disabled="true"] { opacity: .75; cursor: progress; }
.ee-btn-ghost { background: transparent; border-color: var(--surface-border); color: var(--text-primary); }
.ee-btn-ghost:hover:not(:disabled) { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }
.ee-btn-danger { background: transparent; color: var(--danger-text); padding-left: 14px; padding-right: 14px; }
.ee-btn-danger:hover:not(:disabled) { background: color-mix(in srgb, var(--danger-text) 12%, transparent); }
.ee-btn-danger-solid { background: var(--danger-text); color: var(--bg-primary); }
.ee-btn-danger-solid:hover:not(:disabled):not([aria-disabled="true"]) { filter: brightness(1.08); transform: translateY(-1px); }
.ee-btn-archive { padding-left: 14px; padding-right: 14px; }

/* Archive / unarchive confirmation: its own line when shown, visually hidden (but still
   announced) while empty */
.ee-foot-status {
  flex: 1 1 100%;
  order: 3;
  margin: 0;
  font-size: .88rem;
  font-weight: 600;
  color: var(--accent);
}
.ee-foot-status:empty {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
}

.ee-spinner {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 2px solid currentColor;
  border-right-color: transparent;
}

/* Motion (only when the user hasn't asked for less) */
@media (prefers-reduced-motion: no-preference) {
  .ee-spinner { animation: ee-spin .8s linear infinite; }
  .ee-fade-enter-active, .ee-fade-leave-active { transition: opacity .2s ease; }
  .ee-fade-enter-active .ee-card, .ee-fade-leave-active .ee-card { transition: transform .22s ease, opacity .22s ease; }
  .ee-fade-enter-from .ee-card, .ee-fade-leave-to .ee-card { transform: translateY(12px) scale(.98); opacity: 0; }
}
@media (prefers-reduced-motion: reduce) {
  .ee-btn, .ee-input, .ee-close { transition: none; }
  .ee-btn:hover:not(:disabled) { transform: none; }
}
.ee-fade-enter-from, .ee-fade-leave-to { opacity: 0; }
@keyframes ee-spin { to { transform: rotate(360deg); } }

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
  .ee-body { padding: 14px 16px 20px; }
  .ee-foot { padding: 12px 16px calc(12px + env(safe-area-inset-bottom, 0px)); }
  .ee-grid { grid-template-columns: minmax(0, 1fr); }
  .ee-field.is-half { grid-column: 1 / -1; }
  .ee-foot-actions { width: 100%; }
  .ee-foot-actions .ee-btn { flex: 1 1 0; }
  .ee-foot:not(.is-confirming) .ee-btn-danger,
  .ee-foot:not(.is-confirming) .ee-btn-archive { order: 2; flex: 1 1 0; }
  .ee-confirm-text { flex-basis: 100%; }
}
</style>
