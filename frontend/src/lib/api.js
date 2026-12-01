import { tryRefreshToken, clearAuth } from './auth.js'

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
const CACHE_PREFIX = 'portfolio-cache:v1:'

function readCache(path){
  try{
    const raw = localStorage.getItem(CACHE_PREFIX + path)
    return raw ? JSON.parse(raw) : null
  }catch{ return null }
}

function writeCache(path, data){
  try{ localStorage.setItem(CACHE_PREFIX + path, JSON.stringify({ data, ts: Date.now() })) }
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
  const hit = readCache(path)
  const fresh = fetchJson(path, { timeoutMs }).then((raw) => {
    const data = transform(raw)
    writeCache(path, data)
    return data
  })
  return { cached: hit ? hit.data : null, fresh }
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
  const url = `${API_URL}/api/e-portfolio/${id}/files/${index}?source=${encodeURIComponent(source)}`
  const res = await fetch(url, { method:'DELETE', headers:{ ...authHeader() } })
  if(!res.ok){
    let msg = `Request failed (${res.status})`
    try{ const data = await res.json(); msg = data?.error || msg }catch{}
    throw new Error(msg)
  }
  return await res.json()
}

// E-Portfolio file upload (artefacts_evidence_files as hex) - supports multiple files
export async function uploadEPortfolioFiles(id, files){
  const form = new FormData()
  // Support both single file and array of files
  const fileArray = Array.isArray(files) ? files : [files]
  fileArray.forEach(file => {
    form.append('files', file)
  })
  const res = await fetch(`${API_URL}/api/e-portfolio/${id}/upload`,{
    method:'POST',
    headers:{ ...authHeader() },
    body: form
  })
  if(!res.ok){
    let msg = `Request failed (${res.status})`
    try{
      const data = await res.json()
      msg = data?.error || msg
    }catch{
      try{ msg = await res.text() }catch{}
    }
    throw new Error(msg)
  }
  return await res.json()
}

// Backward compatibility: single file upload
export async function uploadEPortfolioFile(id, file){
  return uploadEPortfolioFiles(id, [file])
}

// Clear uploaded file
export async function clearEPortfolioFile(id){
  const form = new FormData()
  form.append('clear','true')
  const res = await fetch(`${API_URL}/api/e-portfolio/${id}/upload`,{
    method:'POST',
    headers:{ ...authHeader() },
    body: form
  })
  if(!res.ok){
    let msg = `Request failed (${res.status})`
    try{
      const data = await res.json()
      msg = data?.error || msg
    }catch{
      try{ msg = await res.text() }catch{}
    }
    throw new Error(msg)
  }
  return await res.json()
}

// Education logo upload
export async function uploadEducationLogo(id, file){
  const form = new FormData()
  form.append('logo', file)
  const res = await fetch(`${API_URL}/api/education/${id}/logo`,{
    method:'POST',
    headers:{ ...authHeader() },
    body: form
  })
  if(!res.ok){
    let msg = `Request failed (${res.status})`
    try{
      const data = await res.json()
      msg = data?.error || msg
    }catch{
      try{ msg = await res.text() }catch{}
    }
    throw new Error(msg)
  }
  return await res.json()
}

// Work logo upload
export async function uploadWorkLogo(id, file){
  const form = new FormData()
  form.append('logo', file)
  const res = await fetch(`${API_URL}/api/work/${id}/logo`,{
    method:'POST',
    headers:{ ...authHeader() },
    body: form
  })
  if(!res.ok){
    let msg = `Request failed (${res.status})`
    try{
      const data = await res.json()
      msg = data?.error || msg
    }catch{
      try{ msg = await res.text() }catch{}
    }
    throw new Error(msg)
  }
  return await res.json()
}
