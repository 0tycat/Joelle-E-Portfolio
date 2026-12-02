import { tryRefreshToken, clearAuth, EDITOR_CACHE_PREFIX } from './auth.js'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function authHeader(){
  const token = localStorage.getItem('access_token')
  return token ? { Authorization: `Bearer ${token}` } : {}
}

// Seconds until the stored access token expires (JWT `exp`), or null if unknown.
function tokenSecondsLeft(){
  const token = localStorage.getItem('access_token')
  if(!token) return null
  try{
    const b64 = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
    const { exp } = JSON.parse(atob(b64))
    return typeof exp === 'number' ? exp - Date.now() / 1000 : null
  }catch{ return null }
}

// One shared refresh at a time, so parallel saves don't each burn the refresh token.
let refreshing = null
function refreshOnce(){
  if(!refreshing) refreshing = tryRefreshToken().finally(() => { refreshing = null })
  return refreshing
}

export const SESSION_EXPIRED_MSG = 'Your editor session has expired. Please log in again, then retry.'

// fetch() for editor (write) requests. Supabase access tokens only last ~1 hour,
// so: refresh just before expiry, and if the server still says 401, refresh and
// retry once. If that fails, sign out so the UI stops pretending we're logged in.
export async function authedFetch(url, opts = {}){
  const left = tokenSecondsLeft()
  if(left !== null && left < 60) await refreshOnce()

  const send = () => fetch(url, { ...opts, headers: { ...(opts.headers || {}), ...authHeader() } })
  let res = await send()
  if(res.status === 401 && localStorage.getItem('refresh_token')){
    if(await refreshOnce()) res = await send()
  }
  if(res.status === 401){
    clearAuth()
    throw new Error(SESSION_EXPIRED_MSG)
  }
  return res
}

async function failure(res){
  let msg = `Request failed (${res.status})`
  try{ const data = await res.json(); msg = data?.error || msg }catch{ /* keep default */ }
  return new Error(msg)
}

export async function apiGet(path){
  const res = await fetch(`${API_URL}${path}`,{ headers: { ...authHeader() } })
  if(!res.ok) throw new Error('Request failed')
  return await res.json()
}

// ── Public read helpers for the one-page portfolio ────────────────────────────
// The backend runs on Render's free tier, which sleeps when idle and can take
// 30–60s to wake. getCached() implements stale-while-revalidate:
//   • `cached` — the last good response saved in localStorage (or null), shown instantly
//   • `fresh`  — a promise for the live response (with a timeout), which refreshes the cache
// While signed in, responses include archived rows (editor only), so they are cached under
// EDITOR_CACHE_PREFIX instead, which a signed-out visit never reads and clearAuth() deletes.
const CACHE_PREFIX = 'portfolio-cache:v1:'

function signedIn(){
  try{ return !!localStorage.getItem('access_token') }catch{ return false }
}

function cacheKey(path, editor){ return (editor ? EDITOR_CACHE_PREFIX : CACHE_PREFIX) + path }

function readCache(path, editor){
  try{
    // An editor with nothing cached yet may briefly see the public copy (it has no archived rows)
    const raw = localStorage.getItem(cacheKey(path, editor)) ||
      (editor ? localStorage.getItem(cacheKey(path, false)) : null)
    return raw ? JSON.parse(raw) : null
  }catch{ return null }
}

function writeCache(path, data, editor){
  try{ localStorage.setItem(cacheKey(path, editor), JSON.stringify({ data, ts: Date.now() })) }
  catch{ /* quota exceeded / storage blocked — caching is only a nicety */ }
}

export async function fetchJson(path, { timeoutMs = 70000 } = {}){
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try{
    const res = await fetch(`${API_URL}${path}`, { headers: { ...authHeader() }, signal: controller.signal })
    if(!res.ok) throw new Error(`Request failed (${res.status})`)
    return await res.json()
  } finally {
    clearTimeout(timer)
  }
}

export function getCached(path, { transform = (d) => d, timeoutMs } = {}){
  const editor = signedIn()
  const hit = readCache(path, editor)
  const fresh = fetchJson(path, { timeoutMs }).then((raw) => {
    const data = transform(raw)
    // Signed in or out while this was loading: don't file the answer under the other mode's key
    if(signedIn() === editor) writeCache(path, data, editor)
    return data
  })
  return { cached: hit ? hit.data : null, fresh }
}

