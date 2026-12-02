// Field definitions for the editor modal (components/editor/EntryEditor.vue).
// Keys of COLLECTIONS are the editor's names; `apiCollection` is the backend's.
//
// Field: { key, label, type: 'text'|'textarea'|'date'|'url'|'select', required?,
//          placeholder?, help?, rows?, bullets? (textarea: one "• " point per line),
//          suggestions? (text: datalist values), options? (select: [{value,label}] or async loader),
//          fresh? (select: re-run the loader every time the editor opens; a '' option replaces the placeholder),
//          cast? ('int' for numeric selects), half? (lay out two-up on wide screens) }
import { fetchJson } from './api.js'

const BULLET_HELP = 'One point per line. Press Enter for a new bullet.'

// /api/prof-levels → rows like { id, level }. Cached for the session.
let profLevelsPromise = null
export function loadProficiencyOptions(){
  if(!profLevelsPromise){
    profLevelsPromise = fetchJson('/api/prof-levels')
      .then((rows) => (Array.isArray(rows) ? rows : [])
        .filter((r) => r && r.id != null)
        .sort((a, b) => Number(a.id) - Number(b.id))
        .map((r) => ({ value: String(r.id), label: r.level || r.label || r.name || r.level_name || String(r.id) })))
      .catch((err) => { profLevelsPromise = null; throw err })
  }
  return profLevelsPromise
}

// Choices for a reflection's "Reflection on" field: every work, community and project entry,
// as "work:6" / "community:3" / "projects:2" (e_portfolio.linked_entry). Not cached: entries
// get added and renamed, so the editor re-runs this each time it opens (field.fresh).
const newestFirst = (a, b) => String(b.start_date || '').localeCompare(String(a.start_date || ''))
export async function loadLinkTargetOptions(){
  const [work, community, projects] = await Promise.all(
    ['/api/work', '/api/community', '/api/projects'].map((path) =>
      fetchJson(path).then((rows) => (Array.isArray(rows) ? rows : []).filter((r) => r && r.id != null).sort(newestFirst)))
  )
  const both = (a, b) => [a, b].filter(Boolean).join(' — ')
  // Archived entries are only listed for the signed-in editor; visitors can't see them (or their reflections)
  const tag = (r) => (r.archived === true ? ' (archived)' : '')
  return [
    { value: '', label: 'Not linked (hidden from visitors)' },
    ...work.map((r) => ({ value: `work:${r.id}`, label: `Work · ${both(r.role, r.company_name) || `Entry ${r.id}`}${tag(r)}` })),
    ...community.map((r) => ({ value: `community:${r.id}`, label: `Community · ${both(r.role, r.programme_name) || `Entry ${r.id}`}${tag(r)}` })),
    ...projects.map((r) => ({ value: `projects:${r.id}`, label: `Project · ${r.project_name || `Entry ${r.id}`}${tag(r)}` }))
  ]
}

