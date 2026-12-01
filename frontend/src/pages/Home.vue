<template>
  <div class="home">
    <!-- ───────────── HERO (static: never waits for the API) ───────────── -->
    <section id="top" class="hero" aria-labelledby="hero-title">
      <div class="hero-text">
        <p class="eyebrow">Hi, I'm</p>
        <h1 id="hero-title" class="hero-name">{{ profile.name }}</h1>
        <p class="hero-role">{{ profile.role }} <span class="sep" aria-hidden="true">·</span> {{ profile.school }}</p>
        <p class="hero-headline">{{ profile.headline }}</p>

        <ul class="hero-facts">
          <li><i class="fas fa-location-dot" aria-hidden="true"></i> {{ profile.location }}</li>
          <li v-if="profile.availability" class="fact-open"><span class="pulse" aria-hidden="true"></span> {{ profile.availability }}</li>
        </ul>

        <div class="hero-ctas">
          <a href="#projects" class="cta cta-primary" @click.prevent="jump('projects')">
            View my work <i class="fas fa-arrow-down" aria-hidden="true"></i>
          </a>
          <a v-if="profile.resumeUrl" :href="profile.resumeUrl" class="cta cta-secondary" target="_blank" rel="noopener">
            <i class="fas fa-file-arrow-down" aria-hidden="true"></i> Download résumé
          </a>
          <a href="#contact" class="cta cta-ghost" @click.prevent="jump('contact')">Get in touch</a>
        </div>

        <ul class="socials" aria-label="Profiles">
          <li v-if="profile.linkedin">
            <a :href="profile.linkedin" target="_blank" rel="noopener noreferrer" aria-label="LinkedIn profile"><i class="fab fa-linkedin-in" aria-hidden="true"></i></a>
          </li>
          <li v-if="profile.github">
            <a :href="profile.github" target="_blank" rel="noopener noreferrer" aria-label="GitHub profile"><i class="fab fa-github" aria-hidden="true"></i></a>
          </li>
          <li v-if="profile.email">
            <a :href="`mailto:${profile.email}`" aria-label="Send me an email"><i class="fas fa-envelope" aria-hidden="true"></i></a>
          </li>
        </ul>
      </div>

      <div class="hero-visual">
        <img
          v-if="profile.photo"
          :src="profile.photo"
          :alt="profile.photoAlt"
          class="hero-photo"
          width="320" height="320"
          fetchpriority="high"
        />
        <div v-else class="monogram" aria-hidden="true">{{ profile.initials }}</div>
      </div>
    </section>

    <!-- One quiet, page-level notice if the API is unreachable (instead of an alert per section) -->
    <p v-if="anyFailed" class="page-error" role="status">
      <span>Some sections couldn't be loaded right now — you can still reach me through the contact links below.</span>
      <button class="link-btn" @click="loadAll">Try again</button>
    </p>

    <!-- ───────────── ABOUT ───────────── -->
    <section id="about" class="section" aria-labelledby="about-title">
      <div class="section-head" v-reveal>
        <p class="section-kicker">01</p>
        <h2 id="about-title">About me</h2>
      </div>

      <div class="about-grid" v-reveal>
        <div class="about-copy">
          <p class="lead">{{ profile.summary }}</p>
          <blockquote v-if="profile.tagline" class="tagline">“{{ profile.tagline }}”</blockquote>
        </div>
        <aside class="motto-card" aria-label="My motto">
          <p class="motto-label">My motto</p>
          <p class="motto-words">
            <template v-for="(word, i) in profile.motto" :key="word">
              <span>{{ word }}</span><span v-if="i < profile.motto.length - 1" class="motto-sep" aria-hidden="true">|</span>
            </template>
          </p>
        </aside>
      </div>

      <h3 class="sub-title" v-reveal>How I work</h3>
      <ul class="values-grid">
        <li v-for="v in profile.values" :key="v.title" class="value-card" v-reveal>
          <span class="value-icon" aria-hidden="true"><i :class="v.icon"></i></span>
          <h4>{{ v.title }}</h4>
          <p>{{ v.text }}</p>
          <p v-if="v.example" class="value-example"><strong>In practice:</strong> {{ v.example }}</p>
        </li>
      </ul>
    </section>

    <!-- ───────────── PROJECTS ───────────── -->
    <section id="projects" class="section" aria-labelledby="projects-title">
      <div class="section-head" v-reveal>
        <p class="section-kicker">02</p>
        <h2 id="projects-title">Projects</h2>
        <div v-if="isAuthed" class="editor-tools">
          <button id="add-projects" type="button" class="ed-btn" @click="openEditor('projects')">
            <i class="fas fa-plus" aria-hidden="true"></i> Add project
          </button>
          <button
            v-if="projectCards.length > 1 || reorder.projects"
            type="button"
            class="ed-btn"
            :class="{ 'is-active': reorder.projects }"
            aria-controls="project-list"
            @click="toggleReorder('projects')"
          >
            <i :class="reorder.projects ? 'fas fa-check' : 'fas fa-grip-vertical'" aria-hidden="true"></i>
            {{ reorder.projects ? 'Done' : 'Reorder' }}
          </button>
        </div>
      </div>

      <OrderPanel v-if="isAuthed || orderStatus.projects.state" :active="reorder.projects" :status="orderStatus.projects" />
      <SectionStatus :res="res.projects" :skeletons="2" />
      <div
        v-if="projectCards.length"
        id="project-list"
        ref="projectGridEl"
        class="project-grid"
        :class="{ reordering: reorder.projects }"
      >
        <article
          v-for="(p, i) in shownProjects"
          :key="p.id ?? i"
          class="project-card"
          :class="{ featured: i === 0 && projectCards.length > 2 && !reorder.projects, editable: isAuthed }"
          :data-sort-key="p.sortKey"
          :data-entry="`projects:${p.id}`"
          v-reveal
        >
          <ReorderBar
            v-if="reorder.projects"
            :index="i"
            :total="projectCards.length"
            :name="p.project_name || 'project'"
            :move-id="`projects:${p.sortKey}`"
            @move="(d) => moveItem('projects', p.sortKey, d)"
          />
          <button
            v-else-if="isAuthed"
            type="button"
            class="icon-btn edit-btn"
            :aria-label="`Edit ${p.project_name || 'project'}`"
            title="Edit"
            @click="openEditor('projects', p.id)"
          ><i class="fas fa-pen" aria-hidden="true"></i></button>
          <p class="card-kicker">{{ dateRange(p.start_date, p.end_date, false) }}</p>
          <h3>{{ p.project_name }}</h3>
          <RichText v-if="p.description" :text="p.description" class="card-body" />

          <ul v-if="p.tags.length" class="tags" aria-label="Technologies and skills">
            <li v-for="t in p.tags" :key="t">{{ t }}</li>
          </ul>

          <details v-if="!reorder.projects && (p.takeaways || (p.skills_applied && !p.tagsFromSkills))" class="more">
            <summary>Read more</summary>
            <div v-if="p.skills_applied && !p.tagsFromSkills" class="more-block">
              <h4>Skills applied</h4>
              <RichText :text="p.skills_applied" />
            </div>
            <div v-if="p.takeaways" class="more-block">
              <h4>Key takeaways</h4>
              <RichText :text="p.takeaways" />
            </div>
          </details>

          <div v-if="!reorder.projects && (isUrl(p.url) || isUrl(p.video_demo))" class="card-links">
            <a v-if="isUrl(p.url)" :href="p.url" target="_blank" rel="noopener noreferrer">
              <i class="fas fa-arrow-up-right-from-square" aria-hidden="true"></i> View project
            </a>
            <a v-if="isUrl(p.video_demo)" :href="p.video_demo" target="_blank" rel="noopener noreferrer">
              <i class="fas fa-circle-play" aria-hidden="true"></i> Watch demo
            </a>
          </div>
        </article>
      </div>
      <button
        v-if="projectCards.length > PROJECT_LIMIT && !reorder.projects"
        class="show-more"
        :aria-expanded="showAllProjects"
        @click="showAllProjects = !showAllProjects"
      >
        {{ showAllProjects ? 'Show fewer projects' : `Show all ${projectCards.length} projects` }}
        <i :class="showAllProjects ? 'fas fa-chevron-up' : 'fas fa-chevron-down'" aria-hidden="true"></i>
      </button>
      <p v-if="isEmpty(res.projects) && !activityCards.length" class="empty-note">New projects are on the way — check back soon.</p>

      <!-- Case studies from the E-Portfolio activities (rendered when there are any, or for the editor so they can add one) -->
      <template v-if="activityCards.length || isAuthed">
        <div class="sub-head" v-reveal>
          <h3 class="sub-title">Case studies &amp; highlights</h3>
          <div v-if="isAuthed" class="editor-tools">
            <button id="add-activities" type="button" class="ed-btn" @click="openEditor('activities')">
              <i class="fas fa-plus" aria-hidden="true"></i> Add case study
            </button>
            <button
              v-if="activityCards.length > 1 || reorder.activities"
              type="button"
              class="ed-btn"
              :class="{ 'is-active': reorder.activities }"
              aria-controls="case-list"
              @click="toggleReorder('activities')"
            >
              <i :class="reorder.activities ? 'fas fa-check' : 'fas fa-grip-vertical'" aria-hidden="true"></i>
              {{ reorder.activities ? 'Done' : 'Reorder' }}
            </button>
          </div>
        </div>
        <OrderPanel v-if="isAuthed || orderStatus.activities.state" :active="reorder.activities" :status="orderStatus.activities" />
        <p v-if="isAuthed && !activityCards.length && !res.activities.loading" class="empty-note">
          No case studies yet. Use “Add case study” and it will appear here.
        </p>
        <div
          v-if="activityCards.length"
          id="case-list"
          ref="caseGridEl"
          class="case-grid"
          :class="{ reordering: reorder.activities }"
        >
          <article
            v-for="(a, i) in activityCards"
            :key="a.id"
            class="case-card"
            :class="{ editable: isAuthed }"
            :data-sort-key="a.sortKey"
            :data-entry="`activities:${a.id}`"
            v-reveal
          >
            <ReorderBar
              v-if="reorder.activities"
              :index="i"
              :total="activityCards.length"
              :name="a.activity_name || 'case study'"
              :move-id="`activities:${a.sortKey}`"
              @move="(d) => moveItem('activities', a.sortKey, d)"
            />
            <button
              v-else-if="isAuthed"
              type="button"
              class="icon-btn edit-btn"
              :aria-label="`Edit ${a.activity_name || 'case study'}`"
              title="Edit"
              @click="openEditor('activities', a.id)"
            ><i class="fas fa-pen" aria-hidden="true"></i></button>
            <p class="card-kicker">
              <span v-if="a.activity_type" class="pill">{{ a.activity_type }}</span>
              {{ dateRange(a.start_date, a.finish_date) }}
            </p>
            <h4 class="case-title">{{ a.activity_name }}</h4>
            <p v-if="a.organisation_module" class="case-org">{{ a.organisation_module }}</p>
            <RichText v-if="a.description" :text="a.description" class="card-body" />
            <details v-if="!reorder.activities && (a.what_i_did || a.skills_tools_acquired || a.takeaways)" class="more">
              <summary>Read the case study</summary>
              <div v-if="a.what_i_did" class="more-block"><h5>What I did</h5><RichText :text="a.what_i_did" /></div>
              <div v-if="a.skills_tools_acquired" class="more-block"><h5>Skills &amp; tools</h5><RichText :text="a.skills_tools_acquired" /></div>
              <div v-if="a.takeaways" class="more-block"><h5>What I learned</h5><RichText :text="a.takeaways" /></div>
            </details>
            <div v-if="!reorder.activities && a.links.length" class="card-links">
              <a v-for="(l, li) in a.links" :key="`${li}-${l.url}`" :href="l.url" target="_blank" rel="noopener noreferrer">
                <i class="fas fa-link" aria-hidden="true"></i> {{ l.label }}
              </a>
            </div>
          </article>
        </div>
      </template>
    </section>

    <!-- ───────────── EXPERIENCE ───────────── -->
    <section id="experience" class="section" aria-labelledby="experience-title">
      <div class="section-head" v-reveal>
        <p class="section-kicker">03</p>
        <h2 id="experience-title">Experience</h2>
        <div v-if="isAuthed" class="editor-tools">
          <button id="add-work" type="button" class="ed-btn" @click="openEditor('work')">
            <i class="fas fa-plus" aria-hidden="true"></i> Add work
          </button>
          <button id="add-community" type="button" class="ed-btn" @click="openEditor('community')">
            <i class="fas fa-plus" aria-hidden="true"></i> Add community role
          </button>
          <button
            v-if="timeline.length > 1 || reorder.timeline"
            type="button"
            class="ed-btn"
            :class="{ 'is-active': reorder.timeline }"
            aria-controls="experience-list"
            @click="toggleReorder('timeline')"
          >
            <i :class="reorder.timeline ? 'fas fa-check' : 'fas fa-grip-vertical'" aria-hidden="true"></i>
            {{ reorder.timeline ? 'Done' : 'Reorder' }}
          </button>
        </div>
      </div>

      <OrderPanel v-if="isAuthed || orderStatus.timeline.state" :active="reorder.timeline" :status="orderStatus.timeline" />
      <SectionStatus :res="experienceStatus" :skeletons="2" />
      <ol
        v-if="timeline.length"
        id="experience-list"
        ref="timelineEl"
        class="timeline"
        :class="{ reordering: reorder.timeline }"
      >
        <li
          v-for="(item, i) in shownTimeline"
          :key="item.key"
          class="timeline-item"
          :data-sort-key="item.sortKey"
          :data-entry="`${item.api}:${item.id}`"
          v-reveal
        >
          <div class="timeline-marker" aria-hidden="true">
            <img v-if="item.logo" :src="item.logo" alt="" width="40" height="40" />
            <span v-else><i :class="item.kind === 'Work' ? 'fas fa-briefcase' : 'fas fa-hand-holding-heart'"></i></span>
          </div>
          <div class="timeline-body" :class="{ editable: isAuthed }">
            <ReorderBar
              v-if="reorder.timeline"
              :index="i"
              :total="timeline.length"
              :name="item.title || item.org || 'experience'"
              :move-id="`timeline:${item.sortKey}`"
              @move="(d) => moveItem('timeline', item.sortKey, d)"
            />
            <button
              v-else-if="isAuthed"
              type="button"
              class="icon-btn edit-btn"
              :aria-label="`Edit ${item.title || item.org || 'experience'}`"
              title="Edit"
              @click="openEditor(item.api, item.id)"
            ><i class="fas fa-pen" aria-hidden="true"></i></button>
            <p class="card-kicker">
              <time :datetime="item.start || undefined">{{ dateRange(item.start, item.end) }}</time>
              <span class="pill" :class="{ 'pill-alt': item.kind !== 'Work' }">{{ item.kind }}</span>
            </p>
            <h3>{{ item.title }}</h3>
            <p v-if="item.org" class="timeline-org">{{ item.org }}</p>
            <RichText v-if="item.description" :text="item.description" class="card-body" />
          </div>
        </li>
      </ol>
      <button
        v-if="timeline.length > TIMELINE_LIMIT && !reorder.timeline"
        class="show-more"
        :aria-expanded="showAllExperience"
        @click="showAllExperience = !showAllExperience"
      >
        {{ showAllExperience ? 'Show less' : 'Show earlier experience' }}
        <i :class="showAllExperience ? 'fas fa-chevron-up' : 'fas fa-chevron-down'" aria-hidden="true"></i>
      </button>
      <p v-if="experienceEmpty" class="empty-note">Experience details are being updated — check back soon.</p>
    </section>

    <!-- ───────────── SKILLS + EDUCATION ───────────── -->
    <section id="skills" class="section" aria-labelledby="skills-title">
      <div class="section-head" v-reveal>
        <p class="section-kicker">04</p>
        <h2 id="skills-title">Skills</h2>
        <div v-if="isAuthed" class="editor-tools">
          <button id="add-skills" type="button" class="ed-btn" @click="openEditor('skills')">
            <i class="fas fa-plus" aria-hidden="true"></i> Add skill
          </button>
        </div>
      </div>

      <SectionStatus :res="res.skills" :skeletons="1" />
      <div v-if="skillGroups.length" class="skill-groups">
        <div v-for="g in skillGroups" :key="g.name" class="skill-group" v-reveal>
          <h3>{{ g.name }}</h3>
          <ul class="chips">
            <li
              v-for="s in g.items"
              :key="s.id ?? s.skill_name"
              :class="{ 'chip-editable': isAuthed && s.id != null }"
              :data-entry="isAuthed ? `skills:${s.id}` : null"
            >
              <button
                v-if="isAuthed && s.id != null"
                type="button"
                class="chip-btn"
                :aria-label="`Edit skill ${s.skill_name}`"
                @click="openEditor('skills', s.id)"
              >{{ s.skill_name }} <i class="fas fa-pen" aria-hidden="true"></i></button>
              <template v-else>{{ s.skill_name }}</template>
            </li>
          </ul>
        </div>
      </div>
      <p v-if="!res.skills.loading && !res.skills.error && !skillGroups.length" class="empty-note">Skills are being updated — check back soon.</p>

      <div id="education" class="education">
        <div class="sub-head" v-reveal>
          <h3 class="sub-title">Education</h3>
          <div v-if="isAuthed" class="editor-tools">
            <button id="add-education" type="button" class="ed-btn" @click="openEditor('education')">
              <i class="fas fa-plus" aria-hidden="true"></i> Add education
            </button>
            <button
              v-if="educationCards.length > 1 || reorder.education"
              type="button"
              class="ed-btn"
              :class="{ 'is-active': reorder.education }"
              aria-controls="education-list"
              @click="toggleReorder('education')"
            >
              <i :class="reorder.education ? 'fas fa-check' : 'fas fa-grip-vertical'" aria-hidden="true"></i>
              {{ reorder.education ? 'Done' : 'Reorder' }}
            </button>
          </div>
        </div>
        <OrderPanel v-if="isAuthed || orderStatus.education.state" :active="reorder.education" :status="orderStatus.education" />
        <SectionStatus :res="res.education" :skeletons="1" />
        <ul
          v-if="educationCards.length"
          id="education-list"
          ref="eduListEl"
          class="edu-list"
          :class="{ reordering: reorder.education }"
        >
          <li
            v-for="(e, i) in educationCards"
            :key="e.id"
            class="edu-card"
            :class="{ editable: isAuthed }"
            :data-sort-key="e.sortKey"
            :data-entry="`education:${e.id}`"
            v-reveal
          >
            <ReorderBar
              v-if="reorder.education"
              :index="i"
              :total="educationCards.length"
              :name="e.institute_name || 'education'"
              :move-id="`education:${e.sortKey}`"
              @move="(d) => moveItem('education', e.sortKey, d)"
            />
            <img v-if="e.logo" :src="e.logo" :alt="`${e.institute_name} logo`" width="48" height="48" class="edu-logo" />
            <span v-else class="edu-logo edu-monogram" aria-hidden="true">{{ initialsOf(e.institute_name) }}</span>
            <div class="edu-text">
              <h4>{{ e.institute_name }}</h4>
              <p class="edu-cert">{{ e.certification }}</p>
              <p class="card-kicker">{{ dateRange(e.start_date, e.finish_date) }}</p>
            </div>
            <button
              v-if="isAuthed && !reorder.education"
              type="button"
              class="icon-btn edit-btn edu-edit"
              :aria-label="`Edit ${e.institute_name || 'education'}`"
              title="Edit"
              @click="openEditor('education', e.id)"
            ><i class="fas fa-pen" aria-hidden="true"></i></button>
          </li>
        </ul>
        <p v-if="isEmpty(res.education)" class="empty-note">Education details are being updated — check back soon.</p>
      </div>
    </section>

    <!-- ───────────── CONTACT ───────────── -->
    <section id="contact" class="section contact" aria-labelledby="contact-title">
      <div class="contact-card" v-reveal>
        <p class="section-kicker">05</p>
        <h2 id="contact-title">Let's connect</h2>
        <p class="lead">
          {{ profile.availability || 'I am always happy to chat about opportunities, projects or ideas.' }}
          The quickest way to reach me is below.
        </p>
        <div class="contact-actions">
          <a v-if="profile.email" :href="`mailto:${profile.email}`" class="cta cta-primary"><i class="fas fa-envelope" aria-hidden="true"></i> {{ profile.email }}</a>
          <a v-if="profile.linkedin" :href="profile.linkedin" target="_blank" rel="noopener noreferrer" class="cta" :class="profile.email ? 'cta-secondary' : 'cta-primary'">
            <i class="fab fa-linkedin-in" aria-hidden="true"></i> Connect on LinkedIn
          </a>
          <a v-if="profile.github" :href="profile.github" target="_blank" rel="noopener noreferrer" class="cta cta-secondary"><i class="fab fa-github" aria-hidden="true"></i> GitHub</a>
          <a v-if="profile.resumeUrl" :href="profile.resumeUrl" target="_blank" rel="noopener" class="cta cta-secondary"><i class="fas fa-file-arrow-down" aria-hidden="true"></i> Résumé (PDF)</a>
        </div>
      </div>
    </section>

    <footer class="site-footer">
      <p>© {{ year }} {{ profile.name }} · Built with Vue 3, Flask &amp; Supabase</p>
      <p v-if="isAuthed" class="owner-bar editor-note">
        <i class="fas fa-pen" aria-hidden="true"></i>
        Editor mode — use the Edit / Add buttons on each section, or Reorder to drag items.
      </p>
      <p v-else class="owner-bar">
        <RouterLink to="/login" class="editor-login"><i class="fas fa-lock" aria-hidden="true"></i> Editor's Login</RouterLink>
      </p>
    </footer>

    <!-- Friendly notice while the free-tier backend wakes up -->
    <Transition name="toast">
      <div v-if="showWaking" class="waking-toast" role="status">
        <i class="fas fa-mug-hot" aria-hidden="true"></i>
        Waking up the server (free hosting) — content can take up to a minute on the first visit.
      </div>
    </Transition>

    <!-- Editor pop-up (editors only; lazy-loaded, so visitors never download it).
         Stays mounted while open even if the session expires, so edits aren't lost. -->
    <EntryEditor
      v-if="isAuthed || editorOpen"
      :open="editorOpen"
      :collection="editorCollection"
      :item="editorItem"
      @close="editorOpen = false"
      @saved="onEditorSaved"
      @deleted="onEditorDeleted"
    />
  </div>
