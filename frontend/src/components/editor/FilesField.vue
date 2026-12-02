<template>
  <div ref="rootRef" class="files-field">
    <p v-if="loading" class="files-note" role="status">
      <span class="spinner" aria-hidden="true"></span> Loading attached files…
    </p>
    <p v-else-if="loadError" class="files-note is-error" role="alert">
      <i class="fas fa-circle-exclamation" aria-hidden="true"></i> {{ loadError }}
    </p>

    <ul v-if="existing.length || queued.length" class="file-list" :aria-label="listLabel">
      <li
        v-for="f in existing"
        :key="`e-${f.index}`"
        class="file-row"
        :class="{ 'is-removing': isRemoved(f.index) }"
      >
        <span class="file-thumb">
          <img v-if="f.thumb" :src="f.thumb" alt="" />
          <i v-else :class="f.icon" aria-hidden="true"></i>
        </span>
        <span class="file-meta">
          <span class="file-name">{{ f.name }}</span>
          <span class="file-sub">
            {{ f.typeLabel }}<template v-if="f.sizeLabel"> · {{ f.sizeLabel }}</template>
            <template v-if="isRemoved(f.index)"> · removed when you save</template>
          </span>
        </span>
        <button
          type="button"
          class="icon-btn"
          :aria-label="`Open ${f.name}`"
          title="Open"
          @click="emit('open', f.index)"
        >
          <i class="fas fa-arrow-up-right-from-square" aria-hidden="true"></i>
        </button>
        <!-- One button for Remove / Keep, so keyboard focus stays on it when it toggles -->
        <button
          type="button"
          class="icon-btn"
          :class="{ danger: !isRemoved(f.index) }"
          :disabled="disabled"
          :aria-label="isRemoved(f.index) ? `Keep ${f.name}` : `Remove ${f.name}`"
          :title="isRemoved(f.index) ? 'Keep' : 'Remove'"
          @click="isRemoved(f.index) ? undoRemove(f) : removeExisting(f)"
        >
          <i :class="isRemoved(f.index) ? 'fas fa-rotate-left' : 'fas fa-trash'" aria-hidden="true"></i>
        </button>
      </li>

      <li v-for="(file, i) in queued" :key="`q-${i}-${file.name}-${file.size}`" class="file-row is-new">
        <span class="file-thumb">
          <i :class="iconForFile(file)" aria-hidden="true"></i>
        </span>
        <span class="file-meta">
          <span class="file-name">{{ file.name }}</span>
          <span class="file-sub">New · {{ formatBytes(file.size) }} · uploaded when you save</span>
        </span>
        <button
          type="button"
          class="icon-btn danger"
          :disabled="disabled"
          :aria-label="`Don't upload ${file.name}`"
          title="Remove"
          data-queued-remove
          @click="removeQueued(i)"
        >
          <i class="fas fa-xmark" aria-hidden="true"></i>
        </button>
      </li>
    </ul>
    <p v-else-if="!loading && !loadError" class="files-note">No files attached yet.</p>

    <div
      class="drop-zone"
      :class="{ 'is-over': dragDepth > 0, 'is-disabled': blocked }"
      @dragenter.prevent="onDragEnter"
      @dragover.prevent
      @dragleave="onDragLeave"
      @drop.prevent="onDrop"
    >
      <i class="fas fa-cloud-arrow-up drop-icon" aria-hidden="true"></i>
      <p class="drop-title">
        Drag files here or
        <button ref="browseBtnRef" type="button" class="link-btn" :disabled="blocked" @click="pick">browse your device</button>
      </p>
      <p class="drop-hint">Images, PDFs or documents, up to {{ formatBytes(maxBytes) }} each.</p>
      <input
        ref="inputRef"
        class="visually-hidden"
        type="file"
        multiple
        :accept="accept || undefined"
        tabindex="-1"
        aria-hidden="true"
        @change="onPick"
      />
    </div>

    <p v-if="warning" class="files-note is-error" role="alert">
      <i class="fas fa-circle-exclamation" aria-hidden="true"></i> {{ warning }}
    </p>
    <p class="visually-hidden" aria-live="polite">{{ announcement }}</p>
  </div>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'
import { formatBytes, iconForFile } from './fileUtils.js'

const props = defineProps({
  existing: { type: Array, default: () => [] }, // [{ index, name, typeLabel, sizeLabel, icon, thumb }]
  removed: { type: Array, default: () => [] },  // indexes of existing files to remove on save
  queued: { type: Array, default: () => [] },   // File objects to upload on save
  loading: { type: Boolean, default: false },
  loadError: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  maxBytes: { type: Number, default: 10 * 1024 * 1024 },
  accept: { type: String, default: '' },
  listLabel: { type: String, default: 'Attached files' }
})
const emit = defineEmits(['update:removed', 'update:queued', 'open'])

