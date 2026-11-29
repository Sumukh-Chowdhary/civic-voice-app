<template>
  <div class="app-shell">
    <SiteNavbar
      :user="currentUser"
      :current-view="currentView"
      @navigate="navigateTo"
      @logout="handleLogout"
    />

    <!-- Public Views -->
    <LandingPage
      v-if="!currentUser && currentView === 'landing'"
      @navigate="navigateTo"
    />

    <AuthPage
      v-else-if="!currentUser"
      :mode="currentView === 'register' ? 'register' : 'login'"
      :notice="authNotice"
      @navigate="navigateTo"
      @authenticated="onAuthenticated"
    />

    <!-- Authenticated Citizen Workspace -->
    <main v-else class="main-container">
      <!-- Home: Welcome + User's Complaints + Raise Complaint Button -->
      <section v-if="currentView === 'home'" class="home-view">
        <div class="home-hero-card">
          <div class="home-hero-copy">
            <h1 class="home-welcome">Welcome, <span class="name-accent">{{ currentUser.name }}</span></h1>
            <p class="home-sub">
              Speak in Telugu or English to raise a civic complaint, or fill out the form manually.
            </p>
          </div>
          <button type="button" class="btn-raise" @click="openRaiseModal('choose')">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
              <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
              <line x1="12" y1="19" x2="12" y2="23" />
              <line x1="8" y1="23" x2="16" y2="23" />
            </svg>
            Raise Complaint
          </button>
        </div>

        <!-- User's Complaint Stats -->
        <div class="stats-grid">
          <div class="stat-card accent-blue">
            <div class="stat-label">My Total Complaints</div>
            <div class="stat-value">{{ myStats.total }}</div>
          </div>
          <div class="stat-card accent-amber">
            <div class="stat-label">Active / In Progress</div>
            <div class="stat-value primary">{{ myStats.active }}</div>
          </div>
          <div class="stat-card accent-emerald">
            <div class="stat-label">Resolved</div>
            <div class="stat-value success">{{ myStats.resolved }}</div>
          </div>
        </div>

        <!-- User's Recent Complaints -->
        <div class="my-recent-card">
          <div class="recent-header">
            <div>
              <h2>My Recent Complaints</h2>
              <p>Track the status of issues you have reported.</p>
            </div>
            <button type="button" class="btn-link" @click="navigateTo('my-complaints')">
              View all →
            </button>
          </div>

          <div v-if="loadingMyComplaints" class="recent-empty">
            Loading your complaints...
          </div>
          <div v-else-if="myComplaints.length === 0" class="recent-empty">
            You haven't raised any complaints yet. Click <strong>Raise Complaint</strong> above to get started.
          </div>
          <div v-else class="recent-list">
            <article v-for="item in myComplaints.slice(0, 5)" :key="item.reference_id" class="recent-row">
              <div class="row-main">
                <div class="row-top">
                  <span class="ref-badge">{{ item.reference_id }}</span>
                  <span class="cat-title">{{ item.category }}</span>
                </div>
                <div class="row-meta">
                  <span>{{ item.department }}</span>
                  <span class="dot-sep">·</span>
                  <span>{{ item.location || 'Location pending' }}</span>
                  <span v-if="item.duration" class="dot-sep">·</span>
                  <span v-if="item.duration">{{ item.duration }}</span>
                </div>
              </div>
              <span class="status-pill" :class="statusClass(item.status)">
                {{ item.status }}
              </span>
            </article>
          </div>
        </div>
      </section>

      <!-- My Complaints or All Active Complaints -->
      <ComplaintsTracker
        v-if="currentView === 'my-complaints' || currentView === 'all-complaints'"
        ref="trackerRef"
        :scope="currentView === 'my-complaints' ? 'mine' : 'active'"
        :initial-lang="preferredLang"
        :speak-fn="handleSpeak"
      />
    </main>

    <!-- Voice-Guided Smart Form / Manual Form Modal -->
    <RaiseComplaintModal
      v-if="currentUser && showRaiseModal"
      :initial-mode="modalInitialMode"
      :initial-lang="preferredLang"
      :speak-fn="handleSpeak"
      :stop-speak-fn="stopPlayback"
      @close="closeRaiseModal"
      @submitted="onComplaintSubmitted"
      @open-tracker="openTrackerFromModal"
    />

    <SiteFooter :user="currentUser" @navigate="navigateTo" />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import {
  fetchComplaints,
  fetchCurrentUser,
  fetchTtsAudio,
  getAuthToken,
  logoutUser,
  setAuthToken,
  setUnauthorizedHandler,
} from './api'
import SiteNavbar from './components/SiteNavbar.vue'
import SiteFooter from './components/SiteFooter.vue'
import LandingPage from './components/LandingPage.vue'
import AuthPage from './components/AuthPage.vue'
import ComplaintsTracker from './components/ComplaintsTracker.vue'
import RaiseComplaintModal from './components/RaiseComplaintModal.vue'