</template>

<script setup>
import { computed, defineAsyncComponent, h, nextTick, onBeforeUnmount, onMounted, reactive, ref, shallowRef, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { profile } from '../content/profile.js'
import { getCached, saveOrder } from '../lib/api.js'
import { isAuthed } from '../lib/auth.js'
import { activeSection, prefersReducedMotion, scrollToSection } from '../lib/scrollspy.js'

// Editor pop-up: its own chunk, only fetched when an editor is signed in
const EntryEditor = defineAsyncComponent(() => import('../components/editor/EntryEditor.vue'))

const route = useRoute()
const PROJECT_LIMIT = 4
const TIMELINE_LIMIT = 5
const year = new Date().getFullYear()

// ── Small presentational helpers ─────────────────────────────────────────────
function isUrl(v){ return typeof v === 'string' && /^https?:\/\//i.test(v.trim()) }

function lines(text){
  return String(text ?? '')
    .split(/\r?\n/)
    .map((l) => l.replace(/^\s*(?:[•▪◦*]\s*|-\s+|\d+[.)]\s+)/, '').trim())
    .filter(Boolean)
}

// Renders multi-line text as a bullet list, single-line text as a paragraph
const RichText = {
  props: { text: { type: String, default: '' } },
  setup(props){
    return () => {
      const ls = lines(props.text)
      if(ls.length > 1) return h('ul', { class: 'bullets' }, ls.map((l, i) => h('li', { key: i }, l)))
      return h('p', null, ls[0] || '')
    }
  }
}

// Skeletons while loading / a quiet note on failure (the single retry lives at page level)
const SectionStatus = {
  props: { res: { type: Object, required: true }, skeletons: { type: Number, default: 1 } },
  setup(props){
    return () => {
      const r = props.res
      if(r.loading && !r.data){
        return h('div', { class: 'skeletons', role: 'status' }, [
          h('span', { class: 'visually-hidden' }, 'Loading…'),
          ...Array.from({ length: props.skeletons }, (_, i) => h('div', { class: 'skeleton-card', key: i, 'aria-hidden': 'true' }, [
            h('span', { class: 'sk sk-sm' }), h('span', { class: 'sk sk-lg' }), h('span', { class: 'sk' }), h('span', { class: 'sk sk-md' })
          ]))
        ])
      }
      if(r.error && !r.data) return h('p', { class: 'load-error' }, r.error)
      return null
    }
  }
}

// Editor only: reorder hint + a live region announcing "Saving order…" / "Order saved" / errors.
// The live region is always rendered (while signed in) so screen readers pick up changes.
const OrderPanel = {
  props: { active: { type: Boolean, default: false }, status: { type: Object, required: true } },
  setup(props){
    return () => {
      const s = props.status
      return h('div', { class: 'order-panel' }, [
        props.active
          ? h('p', { class: 'reorder-hint' }, [
              h('i', { class: 'fas fa-grip-vertical', 'aria-hidden': 'true' }),
              ' Drag an item by its handle, or use the arrow buttons. Each change saves automatically.'
            ])
          : null,
        h('p', {
          class: ['order-status', s.state ? `is-${s.state}` : ''],
          role: 'status',
          'aria-live': 'polite'
        }, s.state === 'error' ? [h('strong', null, 'Order not saved. '), s.text] : s.text)
      ])
    }
  }
}

// Editor only, in reorder mode: drag handle (mouse/touch) + Move up / Move down (keyboard/screen readers)
const ReorderBar = {
  props: {
    index: { type: Number, required: true },
    total: { type: Number, required: true },
    name: { type: String, default: 'item' },
    moveId: { type: String, required: true }
  },
  emits: ['move'],
  setup(props, { emit }){
    return () => h('div', { class: 'reorder-bar' }, [
      h('span', { class: 'drag-handle', title: 'Drag to reorder', 'aria-hidden': 'true' }, [
        h('i', { class: 'fas fa-grip-vertical' })
      ]),
      h('span', { class: 'reorder-pos', 'aria-hidden': 'true' }, `${props.index + 1} / ${props.total}`),
      h('button', {
        type: 'button',
        class: 'icon-btn',
        disabled: props.index <= 0,
        'aria-label': `Move ${props.name} up`,
        title: 'Move up',
        'data-move': `${props.moveId}:up`,
        onClick: () => emit('move', -1)
      }, [h('i', { class: 'fas fa-arrow-up', 'aria-hidden': 'true' })]),
      h('button', {
        type: 'button',
        class: 'icon-btn',
        disabled: props.index >= props.total - 1,
        'aria-label': `Move ${props.name} down`,
        title: 'Move down',
        'data-move': `${props.moveId}:down`,
        onClick: () => emit('move', 1)
      }, [h('i', { class: 'fas fa-arrow-down', 'aria-hidden': 'true' })])
    ])
  }
}

function monthYear(iso){
  if(!iso || typeof iso !== 'string') return ''
  const [y, m] = iso.split('-')
  const yi = Number(y), mi = Number(m)
  if(!yi) return ''
  if(!mi) return String(yi)
  return new Date(yi, mi - 1, 1).toLocaleString('en-SG', { month: 'short', year: 'numeric' })
}

function dateRange(start, end, openEnded = true){
  const s = monthYear(start), e = monthYear(end)
  if(s && e) return s === e ? s : `${s} – ${e}`
  if(s) return openEnded ? `${s} – Present` : s
  return e
}

function initialsOf(name){
  return String(name || '')
    .split(/\s+/)
    .filter((w) => /^[A-Za-z]/.test(w))
    .slice(0, 2)
    .map((w) => w[0].toUpperCase())
    .join('')
}

function splitTags(value){
  const raw = Array.isArray(value) ? value : String(value ?? '').split(/[\n,;|•]+/)
  const seen = new Set()
  const out = []
  for(const item of raw){
    const t = String(item).replace(/^[\s\-*•]+/, '').trim()
    const key = t.toLowerCase()
    if(t && !seen.has(key)){ seen.add(key); out.push(t) }
  }
  return out
}

// Logos arrive as base64 text; sniff the image type from the first bytes
function logoSrc(b64){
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

// Sort newest first; ongoing items (no end date) on top
function byRecency(startKey, endKey){
  return (a, b) => {
    const ae = a[endKey] || (a[startKey] ? '9999-12-31' : '')
    const be = b[endKey] || (b[startKey] ? '9999-12-31' : '')
    if(ae !== be) return be.localeCompare(ae)
    return String(b[startKey] || '').localeCompare(String(a[startKey] || ''))
  }
}

// Editor-chosen order (sort_order) wins when any row in the list has one; rows without
// one (e.g. entries added after the last reorder) come first in recency order, so a new
// entry shows at the top until it is moved. With no sort_order anywhere, it's recency as before.
function hasSortOrder(row){ return typeof row?.sort_order === 'number' && Number.isFinite(row.sort_order) }
function orderRows(rows, recency){
  const list = Array.isArray(rows) ? [...rows] : []
  if(!list.some(hasSortOrder)) return list.sort(recency)
  const ranked = list.filter(hasSortOrder).sort((a, b) => a.sort_order - b.sort_order)
  const rest = list.filter((r) => !hasSortOrder(r)).sort(recency)
  return rest.concat(ranked)
}

// Apply a local order (array of sortKeys) while a reorder is being saved, so nothing jumps
function withOverride(list, keys){
  if(!keys || !keys.length) return list
  const pos = new Map(keys.map((k, i) => [k, i]))
  const last = keys.length
  return [...list].sort((a, b) => (pos.has(a.sortKey) ? pos.get(a.sortKey) : last) - (pos.has(b.sortKey) ? pos.get(b.sortKey) : last))
}

// ── Data (stale-while-revalidate, cold-start friendly) ───────────────────────
// Strip file blobs before caching/rendering: public visitors don't need them,
// and they can be megabytes each.
function sanitize(rows){
  if(!Array.isArray(rows)) return []
  return rows.map((row) => {
    const out = {}
    for(const [k, v] of Object.entries(row || {})){
      if(['project_files', 'artefacts_evidence_files', 'images', 'files'].includes(k)) continue
      if((k === 'organization_logo' || k === 'organisation_logo') && typeof v === 'string' && v.length > 300000) continue
      out[k] = v
    }
    return out
  })
}

const SOURCES = {
  projects: '/api/projects',
  activities: '/api/e-portfolio',
  work: '/api/work',
  community: '/api/community',
  skills: '/api/skills',
  education: '/api/education'
}

const res = reactive(Object.fromEntries(
  Object.keys(SOURCES).map((k) => [k, { data: null, loading: true, error: '' }])
))

async function load(key){
  const r = res[key]
  r.loading = true
  r.error = ''
  const { cached, fresh } = getCached(SOURCES[key], { transform: sanitize })
  if(cached && !r.data) r.data = cached
  try{
    r.data = await fresh
  }catch(err){
    console.warn(`[portfolio] ${SOURCES[key]} failed:`, err)
    if(!r.data) r.error = 'This section could not be loaded right now.'
  }finally{
    r.loading = false
  }
}

// Returns the load promises (each load() handles its own errors)
function loadAll(){
  return Object.keys(SOURCES)
    .filter((k) => !res[k].data || res[k].error)
    .map((k) => load(k))
}

function isEmpty(r){ return !r.loading && !r.error && Array.isArray(r.data) && r.data.length === 0 }

const anyFailed = computed(() => Object.values(res).some((r) => r.error && !r.data))

// "Waking up the server" notice: only if something is still empty after a few seconds
const slowTimerFired = ref(false)
let slowTimer = null
const showWaking = computed(() =>
  slowTimerFired.value && Object.values(res).some((r) => r.loading && !r.data)
)

// ── Reorder state (editor only; declared here because the view models read it) ──
// List keys: projects | activities (case studies) | timeline (work + community) | education
const ORDER_LISTS = ['projects', 'activities', 'timeline', 'education']
const reorder = reactive(Object.fromEntries(ORDER_LISTS.map((k) => [k, false])))
const orderOverride = reactive(Object.fromEntries(ORDER_LISTS.map((k) => [k, null])))
const orderStatus = reactive(Object.fromEntries(ORDER_LISTS.map((k) => [k, { state: '', text: '' }])))

// ── View models ──────────────────────────────────────────────────────────────
// sortKey identifies an item inside its list; api is the collection used by /api/order
const projectBase = computed(() =>
  orderRows(res.projects.data, byRecency('start_date', 'end_date'))
    .map((p) => {
      let tags = splitTags(p.technologies)
      let tagsFromSkills = false
      if(!tags.length && p.skills_applied){
        const fromSkills = splitTags(p.skills_applied)
        if(fromSkills.length && fromSkills.length <= 10 && fromSkills.every((t) => t.length <= 28)){
          tags = fromSkills
          tagsFromSkills = true
        }
      }
      return { ...p, tags, tagsFromSkills, sortKey: String(p.id), api: 'projects' }
    })
)
const projectCards = computed(() => withOverride(projectBase.value, orderOverride.projects))
const showAllProjects = ref(false)
const shownProjects = computed(() =>
  (showAllProjects.value || reorder.projects) ? projectCards.value : projectCards.value.slice(0, PROJECT_LIMIT)
)

const activityBase = computed(() =>
  orderRows(res.activities.data, byRecency('start_date', 'finish_date'))
    .map((a) => ({
      ...a,
      sortKey: String(a.id),
      api: 'e-portfolio',
      // Pull URLs out of each line ("Slides: https://…" works too); text before the URL becomes the label
      links: (() => {
        const seen = new Set()
        const out = []
        for(const line of lines(a.artefacts_evidence_links_texts)){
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
      })()
    }))
)
const activityCards = computed(() => withOverride(activityBase.value, orderOverride.activities))

// Work + community share ONE sort_order sequence, so the merged timeline can be ordered freely
const timelineBase = computed(() => {
  const work = (res.work.data || []).map((w) => ({
    key: `w-${w.id}`,
    sortKey: `w-${w.id}`,
    api: 'work',
    id: w.id,
    sort_order: w.sort_order,
    kind: 'Work',
    title: w.role || w.company_name,
    org: w.role ? w.company_name : '',
    start: w.start_date,
    end: w.end_date,
    description: w.description,
    logo: logoSrc(w.organization_logo)
  }))
  const community = (res.community.data || []).map((c) => ({
    key: `c-${c.id}`,
    sortKey: `c-${c.id}`,
    api: 'community',
    id: c.id,
    sort_order: c.sort_order,
    kind: 'Leadership & community',
    title: c.role || c.programme_name,
    org: c.role ? c.programme_name : '',
    start: c.start_date,
    end: c.end_date,
    description: c.description,
    logo: ''
  }))
  return orderRows([...work, ...community], byRecency('start', 'end'))
})
const timeline = computed(() => withOverride(timelineBase.value, orderOverride.timeline))
const showAllExperience = ref(false)
const shownTimeline = computed(() =>
  (showAllExperience.value || reorder.timeline) ? timeline.value : timeline.value.slice(0, TIMELINE_LIMIT)
)
// Experience merges two endpoints — skeleton until both settle, note if either failed with nothing shown
const experienceStatus = computed(() => {
  const loading = res.work.loading || res.community.loading
  const failed = res.work.error || res.community.error
  return {
    data: timeline.value.length ? timeline.value : null,
    loading,
    error: !loading && failed ? failed : ''
  }
})
const experienceEmpty = computed(() =>
  !res.work.loading && !res.community.loading && !res.work.error && !res.community.error && !timeline.value.length
)

// Group skills by category if the data has one, otherwise by proficiency label
const LEVEL_RANK = [
  [/expert|advanced|proficient|strong|fluent/i, 3],
  [/intermediate|working|competent|moderate/i, 2],
  [/beginner|basic|familiar|learning|novice|elementary/i, 1]
]
function rankLabel(label){
  for(const [re, n] of LEVEL_RANK) if(re.test(label)) return n
  return 0
}
const skillGroups = computed(() => {
  const list = res.skills.data || []
  const byCategory = list.some((s) => s.category)
  const groups = new Map()
  for(const s of list){
    if(!s?.skill_name) continue
    const name = byCategory ? (s.category || 'Other') : (s.proficiency_label || 'Skills')
    if(!groups.has(name)) groups.set(name, [])
    groups.get(name).push(s)
  }
  const arr = [...groups.entries()].map(([name, items]) => ({
    name,
    items: items.sort((a, b) => a.skill_name.localeCompare(b.skill_name))
  }))
  return byCategory
    ? arr.sort((a, b) => b.items.length - a.items.length)
    : arr.sort((a, b) => rankLabel(b.name) - rankLabel(a.name) || a.name.localeCompare(b.name))
})

const educationBase = computed(() =>
  orderRows(res.education.data, byRecency('start_date', 'finish_date'))
    .map((e) => ({ ...e, logo: logoSrc(e.organisation_logo), sortKey: String(e.id), api: 'education' }))
)
const educationCards = computed(() => withOverride(educationBase.value, orderOverride.education))

// ── Editor pop-up (EntryEditor) ──────────────────────────────────────────────
const editorOpen = ref(false)
const editorCollection = ref('projects')
const editorItem = shallowRef(null)

// Editor collection → the res keys to re-fetch, the section to fall back on, the "Add" button
const EDITOR_SECTION = { projects: 'projects', activities: 'projects', work: 'experience', community: 'experience', skills: 'skills', education: 'education' }
const ADD_BUTTON_ID = { projects: 'add-projects', activities: 'add-activities', work: 'add-work', community: 'add-community', skills: 'add-skills', education: 'add-education' }
// Which reorderable lists show each collection
const LISTS_FOR = { projects: ['projects'], activities: ['activities'], work: ['timeline'], community: ['timeline'], education: ['education'], skills: [] }

// The editor needs the real API row (not a view model). Home's cached rows have file blobs
// stripped; EntryEditor fetches the live row itself whenever it needs files or a logo.
function openEditor(collection, id = null){
  let row = null
  if(id != null){
    const found = (res[collection]?.data || []).find((r) => String(r?.id) === String(id))
    if(!found) return
    row = { ...found }
  }
  editorCollection.value = collection
  editorItem.value = row
  editorOpen.value = true
}

// Re-run `task` while keeping the edited item (or its section) where it was on screen
function instantScrollBy(dy){
  const root = document.documentElement
  const prev = root.style.scrollBehavior
  root.style.scrollBehavior = 'auto'
  window.scrollTo(0, window.scrollY + dy)
  root.style.scrollBehavior = prev
}
async function keepScroll(selectors, task){
  let anchor = null
  for(const sel of selectors){
    const el = sel ? document.querySelector(sel) : null
    if(el){ anchor = { sel, top: el.getBoundingClientRect().top }; break }
  }
  const startY = window.scrollY
  try{
    await task()
  }finally{
    await nextTick()
    const el = anchor ? document.querySelector(anchor.sel) : null
    // Only correct if nobody (the visitor, or the browser's own scroll anchoring) moved the page meanwhile
    if(el && Math.abs(window.scrollY - startY) < 2){
      const delta = el.getBoundingClientRect().top - anchor.top
      if(Math.abs(delta) > 1) instantScrollBy(delta)
    }
  }
}

async function refreshAfterEdit(evt, removed){
  editorOpen.value = false
  const collection = evt?.collection || editorCollection.value
  const id = evt?.id
  const selectors = [
    !removed && id != null ? `[data-entry="${collection}:${id}"]` : '',
    `#${EDITOR_SECTION[collection] || 'top'}`
  ]
  if(!res[collection]) return
  await keepScroll(selectors, () => load(collection))
  // Fresh data now carries the saved order; drop any local order for the affected lists
  for(const listKey of LISTS_FOR[collection] || []){
    if(!orderSync[listKey].busy && !orderSync[listKey].queued) orderOverride[listKey] = null
  }
  // If the button that opened the editor is gone (e.g. the entry was deleted), focus the section's Add button
  await nextTick()
  const active = document.activeElement
  if(!active || active === document.body){
    document.getElementById(ADD_BUTTON_ID[collection])?.focus({ preventScroll: true })
  }
}
function onEditorSaved(evt){ return refreshAfterEdit(evt, false) }
function onEditorDeleted(evt){ return refreshAfterEdit(evt, true) }

// ── Reorder mode (drag and drop with SortableJS, plus Move up / Move down) ───
const projectGridEl = ref(null)
const caseGridEl = ref(null)
const timelineEl = ref(null)
const eduListEl = ref(null)
const LIST_EL = { projects: projectGridEl, activities: caseGridEl, timeline: timelineEl, education: eduListEl }

function listItems(listKey){
  if(listKey === 'projects') return projectCards.value
  if(listKey === 'activities') return activityCards.value
  if(listKey === 'timeline') return timeline.value
  return educationCards.value
}
function baseItems(listKey){
  if(listKey === 'projects') return projectBase.value
  if(listKey === 'activities') return activityBase.value
  if(listKey === 'timeline') return timelineBase.value
  return educationBase.value
}
const currentKeys = (listKey) => listItems(listKey).map((x) => x.sortKey)
function sameKeys(a, b){ return !!a && !!b && a.length === b.length && a.every((k, i) => k === b[i]) }
function itemName(listKey, key){
  const x = listItems(listKey).find((it) => it.sortKey === key)
  if(!x) return 'item'
  if(listKey === 'projects') return x.project_name || 'project'
  if(listKey === 'activities') return x.activity_name || 'case study'
  if(listKey === 'timeline') return x.title || x.org || 'experience'
  return x.institute_name || 'education'
}

const statusTimers = {}
function setOrderStatus(listKey, state, text){
  clearTimeout(statusTimers[listKey])
  orderStatus[listKey].state = state
  orderStatus[listKey].text = text
  if(state === 'saved'){
    statusTimers[listKey] = setTimeout(() => {
      if(orderStatus[listKey].state === 'saved'){ orderStatus[listKey].state = ''; orderStatus[listKey].text = '' }
    }, 4000)
  }
}

// Saves are serialised per list (latest order wins) so overlapping requests can't land out of order.
// confirmed = the last order the server is known to have (what we revert to on failure).
const orderSync = Object.fromEntries(ORDER_LISTS.map((k) => [k, { busy: false, queued: null, note: '', confirmed: null }]))

function commitOrder(listKey, keys, note = ''){
  const st = orderSync[listKey]
  if(!st.busy) st.confirmed = currentKeys(listKey)
  orderOverride[listKey] = keys // optimistic
  st.queued = keys
  st.note = note
  if(st.busy) setOrderStatus(listKey, 'saving', `${note} Saving order…`.trim())
  else flushOrder(listKey)
}

// sort_order = position in the whole list; the merged timeline is split into work + community
async function saveKeys(listKey, keys){
  const byKey = new Map(listItems(listKey).map((x) => [x.sortKey, x]))
  const groups = {}
  keys.forEach((k, i) => {
    const x = byKey.get(k)
    if(!x || x.id == null) return
    if(!groups[x.api]) groups[x.api] = []
    groups[x.api].push({ id: Number(x.id), sort_order: i })
  })
  for(const [api, items] of Object.entries(groups)){
    await saveOrder(api, items)
  }
}

// The server's message is shown as-is (e.g. the 409 "run the migration" text). Only the
// generic network / missing-route cases get a hint, since they carry no message of their own.
function orderErrorText(err){
  const msg = String(err?.message || '').trim()
  if(!msg) return 'Something went wrong. Please try again.'
  if(/^Request failed \(404\)$/.test(msg) || /failed to fetch|networkerror|load failed/i.test(msg)){
    return `${msg}. The server may still be waking up, or it doesn't have the ordering update yet. Try again in a minute.`
  }
  return msg
}

function reloadList(listKey){
  const keys = listKey === 'timeline' ? ['work', 'community'] : [listKey]
  return Promise.all(keys.map((k) => load(k)))
}

async function flushOrder(listKey){
  const st = orderSync[listKey]
  st.busy = true
  try{
    while(st.queued){
      const keys = st.queued
      st.queued = null
      setOrderStatus(listKey, 'saving', `${st.note} Saving order…`.trim())
      await saveKeys(listKey, keys)
      st.confirmed = keys
    }
  }catch(err){
    st.queued = null
    st.busy = false
    // Part of the order may already be saved (the timeline is two requests, and rows are
    // written one by one), so show what the server actually has rather than assuming.
    orderOverride[listKey] = null
    setOrderStatus(listKey, 'error', orderErrorText(err))
    await reloadList(listKey)
    return
  }
  st.busy = false
  setOrderStatus(listKey, 'saved', 'Order saved.')
  await reloadList(listKey)
  // Drop the local order once the fresh data shows the same thing (and no newer save started)
  if(!st.busy && !st.queued && sameKeys(baseItems(listKey).map((x) => x.sortKey), orderOverride[listKey])){
    orderOverride[listKey] = null
  }
}

async function moveItem(listKey, key, delta){
  const keys = currentKeys(listKey)
  const from = keys.indexOf(key)
  const to = from + delta
  if(from < 0 || to < 0 || to >= keys.length) return
  const next = keys.slice()
  next.splice(from, 1)
  next.splice(to, 0, key)
  commitOrder(listKey, next, `Moved ${itemName(listKey, key)} to position ${to + 1} of ${next.length}.`)
  // Vue may move the focused button's node; put focus back on it (or its twin if it's now disabled)
  await nextTick()
  const dir = delta < 0 ? 'up' : 'down'
  const other = delta < 0 ? 'down' : 'up'
  const btn =
    document.querySelector(`[data-move="${listKey}:${key}:${dir}"]:not([disabled])`) ||
    document.querySelector(`[data-move="${listKey}:${key}:${other}"]:not([disabled])`)
  btn?.focus()
}

// SortableJS is loaded on demand the first time an editor enters reorder mode
let SortableLib = null
const sortables = {}

function destroySortable(listKey){
  const inst = sortables[listKey]
  if(inst){
    try{ inst.destroy() }catch{ /* already gone */ }
    delete sortables[listKey]
  }
}

function attachSortable(listKey){
  destroySortable(listKey)
  const el = LIST_EL[listKey].value
  if(!el || !SortableLib || !reorder[listKey]) return
  let dragNext = null
  sortables[listKey] = SortableLib.create(el, {
    handle: '.drag-handle',
    draggable: '[data-sort-key]',
    animation: prefersReducedMotion() ? 0 : 150,
    ghostClass: 'sortable-ghost',
    chosenClass: 'sortable-chosen',
    dragClass: 'sortable-drag',
    fallbackOnBody: true,
    onStart(evt){ dragNext = evt.item.nextSibling },
    onEnd(evt){
      const { item, from } = evt
      // Read the order Sortable produced, then undo its DOM move so Vue's virtual DOM
      // stays in sync; Vue re-renders the new order from the reactive state below.
      const keys = Array.from(from.children)
        .map((c) => c.getAttribute('data-sort-key'))
        .filter((k, i, arr) => k && arr.indexOf(k) === i)
      from.insertBefore(item, dragNext && dragNext.parentNode === from ? dragNext : null)
      dragNext = null
      const key = item.getAttribute('data-sort-key')
      if(evt.oldIndex === evt.newIndex || !key || sameKeys(keys, currentKeys(listKey))) return
      commitOrder(listKey, keys, `Moved ${itemName(listKey, key)} to position ${keys.indexOf(key) + 1} of ${keys.length}.`)
    }
  })
}

async function toggleReorder(listKey){
  if(reorder[listKey]){
    reorder[listKey] = false
    destroySortable(listKey)
    return
  }
  reorder[listKey] = true
  if(orderStatus[listKey].state === 'error') setOrderStatus(listKey, '', '')
  if(!SortableLib){
    try{
      const mod = await import('sortablejs')
      SortableLib = mod.default || mod.Sortable || mod
    }catch(err){
      console.warn('[portfolio] sortablejs failed to load:', err)
      setOrderStatus(listKey, 'error', 'Drag and drop could not be loaded. Use the Move up / Move down buttons instead.')
      return
    }
  }
  await nextTick()
  if(reorder[listKey]) attachSortable(listKey)
}

// If a list element is replaced (e.g. it re-renders after a reload), re-attach Sortable to the new one
watch([projectGridEl, caseGridEl, timelineEl, eduListEl], () => {
  for(const k of ORDER_LISTS){
    const el = LIST_EL[k].value
    if(!reorder[k] || !SortableLib) continue
    if(!el) destroySortable(k)
    else if(!sortables[k] || sortables[k].el !== el) attachSortable(k)
  }
}, { flush: 'post' })

// Signed out (logout or expired session): leave reorder mode everywhere
watch(isAuthed, (on) => {
  if(on) return
  for(const k of ORDER_LISTS){
    reorder[k] = false
    destroySortable(k)
  }
})

// ── Scrolling, scroll-spy and reveal-on-scroll ───────────────────────────────
function jump(id){
  if(scrollToSection(id)){
    try{ history.replaceState({ ...(history.state || {}) }, '', `#${id}`) }catch{ /* ignore */ }
  }
}

const SPY_IDS = ['about', 'projects', 'experience', 'skills', 'contact']
let spy = null
// Section whose top has passed the middle band of the viewport
function currentSection(){
  let current = ''
  for(const id of SPY_IDS){
    const el = document.getElementById(id)
    if(el && el.getBoundingClientRect().top <= window.innerHeight * 0.45) current = id
  }
  return current
}
function onScroll(){
  const doc = document.documentElement
  if(window.innerHeight + window.scrollY >= doc.scrollHeight - 8) activeSection.value = 'contact'
  else if(window.scrollY < 160) activeSection.value = ''
  else if(activeSection.value === 'contact') activeSection.value = currentSection()
}

let revealObserver = null
const vReveal = {
  mounted(el){
    if(prefersReducedMotion() || typeof IntersectionObserver === 'undefined') return
    el.classList.add('reveal')
    if(!revealObserver){
      revealObserver = new IntersectionObserver((entries) => {
        for(const entry of entries){
          if(entry.isIntersecting){
            entry.target.classList.add('is-visible')
            revealObserver.unobserve(entry.target)
          }
        }
      }, { rootMargin: '0px 0px -6% 0px', threshold: 0.04 })
    }
    revealObserver.observe(el)
  },
  unmounted(el){ revealObserver?.unobserve(el) }
}

const USER_SCROLL_EVENTS = ['wheel', 'touchstart', 'keydown']
let markUserScrolled = null

onMounted(() => {
  const pending = loadAll()
  slowTimer = setTimeout(() => { slowTimerFired.value = true }, 6000)

  // Deep links (/#skills, or old /skills links): content above the target loads late and pushes
  // it down, so re-scroll once everything has settled — unless the visitor already scrolled.
  const target = route.hash ? route.hash.slice(1) : ''
  if(target && pending.length){
    let userScrolled = false
    markUserScrolled = () => { userScrolled = true }
    USER_SCROLL_EVENTS.forEach((e) => window.addEventListener(e, markUserScrolled, { passive: true, once: true }))
    Promise.allSettled(pending).then(() => nextTick()).then(() => {
      USER_SCROLL_EVENTS.forEach((e) => window.removeEventListener(e, markUserScrolled))
      if(!userScrolled && route.path === '/' && route.hash === `#${target}`) scrollToSection(target)
    })
  }

  if(typeof IntersectionObserver !== 'undefined'){
    spy = new IntersectionObserver((entries) => {
      const doc = document.documentElement
      if(window.innerHeight + window.scrollY >= doc.scrollHeight - 8) return
      for(const entry of entries){
        if(entry.isIntersecting) activeSection.value = entry.target.id
      }
    }, { rootMargin: '-45% 0px -50% 0px' })
    SPY_IDS.forEach((id) => {
      const el = document.getElementById(id)
      if(el) spy.observe(el)
    })
  }
  window.addEventListener('scroll', onScroll, { passive: true })
  onScroll()
})

onBeforeUnmount(() => {
  clearTimeout(slowTimer)
  spy?.disconnect()
  revealObserver?.disconnect()
  revealObserver = null
  window.removeEventListener('scroll', onScroll)
  if(markUserScrolled) USER_SCROLL_EVENTS.forEach((e) => window.removeEventListener(e, markUserScrolled))
  ORDER_LISTS.forEach((k) => { destroySortable(k); clearTimeout(statusTimers[k]) })
  activeSection.value = ''
})
</script>

<style scoped>
.home{
  max-width: 1120px;
  margin: 0 auto;
  padding: 0 4px;
}

/* ── Hero ── */
.hero{
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr);
  align-items: center;
  gap: 48px;
  min-height: min(760px, calc(100svh - 110px));
  padding: 40px 0 56px;
}
.eyebrow{
  margin: 0 0 4px;
  font-size: 1.05rem;
  font-weight: 600;
  color: var(--accent);
  letter-spacing: .02em;
}
.hero-name{
  margin: 0;
  font-size: clamp(2.6rem, 1.6rem + 4.2vw, 4.6rem);
  line-height: 1.05;
  font-weight: 800;
  letter-spacing: -0.03em;
  color: var(--text-primary);
}
.hero-role{
  margin: 14px 0 0;
  font-size: clamp(1.05rem, .95rem + .5vw, 1.3rem);
  font-weight: 600;
  color: var(--text-secondary);
}
.hero-role .sep{ color: var(--accent); margin: 0 4px; }
.hero-headline{
  margin: 18px 0 0;
  max-width: 34ch;
  font-size: clamp(1.25rem, 1rem + 1.1vw, 1.75rem);
  line-height: 1.35;
  font-weight: 500;
  color: var(--text-primary);
}
.hero-facts{
  list-style: none;
  display: flex;
  flex-wrap: wrap;
  gap: 8px 18px;
  padding: 0;
  margin: 22px 0 0;
  color: var(--muted);
  font-size: .95rem;
}
.hero-facts i{ color: var(--accent); margin-right: 4px; }
.fact-open{ color: var(--text-primary); font-weight: 600; display: inline-flex; align-items: center; gap: 8px; }
.pulse{
  width: 9px; height: 9px; border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 0 0 rgba(34,197,94,.6);
}
@media (prefers-reduced-motion: no-preference){
  .pulse{ animation: pulse 2s infinite; }
}
@keyframes pulse{ 70%{ box-shadow: 0 0 0 8px rgba(34,197,94,0); } 100%{ box-shadow: 0 0 0 0 rgba(34,197,94,0); } }

.hero-ctas{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 28px; }

.socials{ list-style: none; display: flex; gap: 10px; padding: 0; margin: 24px 0 0; }
.socials a{
  display: inline-flex; align-items: center; justify-content: center;
  width: 42px; height: 42px;
  border-radius: 50%;
  border: 1px solid var(--surface-border);
  background: var(--surface);
  color: var(--text-primary);
  font-size: 1.05rem;
  text-decoration: none;
  transition: transform .2s ease, border-color .2s ease, color .2s ease;
}
.socials a:hover{ transform: translateY(-2px); border-color: var(--accent); color: var(--accent); }

.hero-visual{ display: flex; justify-content: center; position: relative; }
.hero-visual::before{
  content: '';
  position: absolute;
  width: 78%; aspect-ratio: 1;
  border-radius: 50%;
  background: radial-gradient(circle, var(--accent-soft) 0%, transparent 70%);
  filter: blur(8px);
  z-index: 0;
}
.hero-photo, .monogram{
  position: relative;
  z-index: 1;
  width: min(320px, 70vw);
  aspect-ratio: 1;
  height: auto;
  border-radius: 50%;
  border: 6px solid var(--surface);
  box-shadow: 0 0 0 3px var(--gold), var(--shadow);
}
.hero-photo{ object-fit: cover; }
.monogram{
  display: flex; align-items: center; justify-content: center;
  background: var(--hero-gradient);
  color: #fff;
  font-size: clamp(4rem, 3rem + 4vw, 6.5rem);
  font-weight: 800;
  letter-spacing: -0.04em;
}

/* ── CTAs ── */
.cta{
  display: inline-flex; align-items: center; gap: 8px;
  min-height: 44px;
  padding: 10px 20px;
  border-radius: 999px;
  font-weight: 600;
  font-size: .98rem;
  text-decoration: none;
  border: 2px solid transparent;
  transition: transform .2s ease, background .2s ease, border-color .2s ease, color .2s ease;
}
.cta:hover{ transform: translateY(-2px); }
.cta-primary{ background: var(--accent); color: var(--accent-contrast); }
.cta-primary:hover{ background: var(--accent-hover); }
.cta-secondary{ background: var(--surface); color: var(--text-primary); border-color: var(--surface-border); }
.cta-secondary:hover{ border-color: var(--accent); color: var(--accent); }
.cta-ghost{ color: var(--text-primary); border-color: transparent; text-decoration: underline; text-underline-offset: 4px; }
.cta-ghost:hover{ color: var(--accent); }

/* ── Sections ── */
/* Anchor offset comes from html{scroll-padding-top} (styles.css) and the router's top:80 */
.section{
  padding: 72px 0 24px;
}
.section-head{
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6px 14px;
  margin-bottom: 28px;
}
.section-kicker{
  margin: 0;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: .95rem;
  color: var(--accent);
}
.section-head h2, .contact-card h2{
  margin: 0;
  font-size: clamp(1.8rem, 1.4rem + 1.6vw, 2.5rem);
  font-weight: 800;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}
.section-head::after{
  content: '';
  flex: 1 1 80px;
  height: 1px;
  background: var(--surface-border);
  align-self: center;
  order: 5;
}
.sub-head{ display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap; }
.sub-title{
  margin: 40px 0 16px;
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text-primary);
}
.lead{
  font-size: 1.1rem;
  line-height: 1.7;
  color: var(--text-secondary);
  max-width: 65ch;
  margin: 0;
}

/* ── About ── */
.about-grid{
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr);
  gap: 32px;
  align-items: start;
}
.tagline{
  margin: 20px 0 0;
  padding-left: 16px;
  border-left: 3px solid var(--gold);
  font-style: italic;
  color: var(--text-primary);
}
.motto-card{
  background: var(--hero-gradient);
  color: #fff;
  border-radius: 18px;
  padding: 24px;
  box-shadow: var(--shadow);
}
.motto-label{ margin: 0 0 8px; font-size: .8rem; letter-spacing: .14em; text-transform: uppercase; opacity: .9; }
.motto-words{ margin: 0; font-size: 1.45rem; font-weight: 700; display: flex; flex-wrap: wrap; gap: 4px 10px; }
.motto-sep{ color: var(--gold-on-dark); font-weight: 400; }

