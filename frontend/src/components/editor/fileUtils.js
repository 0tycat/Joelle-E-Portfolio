// Helpers for files stored by the backend as base64 text (or legacy "\x…" hex).
// The backend keeps no file names or types, so we sniff the type from the bytes.

// Stored column value → array of non-empty strings.
// Handles: null, a single string, a list, or JSON text of a list.
export function parseStoredFiles(value){
  if(value == null || value === '') return []
  if(Array.isArray(value)) return value.filter((v) => typeof v === 'string' && v.trim())
  if(typeof value === 'string'){
    const t = value.trim()
    if(t.startsWith('[')){
      try{
        const arr = JSON.parse(t)
        if(Array.isArray(arr)) return arr.filter((v) => typeof v === 'string' && v.trim())
      }catch{ /* not JSON — treat as one file */ }
    }
    return t ? [t] : []
  }
  return []
}

function isHex(s){ return s.startsWith('\\x') }

function hexToBytes(hex){
  const clean = hex.replace(/[^0-9a-f]/gi, '')
  const out = new Uint8Array(Math.floor(clean.length / 2))
  for(let i = 0; i < out.length; i++) out[i] = parseInt(clean.substr(i * 2, 2), 16)
  return out
}

function base64ToBytes(b64){
  const bin = atob(b64.replace(/\s+/g, ''))
  const out = new Uint8Array(bin.length)
  for(let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i)
  return out
}

export function storedToBytes(s){
  return isHex(s) ? hexToBytes(s.slice(2)) : base64ToBytes(s)
}

// First few bytes without decoding the whole thing
function headBytes(s){
  try{
    if(isHex(s)) return hexToBytes(s.slice(2, 2 + 32))
    return base64ToBytes(s.replace(/\s+/g, '').slice(0, 24))
  }catch{ return new Uint8Array(0) }
}

const TYPES = [
  { test: (b) => b[0] === 0x25 && b[1] === 0x50 && b[2] === 0x44 && b[3] === 0x46, mime: 'application/pdf', ext: 'pdf', label: 'PDF', icon: 'fas fa-file-pdf' },
  { test: (b) => b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47, mime: 'image/png', ext: 'png', label: 'PNG image', icon: 'fas fa-file-image', image: true },
  { test: (b) => b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff, mime: 'image/jpeg', ext: 'jpg', label: 'JPEG image', icon: 'fas fa-file-image', image: true },
  { test: (b) => b[0] === 0x47 && b[1] === 0x49 && b[2] === 0x46, mime: 'image/gif', ext: 'gif', label: 'GIF image', icon: 'fas fa-file-image', image: true },
  { test: (b) => b[0] === 0x52 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x46 && b[8] === 0x57 && b[9] === 0x45, mime: 'image/webp', ext: 'webp', label: 'WebP image', icon: 'fas fa-file-image', image: true },
  { test: (b) => b[0] === 0x50 && b[1] === 0x4b && b[2] === 0x03 && b[3] === 0x04, mime: 'application/zip', ext: 'zip', label: 'Office / ZIP file', icon: 'fas fa-file-zipper' },
  { test: (b) => b[0] === 0xd0 && b[1] === 0xcf && b[2] === 0x11 && b[3] === 0xe0, mime: 'application/octet-stream', ext: 'doc', label: 'Office file', icon: 'fas fa-file-word' },
  { test: (b) => b[0] === 0x3c, mime: 'image/svg+xml', ext: 'svg', label: 'SVG / XML file', icon: 'fas fa-file-code' }
]
const UNKNOWN = { mime: 'application/octet-stream', ext: 'bin', label: 'File', icon: 'fas fa-file' }

export function sniffStored(s){
  const b = headBytes(s)
  return TYPES.find((t) => b.length >= 4 && t.test(b)) || UNKNOWN
}

export function storedSize(s){
  if(isHex(s)) return Math.floor((s.length - 2) / 2)
  const clean = s.replace(/\s+/g, '')
  const pad = clean.endsWith('==') ? 2 : clean.endsWith('=') ? 1 : 0
  return Math.max(0, Math.floor(clean.length * 3 / 4) - pad)
}

export function formatBytes(n){
  if(!Number.isFinite(n) || n < 0) return ''
  if(n < 1024) return `${n} B`
  if(n < 1024 * 1024) return `${(n / 1024).toFixed(n < 10 * 1024 ? 1 : 0)} KB`
  return `${(n / (1024 * 1024)).toFixed(1)} MB`
}

// Display info for one stored file
export function describeStored(s, index){
  const type = sniffStored(s)
  const size = storedSize(s)
  const thumb = type.image && !isHex(s) && s.length < 3_000_000
    ? `data:${type.mime};base64,${s.replace(/\s+/g, '')}`
    : ''
  return {
    index,
    name: `File ${index + 1}`,
    typeLabel: type.label,
    icon: type.icon,
    size,
    sizeLabel: formatBytes(size),
    thumb
  }
}

// Rebuild a File from a stored value (used to re-upload kept files, because the
// backend replaces all files on every upload)
export function storedToFile(s, index){
  const type = sniffStored(s)
  const bytes = storedToBytes(s)
  return new File([bytes], `file-${index + 1}.${type.ext}`, { type: type.mime })
}

// Open a stored file in a new tab (works without the download endpoints)
export function openStored(s){
  const type = sniffStored(s)
  const blob = new Blob([storedToBytes(s)], { type: type.mime })
  const url = URL.createObjectURL(blob)
  const win = window.open(url, '_blank', 'noopener')
  if(!win){
    // Popup blocked or noopener returned null: fall back to a download link
    const a = document.createElement('a')
    a.href = url
    a.download = `file.${type.ext}`
    document.body.appendChild(a)
    a.click()
    a.remove()
  }
  setTimeout(() => URL.revokeObjectURL(url), 60_000)
}

// Icon for a not-yet-uploaded File
export function iconForFile(file){
  const t = file?.type || ''
  if(t.startsWith('image/')) return 'fas fa-file-image'
  if(t === 'application/pdf') return 'fas fa-file-pdf'
  if(/word|document/.test(t)) return 'fas fa-file-word'
  if(/sheet|excel/.test(t)) return 'fas fa-file-excel'
  if(/presentation|powerpoint/.test(t)) return 'fas fa-file-powerpoint'
  if(/zip|compressed/.test(t)) return 'fas fa-file-zipper'
  if(t.startsWith('video/')) return 'fas fa-file-video'
  return 'fas fa-file'
}

// Logo text (base64) → data URL, mirroring Home.vue's logoSrc
export function logoSrc(b64){
  if(typeof b64 !== 'string' || !b64 || b64.startsWith('\\x')) return ''
  const mime =
    b64.startsWith('iVBOR') ? 'image/png' :
    b64.startsWith('/9j/') ? 'image/jpeg' :
    b64.startsWith('R0lG') ? 'image/gif' :
    b64.startsWith('UklG') ? 'image/webp' :
    (b64.startsWith('PHN2') || b64.startsWith('PD94')) ? 'image/svg+xml' :
    'image/png'
  return `data:${mime};base64,${b64}`
}
