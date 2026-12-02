// Plain-text helpers shared by the one-page site (Home.vue) and the reflection viewer.

// Split stored multi-line text into clean lines, dropping bullet markers ("• ", "- ", "1. ")
export function lines(text){
  return String(text ?? '')
    .split(/\r?\n/)
    .map((l) => l.replace(/^\s*(?:[•▪◦*]\s*|-\s+|\d+[.)]\s+)/, '').trim())
    .filter(Boolean)
}

// Pull URLs out of each line ("Slides: https://…" works too); text before the URL becomes the label
export function parseEvidenceLinks(text){
  const seen = new Set()
  const out = []
  for(const line of lines(text)){
    const m = line.match(/https?:\/\/\S+/i)
    if(!m || seen.has(m[0])) continue
    seen.add(m[0])
    let label = line.slice(0, m.index).replace(/[\s:–—-]+$/, '').trim()
    if(!label){
      try{ label = new URL(m[0]).hostname.replace(/^www\./, '') }catch{ label = 'Evidence' }
    }
    out.push({ url: m[0], label })
  }
  return out
}