.values-grid{
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 16px;
}
.value-card{
  background: var(--surface);
  border: 1px solid var(--surface-border);
  border-radius: 16px;
  padding: 22px;
}
.value-icon{
  display: inline-flex; align-items: center; justify-content: center;
  width: 40px; height: 40px;
  border-radius: 12px;
  background: var(--accent-soft);
  color: var(--accent);
  margin-bottom: 12px;
}
.value-card h4{ margin: 0 0 6px; font-size: 1.1rem; color: var(--text-primary); }
.value-card p{ margin: 0; color: var(--text-secondary); line-height: 1.6; }
.value-example{ margin-top: 10px !important; font-size: .95rem; }

/* ── Cards (projects / case studies) ── */
.project-grid, .case-grid{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr));
  gap: 18px;
}
.project-card, .case-card{
  display: flex;
  flex-direction: column;
  gap: 10px;
  background: var(--surface);
  border: 1px solid var(--surface-border);
  border-radius: 18px;
  padding: 24px;
  transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
}
.project-card:hover, .case-card:hover{ transform: translateY(-3px); border-color: var(--accent); box-shadow: var(--shadow); }
.project-card.featured{ grid-column: 1 / -1; }
.project-card h3, .case-title{ margin: 0; font-size: 1.25rem; font-weight: 700; color: var(--text-primary); }
.card-kicker{
  margin: 0;
  display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
  font-size: .85rem;
  color: var(--muted);
}
.case-org, .timeline-org{ margin: 0; font-weight: 600; color: var(--text-secondary); }
.card-body{ color: var(--text-secondary); line-height: 1.65; margin: 0; }
/* Long pasted URLs in API text must wrap instead of widening the page on phones */
.card-body, .more-block, .timeline-body, .project-card, .case-card, .skill-group, .edu-card{ overflow-wrap: anywhere; }
.card-body :deep(p){ margin: 0; }
:deep(.bullets){ margin: 0; padding-left: 1.2em; }
:deep(.bullets li){ margin: 2px 0; }
.more-block :deep(p), .more-block :deep(.bullets){ color: var(--text-secondary); line-height: 1.6; }