// ── Profile photo (hero avatar) ──────────────────────────────────────────────
// GET /api/profile-photo → { photo: "data:image/…;base64,…" | null }. Public data, so a save
// or remove updates BOTH the public and the editor cache, and the next reload shows it at once.
const PROFILE_PHOTO_PATH = '/api/profile-photo'
let photoSaves = 0          // bumps on every successful save / remove in this tab
let lastSavedPhoto = null

function photoFrom(data){
  const p = data?.photo
  return typeof p === 'string' && p.startsWith('data:image/') ? p : null
}

function rememberPhoto(photo){
  photoSaves += 1
  lastSavedPhoto = photo
  writeCache(PROFILE_PHOTO_PATH, photo, false)
  writeCache(PROFILE_PHOTO_PATH, photo, true)
}

// { cached, fresh } like getCached; both are a data URL or null (`cached` null = nothing cached)
export function getProfilePhoto(){
  const before = photoSaves
  const { cached, fresh } = getCached(PROFILE_PHOTO_PATH, { transform: photoFrom })
  return {
    cached,
    // A save / remove finished while this was loading: its answer is older, so keep the saved one
    fresh: fresh.then((photo) => {
      if(photoSaves === before) return photo
      rememberPhoto(lastSavedPhoto)
      return lastSavedPhoto
    })
  }
}

// dataUrl: "data:image/jpeg;base64,…". Resolves to the stored photo.
export async function saveProfilePhoto(dataUrl){
  const res = await apiPut(PROFILE_PHOTO_PATH, { photo: dataUrl })
  const photo = photoFrom(res) || dataUrl
  rememberPhoto(photo)
  return photo
}

export async function removeProfilePhoto(){
  await apiDelete(PROFILE_PHOTO_PATH)
  rememberPhoto(null)
  return null
}

// Editor-only reads (the editor pop-up). Goes through authedFetch so a nearly expired token
// is refreshed first: the API only includes archived rows for a valid editor token.
async function editorGetJson(path, { timeoutMs = 70000 } = {}){
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try{
    const res = await authedFetch(`${API_URL}${path}`, { signal: controller.signal })
    if(!res.ok) throw await failure(res)
    return await res.json()
  } finally {
    clearTimeout(timer)
  }
}

export async function apiPost(path, body){
  const res = await authedFetch(`${API_URL}${path}`,{
    method:'POST',
    headers:{ 'Content-Type':'application/json' },
    body: JSON.stringify(body)
  })
  if(!res.ok) throw await failure(res)
  return await res.json()
}

export async function apiPostFormData(path, formData){
  const res = await authedFetch(`${API_URL}${path}`,{
    method:'POST',
    body: formData
  })
  if(!res.ok) throw await failure(res)
  return await res.json()
}

export async function apiPut(path, body){
  const res = await authedFetch(`${API_URL}${path}`,{
    method:'PUT',
    headers:{ 'Content-Type':'application/json' },
    body: JSON.stringify(body)
  })
  if(!res.ok) throw await failure(res)
  return await res.json()
}

export async function apiPutFormData(path, formData){
  const res = await authedFetch(`${API_URL}${path}`,{
    method:'PUT',
    body: formData
  })
  if(!res.ok) throw await failure(res)
  return await res.json()
}

export async function apiDelete(path){
  const res = await authedFetch(`${API_URL}${path}`,{
    method:'DELETE'
  })
  if(!res.ok) throw await failure(res)
  return await res.json()
}

// Skills write API
export async function postSkill(payload){
  return apiPost('/api/skills', payload)
}
export async function putSkill(id, payload){
  return apiPut(`/api/skills/${id}`, payload)
}
export async function deleteSkill(id){
  return apiDelete(`/api/skills/${id}`)
}

// Education write API
export async function postEducation(payload, logoFile = null){
  if (logoFile) {
    const form = new FormData()
    form.append('institute_name', payload.institute_name)
    form.append('certification', payload.certification)
    form.append('start_date', payload.start_date)
    if (payload.finish_date) form.append('finish_date', payload.finish_date)
    form.append('organisation_logo', logoFile)
    return apiPostFormData('/api/education', form)
  }
  return apiPost('/api/education', payload)
}
export async function putEducation(id, payload, logoFile = null){
  if (logoFile) {
    const form = new FormData()
    form.append('institute_name', payload.institute_name)
    form.append('certification', payload.certification)
    form.append('start_date', payload.start_date)
    if (payload.finish_date) form.append('finish_date', payload.finish_date)
    form.append('organisation_logo', logoFile)
    return apiPutFormData(`/api/education/${id}`, form)
  }
  return apiPut(`/api/education/${id}`, payload)
}
export async function deleteEducation(id){
  return apiDelete(`/api/education/${id}`)
}

