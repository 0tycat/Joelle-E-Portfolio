// ─────────────────────────────────────────────────────────────────────────────
// Static "about me" content for the one-page portfolio (src/pages/Home.vue).
//
// Why static? The hero/about/contact text is the first thing a recruiter sees,
// so it must never wait for the Render backend to wake up (30-60s cold start).
// Everything that changes often (projects, work, skills, education) still comes
// from the API and is editable through the owner pages.
//
// Anything left as an empty string ('') is simply HIDDEN on the page — there are
// no visible placeholders. Fill in the TODOs when you have the content.
// ─────────────────────────────────────────────────────────────────────────────

export const profile = {
  name: 'Joelle Low',
  fullName: 'Low En Tong Joelle',
  initials: 'JL',

  // Shown under your name in the hero and in the navbar.
  role: 'Final-year Information Systems student',
  school: 'Singapore Management University',
  schoolShort: 'SMU',
  location: 'Singapore',

  // DRAFT one-line value statement — rewrite in your own words.
  // Formula: what you do + for whom / what kind of problems.
  headline: 'Turning business needs into working software, working with teams that build it.',

  // 2–3 sentence intro (first person, specific). Built from your current résumé.
  summary:
    'I am a final-year Information Systems undergraduate at Singapore Management University. ' +
    'As a Software Developer at Optimai, I built a leave management system for staff in Singapore, Malaysia and Myanmar on Microsoft Azure. ' +
    'For my Final Year Project, I was Product Owner of a 6-person team that delivered a live e-commerce platform for The Circular Classroom. ' +
    'I build quickly with AI coding agents like Claude Code, and outside class I train in kendo.',

  // TODO: e.g. 'Open to graduate roles in business analysis, product and data from mid-2027'
  availability: '',

  // TODO: drop a square photo into frontend/public/ (e.g. profile.jpg) and set '/profile.jpg'.
  // While empty, a monogram avatar is shown instead of a "Photo of me" box.
  photo: '',
  photoAlt: 'Portrait of Joelle Low',

  // TODO: put your résumé PDF in frontend/public/ and set e.g. '/Joelle_Low_Resume.pdf'.
  // When empty, the "Résumé" buttons are hidden.
  resumeUrl: '',

  // TODO: add the email address you want recruiters to use. Hidden while empty.
  email: '',
  linkedin: 'https://www.linkedin.com/in/joelle-l-23b90a2b9/',
  // Taken from this repo's git remote — remove it if you'd rather not link your GitHub.
  github: 'https://github.com/0tycat',

  tagline: 'Learning to adapt, strategising to grow',
  motto: ['Audacious', 'Adapt', 'Cooperation'],

  // Recruiters trust evidence over adjectives. For each value, add ONE short
  // real example in `example` (Situation → what YOU did → result), e.g.
  //   'When our client changed scope mid-project, I re-prioritised the backlog and we still delivered the MVP on time.'
  // Empty examples are hidden.
  values: [
    {
      title: 'Audacious',
      icon: 'fas fa-mountain',
      text: 'I am willing to take the step forward, even when it gets tough.',
      example: 'In kendo, I stepped up to compete at the 34th Lim Kwa Chwee Tournament and received the Best Fighting Spirit Award.'
    },
    {
      title: 'Adapt',
      icon: 'fas fa-shuffle',
      text: 'I adapt quickly, because adaptability is essential in a fast-moving, technology-driven industry.',
      example: 'At Optimai, I built one leave system that follows the different labour laws of Singapore, Malaysia and Myanmar, and integrated Azure email notifications, a cloud database and single sign-on.'
    },
    {
      title: 'Cooperation',
      icon: 'fas fa-people-group',
      text: 'I value cooperation and clear communication because they keep projects and activity planning on track.',
      example: 'As Product Owner for my Final Year Project, I led a 6-person team through 6 fortnightly SCRUM sprints, turning The Circular Classroom\'s needs into a prioritised backlog.'
    }
  ],

  // "Outside of work" strip in the About section. `note` is optional (hidden when '').
  // Icons: any Font Awesome 7 free icon (fas = solid, fa-brands = logos).
  hobbies: [
    { title: 'Yoga', icon: 'fas fa-spa', note: '' },
    { title: 'Running', icon: 'fas fa-person-running', note: '' },
    { title: 'Soap making', icon: 'fas fa-soap', note: '' },
    { title: 'Travelling', icon: 'fas fa-route', note: 'Road trips and flights' },
    { title: 'YouTube commentaries', icon: 'fa-brands fa-youtube', note: 'My go-to listen' }
  ]
}