.tags, .chips{
  list-style: none;
  display: flex; flex-wrap: wrap; gap: 8px;
  padding: 0; margin: 4px 0 0;
}
.tags li, .chips li{
  font-size: .82rem;
  font-weight: 600;
  padding: 4px 12px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
}
.pill{
  font-size: .75rem;
  font-weight: 700;
  padding: 2px 10px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
}
.pill-alt{ background: var(--gold-soft); color: var(--gold-text); }

.more summary{
  cursor: pointer;
  font-weight: 600;
  color: var(--accent);
  width: fit-content;
}
.more[open] summary{ margin-bottom: 8px; }
.more-block h4, .more-block h5{ margin: 10px 0 4px; font-size: .95rem; color: var(--text-primary); }

.card-links{ display: flex; flex-wrap: wrap; gap: 16px; margin-top: auto; padding-top: 6px; }
.card-links a{ color: var(--accent); font-weight: 600; text-decoration: none; }
.card-links a:hover{ text-decoration: underline; text-underline-offset: 3px; }

.show-more, .link-btn{
  background: none;
  border: none;
  color: var(--accent);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}
.show-more{ display: inline-flex; align-items: center; gap: 8px; margin-top: 18px; padding: 8px 0; min-height: 44px; }
.link-btn{ text-decoration: underline; padding: 0; min-height: 24px; }
.empty-note{ color: var(--muted); }
.load-error{ color: var(--muted); font-style: italic; }
.page-error{
  display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px;
  margin: 0 0 8px;
  padding: 12px 16px;
  border-radius: 12px;
  border: 1px solid var(--surface-border);
  background: var(--surface);
  color: var(--text-secondary);
}