export const COLLECTIONS = {
  projects: {
    apiCollection: 'projects',
    singular: 'project',
    title: 'Project',
    logo: false,
    files: true,
    fileKey: 'project_files',
    displayName: (row) => row?.project_name || 'Untitled project',
    fields: [
      { key: 'project_name', label: 'Project name', type: 'text', required: true, placeholder: 'e.g. Smart Campus Dashboard' },
      { key: 'description', label: 'Description — one point per line', type: 'textarea', bullets: true, rows: 4, placeholder: '• What the project is and who it is for', help: BULLET_HELP },
      { key: 'technologies', label: 'Technologies', type: 'text', placeholder: 'e.g. Vue, Flask, PostgreSQL', help: 'Separate with commas. These show as tags on the card.' },
      { key: 'skills_applied', label: 'Skills applied — one point per line', type: 'textarea', bullets: true, rows: 3, placeholder: '• Data analysis' },
      { key: 'takeaways', label: 'Key takeaways — one point per line', type: 'textarea', bullets: true, rows: 3, placeholder: '• What you learned' },
      { key: 'start_date', label: 'Start date', type: 'date', half: true },
      { key: 'end_date', label: 'End date (leave empty if ongoing)', type: 'date', half: true },
      { key: 'url', label: 'Project link', type: 'url', placeholder: 'https://github.com/…', help: 'Repository, live site or write-up.' },
      { key: 'video_demo', label: 'Video demo link', type: 'url', placeholder: 'https://youtu.be/…' }
    ]
  },

  activities: {
    apiCollection: 'e-portfolio',
    singular: 'reflection',
    title: 'Reflection',
    logo: false,
    files: true,
    // Needs backend/migrations/2026-12-01_ordering.sql (renames the misspelt
    // "artefects_evidence_files" column) before files show up here.
    fileKey: 'artefacts_evidence_files',
    displayName: (row) => row?.activity_name || 'Untitled reflection',
    fields: [
      { key: 'linked_entry', label: 'Reflection on', type: 'select', options: loadLinkTargetOptions, fresh: true, help: 'Visitors see this reflection as a “Read my reflection” button on the chosen card. Leave as “Not linked” to hide it.' },
      { key: 'activity_name', label: 'Reflection title', type: 'text', required: true, placeholder: 'e.g. Hackathon 2025' },
      { key: 'activity_type', label: 'Type', type: 'text', half: true, placeholder: 'e.g. Academic project', suggestions: ['Academic project', 'Module assignment', 'Competition', 'Hackathon', 'Workshop', 'Certification', 'Community service', 'Leadership', 'Internship'] },
      { key: 'organisation_module', label: 'Organisation or module', type: 'text', half: true, placeholder: 'e.g. IT3010 Data Visualisation' },
      { key: 'start_date', label: 'Start date', type: 'date', half: true },
      { key: 'finish_date', label: 'End date (leave empty if ongoing)', type: 'date', half: true },
      { key: 'description', label: 'Purpose and context — one point per line', type: 'textarea', bullets: true, rows: 3, placeholder: '• Why this happened and what it was for', help: BULLET_HELP },
      { key: 'what_i_did', label: 'What I did — one point per line', type: 'textarea', bullets: true, rows: 3, placeholder: '• Your contribution' },
      { key: 'skills_tools_acquired', label: 'Skills and tools — one point per line', type: 'textarea', bullets: true, rows: 3, placeholder: '• Python' },
      { key: 'takeaways', label: 'What I learned — one point per line', type: 'textarea', bullets: true, rows: 3, placeholder: '• Key takeaway' },
      { key: 'relevance_career', label: 'Relevance to my career — one point per line', type: 'textarea', bullets: true, rows: 2, placeholder: '• How this helps your goals' },
      { key: 'artefacts_evidence_links_texts', label: 'Evidence links — one per line', type: 'textarea', rows: 3, placeholder: 'Slides: https://…\nReport: https://…', help: 'Write "Label: https://…" on each line. The label becomes the button text.' }
    ]
  },

  work: {
    apiCollection: 'work',
    singular: 'work experience',
    title: 'Work experience',
    logo: true,
    // Column added by backend/migrations/2026-12-01_ordering.sql
    logoKey: 'organization_logo',
    files: false,
    displayName: (row) => [row?.role, row?.company_name].filter(Boolean).join(' at ') || 'Untitled role',
    fields: [
      { key: 'company_name', label: 'Company', type: 'text', required: true, half: true, placeholder: 'e.g. Acme Pte Ltd' },
      { key: 'role', label: 'Your role', type: 'text', required: true, half: true, placeholder: 'e.g. IT Intern' },
      { key: 'start_date', label: 'Start date', type: 'date', half: true },
      { key: 'end_date', label: 'End date (leave empty if ongoing)', type: 'date', half: true },
      { key: 'description', label: 'Description — one point per line', type: 'textarea', bullets: true, rows: 4, placeholder: '• What you worked on and achieved', help: BULLET_HELP }
    ]
  },

  community: {
    apiCollection: 'community',
    singular: 'community role',
    title: 'Community role',
    logo: false,
    files: true,
    fileKey: 'project_files',
    displayName: (row) => [row?.role, row?.programme_name].filter(Boolean).join(' — ') || 'Untitled programme',
    fields: [
      { key: 'programme_name', label: 'Programme or organisation', type: 'text', required: true, half: true, placeholder: 'e.g. Student Council' },
      { key: 'role', label: 'Your role', type: 'text', half: true, placeholder: 'e.g. Volunteer lead' },
      { key: 'start_date', label: 'Start date', type: 'date', half: true },
      { key: 'end_date', label: 'End date (leave empty if ongoing)', type: 'date', half: true },
      { key: 'description', label: 'Description — one point per line', type: 'textarea', bullets: true, rows: 4, placeholder: '• What you did and the impact', help: BULLET_HELP }
    ]
  },

  education: {
    apiCollection: 'education',
    singular: 'education',
    title: 'Education',
    logo: true,
    logoKey: 'organisation_logo',
    files: false,
    displayName: (row) => row?.institute_name || 'Untitled school',
    fields: [
      { key: 'institute_name', label: 'School or institute', type: 'text', required: true, placeholder: 'e.g. Nanyang Polytechnic' },
      { key: 'certification', label: 'Qualification', type: 'text', placeholder: 'e.g. Diploma in Information Technology' },
      { key: 'start_date', label: 'Start date', type: 'date', half: true },
      { key: 'finish_date', label: 'End date (leave empty if ongoing)', type: 'date', half: true }
    ]
  },

  skills: {
    apiCollection: 'skills',
    singular: 'skill',
    title: 'Skill',
    logo: false,
    files: false,
    displayName: (row) => row?.skill_name || 'Untitled skill',
    fields: [
      { key: 'skill_name', label: 'Skill', type: 'text', required: true, placeholder: 'e.g. Python' },
      { key: 'category', label: 'Category', type: 'text', half: true, placeholder: 'e.g. Programming', suggestions: ['Programming', 'Tools', 'AI', 'Languages', 'Data', 'Design', 'Soft skills'], help: 'Skills are grouped by category on the page.' },
      { key: 'proficiency', label: 'Proficiency', type: 'select', required: true, half: true, cast: 'int', options: loadProficiencyOptions, placeholder: 'Choose a level' }
    ]
  }
}

// Find the schema entry for an API collection name ('e-portfolio' → activities)
export function schemaForApiCollection(apiCollection){
  return Object.values(COLLECTIONS).find((c) => c.apiCollection === apiCollection) || null
}
