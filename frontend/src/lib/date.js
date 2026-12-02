export function formatDate(iso) {
  if (!iso) return ''
  try {
    // Expect YYYY-MM-DD
    const [y, m, d] = iso.split('-')
    if (!y || !m || !d) return iso
    const date = new Date(`${iso}T00:00:00`)
    const monthName = date.toLocaleString('en-US', { month: 'long' })
    return `${y} ${monthName} ${Number(d)}`
  } catch {
    return iso
  }
}

// "Mar 2024" (en-SG) from an ISO date; '' when there's no usable year
export function monthYear(iso){
  if(!iso || typeof iso !== 'string') return ''
  const [y, m] = iso.split('-')
  const yi = Number(y), mi = Number(m)
  if(!yi) return ''
  if(!mi) return String(yi)
  return new Date(yi, mi - 1, 1).toLocaleString('en-SG', { month: 'short', year: 'numeric' })
}

// "Mar 2024 – Present" / "Mar 2024 – Jun 2024" (one-page site + reflection viewer)
export function dateRange(start, end, openEnded = true){
  const s = monthYear(start), e = monthYear(end)
  if(s && e) return s === e ? s : `${s} – ${e}`
  if(s) return openEnded ? `${s} – Present` : s
  return e
}