const PROTECTED_VIEWS = new Set(['home', 'my-complaints', 'all-complaints'])

const currentUser = ref(null)
const currentView = ref('landing')
const authNotice = ref('')
const showRaiseModal = ref(false)
const modalInitialMode = ref('choose')
const preferredLang = ref('en')

const myComplaints = ref([])
const loadingMyComplaints = ref(false)
const trackerRef = ref(null)

let activeAudio = null

const myStats = computed(() => {
  const total = myComplaints.value.length
  const resolved = myComplaints.value.filter((c) => c.status === 'Resolved').length
  return { total, resolved, active: total - resolved }
})

function statusClass(status) {
  if (status === 'Resolved') return 's-resolved'
  if (status === 'In Progress') return 's-progress'
  if (status === 'Assigned') return 's-assigned'
  return 's-submitted'
}

async function loadMyComplaints() {
  if (!currentUser.value) return
  loadingMyComplaints.value = true
  try {
    const data = await fetchComplaints('mine')
    myComplaints.value = data.complaints || []
  } catch {
    myComplaints.value = []
  } finally {
    loadingMyComplaints.value = false
  }
}

function navigateTo(view) {
  if (PROTECTED_VIEWS.has(view) && !currentUser.value) {
    authNotice.value = 'Please log in or register to access CivicVoice.'
    currentView.value = 'login'
    window.scrollTo({ top: 0, behavior: 'smooth' })
    return
  }
  if ((view === 'login' || view === 'register') && currentUser.value) {
    currentView.value = 'home'
    return
  }
  if (view !== 'login' && view !== 'register') {
    authNotice.value = ''
  }
  currentView.value = view
  if (view === 'home') {
    loadMyComplaints()
  }
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function onAuthenticated(user) {
  currentUser.value = user
  authNotice.value = ''
  currentView.value = 'home'
  loadMyComplaints()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

async function handleLogout() {
  closeRaiseModal()
  await logoutUser()
  currentUser.value = null
  myComplaints.value = []
  currentView.value = 'landing'
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function openRaiseModal(mode = 'choose') {
  modalInitialMode.value = mode
  showRaiseModal.value = true
}

function closeRaiseModal() {
  stopPlayback()
  showRaiseModal.value = false
}

function onComplaintSubmitted() {
  loadMyComplaints()
  trackerRef.value?.loadComplaints?.()
}

function openTrackerFromModal() {
  closeRaiseModal()
  navigateTo('my-complaints')
  nextTick(() => {
    trackerRef.value?.loadComplaints?.()
  })
}

function stopPlayback() {
  if (activeAudio) {
    activeAudio.pause()
    activeAudio = null
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel()
  }
}

function fallbackSpeechSynthesis(text, language) {
  return new Promise((resolve) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      resolve()
      return
    }
    const utter = new SpeechSynthesisUtterance(text)
    const targetCode = language === 'te' ? 'te-IN' : 'en-IN'
    utter.lang = targetCode
    const voices = window.speechSynthesis.getVoices?.() || []
    const match = voices.find((v) => v.lang?.toLowerCase().startsWith(language === 'te' ? 'te' : 'en-in'))
      || voices.find((v) => v.lang?.toLowerCase().startsWith(language === 'te' ? 'te' : 'en'))
    if (match) utter.voice = match

    let done = false
    const finish = () => {
      if (!done) {
        done = true
        resolve()
      }
    }
    utter.onend = finish
    utter.onerror = finish
    // Safety fallback if browser speechSynthesis hangs
    setTimeout(finish, Math.min(12000, Math.max(2500, text.length * 90)))
    window.speechSynthesis.speak(utter)
  })
}

function playBase64Audio(b64, text, language) {
  return new Promise((resolve) => {
    const src = b64.startsWith('data:') ? b64 : `data:audio/mpeg;base64,${b64}`
    const audio = new Audio(src)
    activeAudio = audio
    let done = false
    const finish = () => {
      if (!done) {
        done = true
        if (activeAudio === audio) activeAudio = null
        resolve()
      }
    }
    audio.onended = finish
    audio.onerror = async () => {
      await fallbackSpeechSynthesis(text, language)
      finish()
    }
    audio.play().catch(async () => {
      await fallbackSpeechSynthesis(text, language)
      finish()
    })
  })
}

async function handleSpeak({ text, language = 'en', audioBase64 = null }) {
  if (!text) return
  stopPlayback()
  const lang = language === 'te' ? 'te' : 'en'
  preferredLang.value = lang

  if (audioBase64) {
    await playBase64Audio(audioBase64, text, lang)
    return
  }

  try {
    const tts = await fetchTtsAudio({ text, language: lang })
    if (tts?.audio_base64) {
      await playBase64Audio(tts.audio_base64, text, lang)
      return
    }
  } catch {
    // fall through
  }

  await fallbackSpeechSynthesis(text, lang)
}

async function restoreAuthSession() {
  const token = getAuthToken()
  if (!token) return
  try {
    const data = await fetchCurrentUser()
    if (data.user) {
      currentUser.value = data.user
      currentView.value = 'home'
      loadMyComplaints()
    }
  } catch {
    setAuthToken('')
    currentUser.value = null
  }
}

onMounted(async () => {
  setUnauthorizedHandler(() => {
    setAuthToken('')
    currentUser.value = null
    showRaiseModal.value = false
    if (PROTECTED_VIEWS.has(currentView.value)) {
      authNotice.value = 'Your session expired. Please log in again.'
      currentView.value = 'login'
    }
  })
  await restoreAuthSession()
})

onUnmounted(() => {
  stopPlayback()
})
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg-page);
}