/* ── Timeline ── */
.timeline{ list-style: none; margin: 0; padding: 0; position: relative; }
.timeline::before{
  content: '';
  position: absolute;
  left: 21px; top: 8px; bottom: 8px;
  width: 2px;
  background: var(--surface-border);
}
.timeline-item{
  position: relative;
  display: grid;
  grid-template-columns: 44px minmax(0, 1fr);
  gap: 18px;
  padding-bottom: 28px;
}
.timeline-marker{
  width: 44px; height: 44px;
  border-radius: 50%;
  background: var(--surface);
  border: 2px solid var(--accent);
  display: flex; align-items: center; justify-content: center;
  color: var(--accent);
  overflow: hidden;
  z-index: 1;
}
.timeline-marker img{ width: 100%; height: 100%; object-fit: contain; background: #fff; }
.timeline-body{
  background: var(--surface);
  border: 1px solid var(--surface-border);
  border-radius: 16px;
  padding: 18px 22px;
}
.timeline-body h3{ margin: 6px 0 2px; font-size: 1.15rem; color: var(--text-primary); }
.timeline-body .card-body{ margin-top: 8px; }

/* ── Skills & education ── */
.skill-groups{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 16px;
}
.skill-group{
  background: var(--surface);
  border: 1px solid var(--surface-border);
  border-radius: 16px;
  padding: 20px;
}
.skill-group h3{ margin: 0 0 10px; font-size: 1rem; color: var(--text-primary); }
.edu-list{ list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
.edu-card{
  display: flex; gap: 16px; align-items: center;
  background: var(--surface);
  border: 1px solid var(--surface-border);
  border-radius: 16px;
  padding: 16px 20px;
}
.edu-card h4{ margin: 0; font-size: 1.05rem; color: var(--text-primary); }
.edu-cert{ margin: 2px 0 4px; color: var(--text-secondary); }
.edu-logo{ width: 48px; height: 48px; border-radius: 10px; object-fit: contain; background: #fff; flex-shrink: 0; }
.edu-monogram{
  display: inline-flex; align-items: center; justify-content: center;
  background: var(--accent-soft); color: var(--accent); font-weight: 800;
}

/* ── Contact & footer ── */
.contact{ padding-bottom: 48px; }
.contact-card{
  text-align: center;
  background: var(--surface);
  border: 1px solid var(--surface-border);
  border-radius: 24px;
  padding: clamp(28px, 5vw, 56px);
  box-shadow: var(--shadow);
}
.contact-card .lead{ margin: 14px auto 0; }
.contact-actions{ display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; margin-top: 26px; }
.contact-actions .cta{ max-width: 100%; overflow-wrap: anywhere; text-align: center; }
.site-footer{
  text-align: center;
  padding: 24px 0 40px;
  color: var(--muted);
  font-size: .9rem;
}
.site-footer p{ margin: 4px 0; }
.owner-bar a{ color: var(--accent); }
.owner-bar .editor-login{
  display: inline-flex; align-items: center; gap: 6px;
  min-height: 24px;
  color: var(--muted);
  font-size: .8rem;
  text-decoration: none;
}
.owner-bar .editor-login:hover{ color: var(--accent); text-decoration: underline; }

.editor-note i{ color: var(--accent); margin-right: 4px; }

/* ── Editor controls (signed-in editor only; visitors never see these) ── */
.editor-tools{
  order: 6;
  align-self: center;
  display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
}
.ed-btn{
  display: inline-flex; align-items: center; gap: 6px;
  min-height: 36px;
  padding: 6px 14px;
  border-radius: 999px;
  border: 1px solid var(--accent);
  background: transparent;
  color: var(--accent);
  font: inherit;
  font-size: .85rem;
  font-weight: 600;
  line-height: 1.2;
  cursor: pointer;
  transition: background .2s ease, color .2s ease, border-color .2s ease;
}
.ed-btn:hover{ background: var(--accent-soft); }
.ed-btn.is-active{ background: var(--accent); border-color: var(--accent); color: var(--accent-contrast); }
.ed-btn.is-active:hover{ background: var(--accent-hover); border-color: var(--accent-hover); }

/* Round icon buttons: Edit (in the cards) and Move up / Move down (inside ReorderBar) */
.icon-btn, .reorder-bar :deep(.icon-btn){
  display: inline-flex; align-items: center; justify-content: center;
  flex-shrink: 0;
  width: 36px; height: 36px;
  padding: 0;
  border-radius: 50%;
  border: 1px solid var(--surface-border);
  background: var(--surface);
  color: var(--accent);
  font: inherit;
  font-size: .85rem;
  cursor: pointer;
  transition: background .2s ease, border-color .2s ease, opacity .2s ease;
}
.icon-btn:hover, .reorder-bar :deep(.icon-btn:hover){ border-color: var(--accent); background: var(--accent-soft); }
.reorder-bar :deep(.icon-btn:disabled){
  opacity: .4;
  cursor: not-allowed;
  border-color: var(--surface-border);
  background: var(--surface);
}

.editable{ position: relative; }
.edit-btn{ position: absolute; top: 12px; right: 12px; z-index: 2; }
/* Keep the date line clear of the Edit button */
.project-card.editable > .card-kicker,
.case-card.editable > .card-kicker,
.timeline-body.editable > .card-kicker{ padding-right: 44px; min-height: 24px; }
.edu-edit{ position: static; margin-left: auto; }
.edu-card.editable .edu-text{ flex: 1 1 auto; min-width: 0; }
/* Subtle until hover/focus on devices that can hover; always fully visible on touch */
@media (hover: hover){
  .edit-btn{ opacity: .85; }
  .editable:hover > .edit-btn,
  .editable:focus-within > .edit-btn,
  .edit-btn:focus-visible{ opacity: 1; }
}

/* Skill chips become buttons in editor mode */
.chips li.chip-editable{ padding: 0; background: none; }
.chip-btn{
  display: inline-flex; align-items: center; gap: 6px;
  min-height: 36px;
  padding: 4px 12px;
  border-radius: 999px;
  border: 1px dashed var(--accent);
  background: var(--accent-soft);
  color: var(--accent);
  font: inherit;
  cursor: pointer;
}
.chip-btn i{ font-size: .7rem; opacity: .75; }
.chip-btn:hover{ border-style: solid; }
.chip-btn:hover i{ opacity: 1; }

/* Reorder hint + live status (OrderPanel is a render function: inner elements need :deep) */
.order-panel :deep(.reorder-hint){
  display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
  margin: 0 0 12px;
  padding: 10px 14px;
  border-radius: 12px;
  border: 1px dashed var(--accent);
  background: var(--accent-soft);
  color: var(--text-primary);
  font-size: .9rem;
}
.order-panel :deep(.reorder-hint i){ color: var(--accent); }
.order-panel :deep(.order-status){ margin: 0; font-size: .88rem; color: var(--muted); }
.order-panel :deep(.order-status.is-saving),
.order-panel :deep(.order-status.is-saved),
.order-panel :deep(.order-status.is-error){ margin: 0 0 12px; }
.order-panel :deep(.order-status.is-saved){ color: var(--accent); font-weight: 600; }
.order-panel :deep(.order-status.is-error){ color: var(--danger-text); }

/* Per-item bar in reorder mode: drag handle, position, Move up / Move down */
.reorder-bar{
  display: flex; align-items: center; gap: 6px;
  padding-bottom: 10px;
  border-bottom: 1px dashed var(--surface-border);
}
.reorder-bar :deep(.drag-handle){
  display: inline-flex; align-items: center; justify-content: center;
  flex-shrink: 0;
  width: 36px; height: 36px;
  border-radius: 10px;
  background: var(--accent-soft);
  color: var(--accent);
  cursor: grab;
  touch-action: none;
  user-select: none;
  -webkit-user-select: none;
}
.reorder-bar :deep(.reorder-pos){
  margin-right: auto;
  font-size: .8rem;
  font-weight: 600;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.timeline-body .reorder-bar{ margin-bottom: 8px; }
.edu-list.reordering .edu-card{ flex-wrap: wrap; }
.edu-card .reorder-bar{ flex: 1 1 100%; }

/* While reordering: everything visible (no reveal hiding), no hover lift, themed drag states */
.reordering .reveal{ opacity: 1; transform: none; transition: none; }
.reordering .project-card:hover, .reordering .case-card:hover{ transform: none; }
.reordering .sortable-ghost, .reordering .reveal.sortable-ghost{ opacity: .5; }
.project-card.sortable-ghost,
.case-card.sortable-ghost,
.edu-card.sortable-ghost,
.sortable-ghost .timeline-body{
  border: 2px dashed var(--accent);
  background: var(--accent-soft);
  box-shadow: none;
}
.project-card.sortable-chosen,
.case-card.sortable-chosen,
.edu-card.sortable-chosen,
.sortable-chosen .timeline-body{
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-soft), var(--shadow);
}
.sortable-drag{ opacity: .95; }
.sortable-chosen :deep(.drag-handle){ cursor: grabbing; }

@media (prefers-reduced-motion: reduce){
  .ed-btn, .icon-btn, .reorder-bar :deep(.icon-btn){ transition: none; }
}

/* ── Loading skeletons ── */
.skeletons{ display: grid; gap: 16px; grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr)); }
/* SectionStatus is a render-function component: only its root gets the scope id,
   so its inner elements need :deep() */
.skeletons :deep(.skeleton-card){
  display: flex; flex-direction: column; gap: 10px;
  background: var(--surface);
  border: 1px solid var(--surface-border);
  border-radius: 18px;
  padding: 24px;
}
.skeletons :deep(.sk){ display: block; height: 12px; width: 100%; border-radius: 6px; background: var(--surface-border); }
.skeletons :deep(.sk-sm){ width: 30%; }
.skeletons :deep(.sk-md){ width: 70%; }
.skeletons :deep(.sk-lg){ height: 20px; width: 55%; }
@media (prefers-reduced-motion: no-preference){
  .skeletons :deep(.sk){ animation: shimmer 1.4s ease-in-out infinite; }
}
@keyframes shimmer{ 50%{ opacity: .45; } }

.waking-toast{
  position: fixed;
  left: 50%; bottom: 20px;
  transform: translateX(-50%);
  z-index: 50;
  max-width: calc(100% - 32px);
  display: flex; align-items: center; gap: 10px;
  padding: 12px 18px;
  border-radius: 14px;
  background: var(--text-primary);
  color: var(--bg-primary);
  font-size: .92rem;
  box-shadow: var(--shadow);
}
.toast-enter-active, .toast-leave-active{ transition: opacity .3s ease; }
.toast-enter-from, .toast-leave-to{ opacity: 0; }

/* ── Reveal on scroll (only when motion is allowed; see vReveal) ── */
.reveal{ opacity: 0; transform: translateY(14px); transition: opacity .55s ease, transform .55s ease; }
.reveal.is-visible{ opacity: 1; transform: none; }
@media print{
  .reveal{ opacity: 1 !important; transform: none !important; transition: none !important; }
  .waking-toast{ display: none; }
  .editor-tools, .edit-btn, .reorder-bar, .order-panel, .chip-btn i{ display: none !important; }
}

/* ── Responsive ── */
@media (max-width: 860px){
  .hero{ grid-template-columns: 1fr; min-height: 0; gap: 32px; padding-top: 24px; text-align: left; }
  .hero-visual{ order: -1; justify-content: flex-start; }
  .hero-photo, .monogram{ width: 150px; border-width: 4px; font-size: 3.2rem; }
  .hero-visual::before{ display: none; }
  .about-grid{ grid-template-columns: 1fr; }
  .section{ padding-top: 56px; }
}
@media (max-width: 520px){
  .hero-ctas .cta{ flex: 1 1 100%; justify-content: center; }
  .timeline::before{ left: 17px; }
  .timeline-item{ grid-template-columns: 36px minmax(0, 1fr); gap: 12px; }
  .timeline-marker{ width: 36px; height: 36px; font-size: .85rem; }
  .timeline-body{ padding: 16px; }
  .section-head .editor-tools{ flex-basis: 100%; }
}
</style>
