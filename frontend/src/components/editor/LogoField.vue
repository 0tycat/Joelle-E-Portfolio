<template>
  <div class="logo-field">
    <div class="logo-preview" :class="{ empty: !shownSrc, removing: removed && !file }">
      <img v-if="shownSrc" :src="shownSrc" alt="" />
      <span v-else-if="loading" class="spinner" aria-hidden="true"></span>
      <i v-else class="fas fa-image" aria-hidden="true"></i>
    </div>

    <div class="logo-body">
      <p class="logo-status" :id="statusId" aria-live="polite">{{ statusText }}</p>
      <div class="logo-actions">
        <button ref="pickBtnRef" type="button" class="chip-btn" :disabled="disabled" @click="pick">
          <i class="fas fa-upload" aria-hidden="true"></i>
          {{ shownSrc ? 'Replace image' : 'Choose image' }}
        </button>
        <button v-if="file" type="button" class="chip-btn" :disabled="disabled" @click="clearPicked">
          <i class="fas fa-rotate-left" aria-hidden="true"></i> Undo
        </button>
        <!-- One button for Remove / Keep, so keyboard focus stays on it when it toggles -->
        <button
          v-else-if="removed || currentSrc"
          type="button"
          class="chip-btn"
          :class="{ danger: !removed }"
          :disabled="disabled"
          @click="emit('update:removed', !removed)"
        >
          <i :class="removed ? 'fas fa-rotate-left' : 'fas fa-trash'" aria-hidden="true"></i>
          {{ removed ? 'Keep current logo' : 'Remove logo' }}
        </button>
      </div>
      <p v-if="warning" class="logo-warning" role="alert">
        <i class="fas fa-circle-exclamation" aria-hidden="true"></i> {{ warning }}
      </p>
      <input
        ref="inputRef"
        class="visually-hidden"
        type="file"
        accept="image/*"
        tabindex="-1"
        aria-hidden="true"
        @change="onPick"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { formatBytes } from './fileUtils.js'

const props = defineProps({
  currentSrc: { type: String, default: '' }, // data URL of the saved logo ('' = none)
  file: { default: null },                   // newly chosen File (applied on save)
  removed: { type: Boolean, default: false }, // remove the saved logo on save
  loading: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  maxBytes: { type: Number, default: 2 * 1024 * 1024 },
  statusId: { type: String, default: undefined }
})
const emit = defineEmits(['update:file', 'update:removed'])

const inputRef = ref(null)
const pickBtnRef = ref(null)
const warning = ref('')
const pickedUrl = ref('')

watch(() => props.file, (f) => {
  if(pickedUrl.value) URL.revokeObjectURL(pickedUrl.value)
  pickedUrl.value = f ? URL.createObjectURL(f) : ''
}, { immediate: true })
onBeforeUnmount(() => { if(pickedUrl.value) URL.revokeObjectURL(pickedUrl.value) })

const shownSrc = computed(() => pickedUrl.value || (props.removed ? '' : props.currentSrc))

const statusText = computed(() => {
  if(props.file) return `New image: ${props.file.name} (${formatBytes(props.file.size)}). It is uploaded when you save.`
  if(props.removed) return 'The logo will be removed when you save.'
  if(props.currentSrc) return 'Current logo.'
  if(props.loading) return 'Loading the current logo…'
  return `No logo yet. PNG, JPG, SVG or WebP, up to ${formatBytes(props.maxBytes)}.`
})

function pick(){
  warning.value = ''
  inputRef.value?.click()
}

function onPick(e){
  const f = e.target.files?.[0]
  e.target.value = '' // allow picking the same file again
  if(!f) return
  if(f.type && !f.type.startsWith('image/')){
    warning.value = 'Please choose an image file (PNG, JPG, SVG or WebP).'
    return
  }
  if(f.size > props.maxBytes){
    warning.value = `That image is ${formatBytes(f.size)}. Logos can be at most ${formatBytes(props.maxBytes)}.`
    return
  }
  warning.value = ''
  emit('update:file', f)
  if(props.removed) emit('update:removed', false)
}

async function clearPicked(){
  warning.value = ''
  emit('update:file', null)
  // The Undo button goes away: keep keyboard focus in the same place
  await nextTick()
  pickBtnRef.value?.focus()
}
</script>

<style scoped>
.logo-field {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
.logo-preview {
  flex: 0 0 auto;
  width: 84px;
  height: 84px;
  border-radius: 16px;
  border: 1px solid var(--surface-border);
  background: var(--bg-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  color: var(--muted);
  font-size: 1.5rem;
}
.logo-preview img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  padding: 8px;
  background: #fff; /* logos are usually drawn for a white page */
}
.logo-preview.empty { border-style: dashed; }
.logo-body { flex: 1 1 220px; min-width: 0; }
.logo-status { margin: 0 0 10px; font-size: .9rem; color: var(--text-secondary); }
.logo-actions { display: flex; flex-wrap: wrap; gap: 8px; }

.chip-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 40px;
  padding: 8px 14px;
  border-radius: 999px;
  border: 1px solid var(--surface-border);
  background: var(--bg-primary);
  color: var(--text-primary);
  font: inherit;
  font-size: .9rem;
  font-weight: 600;
  cursor: pointer;
  transition: border-color .2s ease, background .2s ease, color .2s ease;
}
.chip-btn:hover:not(:disabled) { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }
.chip-btn.danger { color: var(--danger-text); }
.chip-btn.danger:hover:not(:disabled) {
  border-color: var(--danger-text);
  color: var(--danger-text);
  background: color-mix(in srgb, var(--danger-text) 12%, transparent);
}
.chip-btn:disabled { opacity: .6; cursor: not-allowed; }

.logo-warning {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 10px 0 0;
  font-size: .85rem;
  color: var(--danger-text);
}

.spinner {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 2px solid currentColor;
  border-right-color: transparent;
}
@media (prefers-reduced-motion: no-preference) {
  .spinner { animation: logo-spin .8s linear infinite; }
}
@keyframes logo-spin { to { transform: rotate(360deg); } }
</style>