// Work write API
export async function postWork(payload){
  return apiPost('/api/work', payload)
}
export async function putWork(id, payload){
  return apiPut(`/api/work/${id}`, payload)
}
export async function deleteWork(id){
  return apiDelete(`/api/work/${id}`)
}

// Projects write API
export async function postProject(payload){
  return apiPost('/api/projects', payload)
}
export async function putProject(id, payload){
  return apiPut(`/api/projects/${id}`, payload)
}
export async function deleteProject(id){
  return apiDelete(`/api/projects/${id}`)
}

// Community write API
export async function postCommunity(payload){
  return apiPost('/api/community', payload)
}
export async function putCommunity(id, payload){
  return apiPut(`/api/community/${id}`, payload)
}
export async function deleteCommunity(id){
  return apiDelete(`/api/community/${id}`)
}

// Proficiency Levels (read via composite service)
export async function getProfLevels(){
  return apiGet('/api/prof-levels')
}

// E-Portfolio write API
export async function postEPortfolio(payload){
  return apiPost('/api/e-portfolio', payload)
}
export async function putEPortfolio(id, payload){
  return apiPut(`/api/e-portfolio/${id}`, payload)
}
export async function deleteEPortfolio(id){
  return apiDelete(`/api/e-portfolio/${id}`)
}

// List existing evidence files (bytea + urls)
export async function listEPortfolioFiles(id){
  return apiGet(`/api/e-portfolio/${id}/files`)
}


// Delete a specific evidence file by index and source ('bytea' or 'url')
export async function deleteEPortfolioFile(id, index, source){
  return apiDelete(`/api/e-portfolio/${id}/files/${index}?source=${encodeURIComponent(source)}`)
}

// E-Portfolio file upload (artefacts_evidence_files) - supports multiple files.
// NOTE: the backend REPLACES all stored files with the ones sent here.
export async function uploadEPortfolioFiles(id, files){
  const form = new FormData()
  // Support both single file and array of files
  const fileArray = Array.isArray(files) ? files : [files]
  fileArray.forEach(file => {
    form.append('files', file)
  })
  return sendForm(`/api/e-portfolio/${id}/upload`, form)
}

// Backward compatibility: single file upload
export async function uploadEPortfolioFile(id, file){
  return uploadEPortfolioFiles(id, [file])
}

// Clear uploaded file(s)
export async function clearEPortfolioFile(id){
  const form = new FormData()
  form.append('clear','true')
  return sendForm(`/api/e-portfolio/${id}/upload`, form)
}

// Education logo upload (legacy endpoint used by the old Education page)
export async function uploadEducationLogo(id, file){
  const form = new FormData()
  form.append('logo', file)
  return sendForm(`/api/education/${id}/logo`, form)
}

// Work logo upload
export async function uploadWorkLogo(id, file){
  const form = new FormData()
  form.append('logo', file)
  return sendForm(`/api/work/${id}/logo`, form)
}

// ── Editor helpers (one-page portfolio editor modal) ─────────────────────────
// All writes go through authedFetch (token refresh + SESSION_EXPIRED_MSG) and
// throw an Error carrying the server's message on failure.

// multipart/form-data request; tolerates an empty / non-JSON success body
async function sendForm(path, form, method = 'POST'){
  const res = await authedFetch(`${API_URL}${path}`, { method, body: form })
  if(!res.ok) throw await failure(res)
  try{ return await res.json() }catch{ return {} }
}

// Collections the editor can write: work | community | projects | e-portfolio | education | skills
const EDITABLE = new Set(['work', 'community', 'projects', 'e-portfolio', 'education', 'skills'])
function collectionPath(collection){
  if(!EDITABLE.has(collection)) throw new Error(`Unknown collection "${collection}"`)
  return `/api/${collection}`
}

// Save a new display order. items: [{ id, sort_order }, …]
// PUT /api/order/<collection> → { updated: n }. A 409 means the sort_order migration hasn't run yet.
export async function saveOrder(collection, items){
  return apiPut(`/api/order/${encodeURIComponent(collection)}`, { items })
}

// Generic CRUD. createEntry resolves to the server response ({ data: [row], message });
// the new row's id is at response.data[0].id (see newIdFrom).
export async function createEntry(collection, payload){
  return apiPost(collectionPath(collection), payload)
}
export async function updateEntry(collection, id, payload){
  return apiPut(`${collectionPath(collection)}/${id}`, payload)
}
export async function deleteEntry(collection, id){
  return apiDelete(`${collectionPath(collection)}/${id}`)
}
// Pull the created row's id out of a create response
export function newIdFrom(response){
  const d = response?.data
  const row = Array.isArray(d) ? d[0] : d
  return row?.id ?? response?.id ?? null
}