.main-container {
  max-width: 1200px;
  width: 100%;
  margin: 0 auto;
  padding: 1.5rem 1.25rem 2.5rem;
  flex: 1;
}

.home-view {
  display: flex;
  flex-direction: column;
  gap: 1.35rem;
}

.home-hero-card {
  background: linear-gradient(135deg, #ffffff 0%, #f5f8ff 65%, #f5f3ff 100%);
  border: 1px solid var(--border-light);
  border-top: 4px solid transparent;
  border-image: linear-gradient(90deg, #2563eb, #7c3aed, #f59e0b) 1;
  border-radius: 18px;
  padding: 1.65rem 1.75rem;
  box-shadow: var(--shadow-md);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1.25rem;
}

.home-welcome {
  font-size: 1.65rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  margin-bottom: 0.25rem;
}

.name-accent {
  color: var(--primary);
}

.home-sub {
  font-size: 0.92rem;
  color: var(--text-secondary);
  max-width: 580px;
}

.btn-raise {
  min-height: 50px;
  padding: 0.75rem 1.55rem;
  border-radius: 12px;
  border: none;
  background: var(--primary);
  color: #ffffff;
  font-size: 0.96rem;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  cursor: pointer;
  box-shadow: var(--btn-bevel);
}

.btn-raise:hover {
  background: var(--primary-hover);
  transform: translateY(-1px);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1rem;
}

@media (max-width: 640px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
}

.stat-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-top: 3px solid var(--primary);
  border-radius: 14px;
  padding: 1.15rem 1.25rem;
  box-shadow: var(--shadow-sm);
}

.stat-card.accent-blue { border-top-color: var(--primary); }
.stat-card.accent-amber { border-top-color: var(--gold); }
.stat-card.accent-emerald { border-top-color: var(--success); }

.stat-label {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--text-muted);
  margin-bottom: 0.25rem;
}

.stat-value {
  font-size: 1.75rem;
  font-weight: 700;
  color: var(--text-primary);
}

.stat-value.primary { color: #d97706; }
.stat-value.success { color: var(--success); }

.my-recent-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 16px;
  padding: 1.35rem 1.5rem;
  box-shadow: var(--shadow-sm);
}

.recent-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1rem;
}

.recent-header h2 {
  font-size: 1.08rem;
  font-weight: 700;
  color: var(--text-primary);
}

.recent-header p {
  font-size: 0.84rem;
  color: var(--text-muted);
}

.btn-link {
  background: none;
  border: none;
  color: var(--primary);
  font-size: 0.86rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.recent-empty {
  padding: 2rem 1rem;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.9rem;
  background: var(--bg-page);
  border: 1px dashed var(--border-medium);
  border-radius: 12px;
}

.recent-list {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.recent-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 0.85rem 1rem;
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 12px;
}

.row-top {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  margin-bottom: 0.2rem;
}

.ref-badge {
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--text-primary);
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  padding: 0.15rem 0.5rem;
  border-radius: 6px;
}

.cat-title {
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--text-primary);
}

.row-meta {
  font-size: 0.8rem;
  color: var(--text-muted);
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
}

.status-pill {
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0.25rem 0.7rem;
  border-radius: var(--radius-full);
  white-space: nowrap;
}

.s-submitted { background: var(--primary-soft); color: var(--primary); }
.s-assigned { background: #f3e8ff; color: #7e22ce; }
.s-progress { background: var(--warning-soft); color: var(--warning); }
.s-resolved { background: var(--success-soft); color: var(--success); }
</style>