const inputRef = ref(null)
const rootRef = ref(null)
const browseBtnRef = ref(null)
const warning = ref('')
const announcement = ref('') // read out by screen readers (polite live region)
const dragDepth = ref(0)

// Can't add files while the existing ones are unknown: the backend replaces them all on upload.
const blocked = computed(() => props.disabled || props.loading || !!props.loadError)

function isRemoved(index){ return props.removed.includes(index) }

function removeExisting(f){
  if(!window.confirm(`Remove ${f.name}? It is deleted when you press Save.`)) return
  emit('update:removed', [...props.removed, f.index])
  announcement.value = `${f.name} will be removed when you save.`
}
function undoRemove(f){
  emit('update:removed', props.removed.filter((i) => i !== f.index))
  announcement.value = `${f.name} will be kept.`
}
async function removeQueued(i){
  const name = props.queued[i]?.name || 'The file'
  const next = props.queued.slice()
  next.splice(i, 1)
  emit('update:queued', next)
  announcement.value = `${name} won't be uploaded.`
  // Its row is gone: move focus to the next (or previous) new file, else the last file's
  // button, else "browse your device", instead of letting it drop to the page
  await nextTick()
  const root = rootRef.value
  if(!root) return
  const queuedBtns = root.querySelectorAll('[data-queued-remove]')
  const rowBtns = root.querySelectorAll('.file-row .icon-btn:not(:disabled)')
  const target = queuedBtns[i] || queuedBtns[i - 1] || rowBtns[rowBtns.length - 1] || browseBtnRef.value
  target?.focus()
}

function addFiles(list){
  const files = Array.from(list || [])
  if(!files.length) return
  const tooBig = files.filter((f) => f.size > props.maxBytes)
  const ok = files.filter((f) => f.size <= props.maxBytes)
  warning.value = tooBig.length
    ? `${tooBig.map((f) => f.name).join(', ')} ${tooBig.length === 1 ? 'is' : 'are'} over ${formatBytes(props.maxBytes)} and won't be uploaded.`
    : ''
  if(ok.length) emit('update:queued', [...props.queued, ...ok])
}

function pick(){
  if(blocked.value) return
  inputRef.value?.click()
}
function onPick(e){
  addFiles(e.target.files)
  e.target.value = ''
}

function onDragEnter(){ if(!blocked.value) dragDepth.value++ }
function onDragLeave(){ dragDepth.value = Math.max(0, dragDepth.value - 1) }
function onDrop(e){
  dragDepth.value = 0
  if(blocked.value) return
  addFiles(e.dataTransfer?.files)
}
</script>

<style scoped>
.files-field { display: flex; flex-direction: column; gap: 12px; }

.files-note {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: .9rem;
  color: var(--muted);
}
.files-note.is-error { color: var(--danger-text); }

.file-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.file-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 8px 8px 10px;
  border-radius: 12px;
  border: 1px solid var(--surface-border);
  background: var(--bg-primary);
}
.file-row.is-new { border-style: dashed; border-color: var(--accent); }
.file-row.is-removing { opacity: .6; }
.file-row.is-removing .file-name { text-decoration: line-through; }

.file-thumb {
  flex: 0 0 auto;
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 1.1rem;
}
.file-thumb img { width: 100%; height: 100%; object-fit: cover; }

.file-meta { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; }
.file-name {
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.file-sub { font-size: .8rem; color: var(--muted); }

.icon-btn {
  flex: 0 0 auto;
  width: 36px;
  height: 36px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 10px;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
  transition: background .2s ease, color .2s ease;
}
.icon-btn:hover:not(:disabled) { color: var(--accent); background: var(--accent-soft); }
.icon-btn.danger:hover:not(:disabled) {
  color: var(--danger-text);
  background: color-mix(in srgb, var(--danger-text) 12%, transparent);
}
.icon-btn:disabled { opacity: .5; cursor: not-allowed; }

.drop-zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 4px;
  padding: 20px 16px;
  border-radius: 14px;
  border: 2px dashed var(--surface-border);
  background: var(--bg-primary);
  transition: border-color .2s ease, background .2s ease;
}
.drop-zone.is-over { border-color: var(--accent); background: var(--accent-soft); }
.drop-zone.is-disabled { opacity: .6; }
.drop-icon { font-size: 1.4rem; color: var(--accent); margin-bottom: 4px; }
.drop-title { margin: 0; color: var(--text-secondary); font-weight: 600; }
.drop-hint { margin: 0; font-size: .82rem; color: var(--muted); }

.link-btn {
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
.link-btn:hover:not(:disabled) { color: var(--accent-hover); }
.link-btn:disabled { cursor: not-allowed; color: var(--muted); }

.spinner {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  border: 2px solid currentColor;
  border-right-color: transparent;
}
@media (prefers-reduced-motion: no-preference) {
  .spinner { animation: files-spin .8s linear infinite; }
}
@keyframes files-spin { to { transform: rotate(360deg); } }
</style>