// Fetch one full row, including file blobs and logos (the public page strips/caches
// those). e-portfolio has a per-item GET; the others only have list endpoints.
// Archived rows are only returned to a signed-in editor (hence editorGetJson).
export async function fetchEntry(collection, id){
  const base = collectionPath(collection)
  if(collection === 'e-portfolio') return editorGetJson(`${base}/${id}`)
  const rows = await editorGetJson(base)
  const row = Array.isArray(rows) ? rows.find((r) => String(r?.id) === String(id)) : null
  if(!row) throw new Error('This entry could not be found. It may have been deleted.')
  return row
}

// ── Files (projects, community, e-portfolio) ─────────────────────────────────
// The stored column holds base64 strings (one string, or a list / JSON text of a list).
const FILE_COLUMN = { projects: 'project_files', community: 'project_files', 'e-portfolio': 'artefacts_evidence_files' }
export const FILE_MAX_BYTES = 10 * 1024 * 1024 // backend limit, per file

// Raw stored file values (base64 / legacy "\x…" hex strings) for one row
export async function listEntryFiles(collection, id){
  if(!FILE_COLUMN[collection]) throw new Error(`"${collection}" has no files`)
  const row = await fetchEntry(collection, id)
  return row?.[FILE_COLUMN[collection]] ?? null
}

// Upload files. The backend REPLACES everything stored with exactly these files,
// so to "add" files send the kept existing ones too.
export async function uploadEntryFiles(collection, id, files){
  const form = new FormData()
  for(const f of (Array.isArray(files) ? files : [files])) form.append('files', f)
  if(collection === 'e-portfolio') return sendForm(`/api/e-portfolio/${id}/upload`, form)
  if(collection === 'projects' || collection === 'community') return sendForm(`/api/${collection}/${id}/files`, form)
  throw new Error(`"${collection}" has no files`)
}

// Remove one stored file by index
export async function deleteEntryFile(collection, id, index){
  if(collection === 'e-portfolio') return deleteEPortfolioFile(id, index, 'bytea')
  if(collection === 'projects' || collection === 'community') return apiDelete(`/api/${collection}/${id}/files/${index}`)
  throw new Error(`"${collection}" has no files`)
}

// Remove every stored file. (projects/community have no "clear": delete index 0 `count` times.)
export async function clearEntryFiles(collection, id, count = 1){
  if(collection === 'e-portfolio') return clearEPortfolioFile(id)
  let last = {}
  for(let i = 0; i < Math.max(1, count); i++) last = await deleteEntryFile(collection, id, 0)
  return last
}

// Named wrappers
export const uploadProjectFiles = (id, files) => uploadEntryFiles('projects', id, files)
export const deleteProjectFile = (id, index) => deleteEntryFile('projects', id, index)
export const uploadCommunityFiles = (id, files) => uploadEntryFiles('community', id, files)
export const deleteCommunityFile = (id, index) => deleteEntryFile('community', id, index)

// ── Logos (work, education) ──────────────────────────────────────────────────
export const LOGO_MAX_BYTES = 2 * 1024 * 1024 // backend limit

export async function uploadEntryLogo(collection, id, file){
  if(collection === 'work') return uploadWorkLogo(id, file)
  if(collection === 'education'){
    // No /api/education/<id>/logo route on the backend; PUT accepts multipart with organisation_logo.
    const form = new FormData()
    form.append('organisation_logo', file)
    return sendForm(`/api/education/${id}`, form, 'PUT')
  }
  throw new Error(`"${collection}" has no logo`)
}

export async function clearEntryLogo(collection, id){
  if(collection === 'work'){
    const form = new FormData()
    form.append('clear', 'true')
    return sendForm(`/api/work/${id}/logo`, form)
  }
  if(collection === 'education'){
    // The backend has no "clear" for education; an empty logo file stores an
    // empty string, which every page treats as "no logo".
    const form = new FormData()
    form.append('organisation_logo', new Blob([], { type: 'image/png' }), 'empty.png')
    return sendForm(`/api/education/${id}`, form, 'PUT')
  }
  throw new Error(`"${collection}" has no logo`)
}
export const clearWorkLogo = (id) => clearEntryLogo('work', id)
export const uploadEducationLogoFile = (id, file) => uploadEntryLogo('education', id, file)
export const clearEducationLogo = (id) => clearEntryLogo('education', id)
