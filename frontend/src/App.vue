<template>
  <div class="app-shell">
    <SiteNavbar
      :user="currentUser"
      :current-view="currentView"
      :display-lang="displayLang"
      @navigate="navigateTo"
      @open-settings="openSettingsModal(false)"
      @open-commands="showCommandsModal = true"
      @logout="handleLogout"
    />

    <!-- Public Views -->
    <LandingPage
      v-if="!currentUser && currentView === 'landing'"
      @navigate="navigateTo"
    />

    <!-- Public Help (grounded FAQ) -->
    <main v-else-if="currentView === 'help'" class="main-container">
      <section id="help-view" class="home-view">
        <h1 class="home-welcome">Help</h1>
        <p class="home-sub">Everything CivicVoice can actually do.</p>
        <div class="my-recent-card">
          <ul class="help-list">
            <li><strong>Report a civic complaint</strong> — voice-guided or manual; confirm before submitting.</li>
            <li><strong>Categories</strong> — Garbage Collection, Blocked Drainage, Damaged Road, Broken Streetlight, Water Supply, Other.</li>
            <li><strong>Track</strong> — My Complaints / All Active Complaints / status / reference id.</li>
            <li><strong>Languages</strong> — English, Telugu, Hindi, Tenglish, Hinglish.</li>
            <li><strong>No documents required</strong> in this demo prototype.</li>
          </ul>
          <button type="button" class="btn-raise" @click="navigateTo('login')">Log in</button>
        </div>
      </section>
    </main>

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
            <h1 class="home-welcome">{{ t(displayLang, 'welcome') }} <span class="name-accent">{{ currentUser.name }}</span></h1>
            <p class="home-sub">
              {{ t(displayLang, 'homeSub') }}
            </p>
            <div class="voice-cmd-hints">
              <span>{{ t(displayLang, 'trySaying') }}</span>
              <span class="cmd-tag">"Raise complaint"</span>
              <span class="cmd-tag">"Status"</span>
              <span class="cmd-tag">"Settings"</span>
              <span class="cmd-tag">"Set Telugu"</span>
            </div>
          </div>

          <div class="home-hero-actions">
            <div class="global-mic-wrap" :class="{ listening: globalListening }">
              <div class="global-mic-halo" />
              <button
                type="button"
                class="global-mic-btn"
                :class="{ active: globalListening }"
                :title="globalListening ? 'Stop voice command' : 'Global Voice Command'"
                @click="toggleGlobalCommandMic"
              >
                <span class="mic-sheen" aria-hidden="true" />
                <svg v-if="!globalListening" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                  <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                  <line x1="12" y1="19" x2="12" y2="23" />
                  <line x1="8" y1="23" x2="16" y2="23" />
                </svg>
                <svg v-else width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                  <rect x="6" y="6" width="12" height="12" rx="2.5" />
                </svg>
              </button>
              <span class="global-mic-label">
                {{ globalListening ? t(displayLang, 'listening') : t(displayLang, 'voiceCommand') }}
              </span>
            </div>

            <button type="button" class="btn-commands" @click="showCommandsModal = true">
              {{ t(displayLang, 'commandsBtn') }}
            </button>

            <button type="button" class="btn-raise" @click="openRaiseModal('choose')">
            <button id="btn-raise-complaint" type="button" class="btn-raise" @click="openRaiseModal('choose')">
              {{ t(displayLang, 'raiseComplaint') }}
            </button>
          </div>
        </div>

        <div v-if="globalFeedback" class="global-cmd-toast">
          <span>{{ globalFeedback }}</span>
          <button type="button" class="toast-close" @click="globalFeedback = ''">×</button>
        </div>

        <!-- User's Complaint Stats -->
        <div class="stats-grid">
          <div class="stat-card accent-blue">
            <div class="stat-label">{{ t(displayLang, 'statTotal') }}</div>
            <div class="stat-value">{{ myStats.total }}</div>
          </div>
          <div class="stat-card accent-amber">
            <div class="stat-label">{{ t(displayLang, 'statActive') }}</div>
            <div class="stat-value primary">{{ myStats.active }}</div>
          </div>
          <div class="stat-card accent-emerald">
            <div class="stat-label">{{ t(displayLang, 'statResolved') }}</div>
            <div class="stat-value success">{{ myStats.resolved }}</div>
          </div>
        </div>

        <!-- User's Recent Complaints -->
        <div class="my-recent-card">
          <div class="recent-header">
            <div>
              <h2>{{ t(displayLang, 'recentTitle') }}</h2>
              <p>{{ t(displayLang, 'recentSub') }}</p>
            </div>
            <button type="button" class="btn-link" @click="navigateTo('my-complaints')">
              {{ t(displayLang, 'viewAll') }}
            </button>
          </div>

          <div v-if="loadingMyComplaints" class="recent-empty">
            {{ t(displayLang, 'loadingComplaints') }}
          </div>
          <div v-else-if="myComplaints.length === 0" class="recent-empty">
            {{ t(displayLang, 'noComplaints') }}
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
                {{ tStatus(displayLang, item.status) }}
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
        :display-lang="displayLang"
        :initial-lang="preferredLang"
        :speak-fn="handleSpeak"
      />
    </main>

    <!-- Integrated Multi-Language Voice & Manual Commands Directory Pop-up -->
    <div v-if="currentUser && showCommandsModal" class="cmd-backdrop" role="dialog" aria-modal="true" @click.self="showCommandsModal = false">
      <div class="cmd-modal">
        <div class="cmd-head">
          <div>
            <h2>{{ t(displayLang, 'commandsTitle') }}</h2>
            <p>{{ t(displayLang, 'commandsSub') }}</p>
          </div>
          <button type="button" class="btn-close-cmd" aria-label="Close commands" @click="showCommandsModal = false">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        <div class="cmd-sections">
          <!-- Section 1: Global Navigation & Settings (Clickable) -->
          <div class="cmd-section-title">
            {{ displayLang === 'te' ? '1. గ్లోబల్ యాక్షన్ కమాండ్స్ (క్లిక్ లేదా వాయిస్)' : '1. Global Actions (Speak or Click to Run)' }}
          </div>
          <div class="cmd-grid">
            <button
              v-for="cmd in COMMAND_LIBRARY"
              :key="cmd.action"
              type="button"
              class="cmd-card"
              @click="runManualCommand(cmd.action)"
            >
              <div class="cmd-card-title">{{ displayLang === 'te' ? cmd.teTitle : cmd.title }}</div>
              <div class="cmd-card-desc">{{ displayLang === 'te' ? cmd.teDescription : cmd.description }}</div>
              <div class="cmd-examples">
                <span v-for="ex in cmd.examples" :key="ex" class="cmd-ex">{{ ex }}</span>
              </div>
            </button>
          </div>

          <!-- Section 2: Voice Form & Tracking Filters (Reference) -->
          <div class="cmd-section-title">
            {{ displayLang === 'te' ? '2. ఫారమ్ & ట్రాకింగ్ వాయిస్ ఫిల్టర్లు' : '2. Voice Form & Dynamic Tracking Filters' }}
          </div>
          <div class="cmd-ref-grid">
            <div class="cmd-ref-card">
              <strong>{{ displayLang === 'te' ? 'ఓపెన్ / క్లోజ్డ్ ఫిల్టర్' : 'Open & Closed Filters' }}</strong>
              <span>EN: "Show open", "Show closed", "In progress"</span>
              <span>TE: "ఓపెన్ చూపించు", "పరిష్కరించబడినవి", "పురోగతిలో"</span>
            </div>
            <div class="cmd-ref-card">
              <strong>{{ displayLang === 'te' ? 'వర్గం ద్వారా ఫిల్టర్' : 'Category Voice Classification' }}</strong>
              <span>EN: "Garbage", "Drainage", "Road", "Streetlight", "Water"</span>
              <span>TE: "చెత్త", "డ్రైనేజీ", "రోడ్డు", "వీధి దీపం", "నీళ్లు"</span>
            </div>
            <div class="cmd-ref-card">
              <strong>{{ displayLang === 'te' ? 'టికెట్ ఐడీ & నిర్ధారణ' : 'Ticket Lookup & Voice Confirm' }}</strong>
              <span>EN: "0001", "Show all", "Yes" (submit), "Edit"</span>
              <span>TE: "0001", "అన్నీ చూపించు", "అవును", "కాదు"</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Voice-Guided Smart Form / Manual Form Modal -->
    <RaiseComplaintModal
      v-if="currentUser && showRaiseModal"
      :initial-mode="modalInitialMode"
      :initial-lang="preferredLang"
      :global-always-prefer="globalAlwaysPrefer"
      :speak-fn="handleSpeak"
      :stop-speak-fn="stopPlayback"
      @close="closeRaiseModal"
      @submitted="onComplaintSubmitted"
      @open-tracker="openTrackerFromModal"
      @save-global-lang="saveGlobalSettings"
    />

    <!-- Global Language & Voice Settings / Post-Registration Onboarding Modal -->
    <SettingsModal
      v-if="currentUser && showSettingsModal"
      :onboarding="onboardingSettings"
      :display-lang="displayLang"
      :always-prefer="globalAlwaysPrefer"
      :preferred-lang="preferredLang"
      :speak-fn="handleSpeak"
      :stop-speak-fn="stopPlayback"
      @close="showSettingsModal = false"
      @save="saveGlobalSettings"
    />

    <SiteFooter :user="currentUser" :display-lang="displayLang" @navigate="navigateTo" />
    <FloatingAssistant
      :language="preferredLang"
      :speak-fn="handleSpeak"
      :stop-speak-fn="stopPlayback"
      :navigate="navigateTo"
      :open-form="(opts) => openRaiseModal('voice')"
      :open-settings="() => openSettingsModal(false)"
      @navigate="navigateTo"
      @open-form="() => openRaiseModal('voice')"
      @open-settings="() => openSettingsModal(false)"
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
import SettingsModal from './components/SettingsModal.vue'
import { COMMAND_LIBRARY, matchVoiceCommand } from './voiceCommands'
import { t, tStatus } from './i18n'
import { matchVoiceCommand } from './voiceCommands'
import { t } from './i18n'
import FloatingAssistant from './components/FloatingAssistant.vue'
import { validateTarget } from './NavigationRegistry'
import { setRoute } from './WebsiteContext'

const PROTECTED_VIEWS = new Set(['home', 'my-complaints', 'all-complaints'])

const currentUser = ref(null)
const currentView = ref('landing')
const authNotice = ref('')
const showRaiseModal = ref(false)
const modalInitialMode = ref('choose')
const LANG_PREFS_KEY = 'civicvoice_lang_prefs'

function loadLangPrefs() {
  try {
    const raw = localStorage.getItem(LANG_PREFS_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      return {
        displayLang: parsed.displayLang === 'te' ? 'te' : 'en',
        alwaysPrefer: Boolean(parsed.alwaysPrefer),
        preferredLang: parsed.preferredLang === 'te' ? 'te' : 'en',
      }
    }
  } catch {
    // ignore
  }
  return { displayLang: 'en', alwaysPrefer: false, preferredLang: 'en' }
}

const initialPrefs = loadLangPrefs()
const showSettingsModal = ref(false)
const showCommandsModal = ref(false)
const onboardingSettings = ref(false)
const displayLang = ref(initialPrefs.displayLang)
const globalAlwaysPrefer = ref(initialPrefs.alwaysPrefer)
const preferredLang = ref(initialPrefs.preferredLang)

function openSettingsModal(isOnboarding = false) {
  onboardingSettings.value = Boolean(isOnboarding)
  showSettingsModal.value = true
}

function saveGlobalSettings({ displayLang: dLang, alwaysPrefer, preferredLang: vLang }) {
  if (dLang) displayLang.value = dLang === 'te' ? 'te' : 'en'
  globalAlwaysPrefer.value = Boolean(alwaysPrefer)
  preferredLang.value = vLang === 'te' ? 'te' : 'en'
  localStorage.setItem(
    LANG_PREFS_KEY,
    JSON.stringify({
      displayLang: displayLang.value,
      alwaysPrefer: globalAlwaysPrefer.value,
      preferredLang: preferredLang.value,
    }),
  )
  showSettingsModal.value = false
  onboardingSettings.value = false
}

const myComplaints = ref([])
const loadingMyComplaints = ref(false)
const trackerRef = ref(null)

const globalListening = ref(false)
const globalFeedback = ref('')
let globalRec = null
let activeAudio = null
let activeBlobUrl = null
let audioUnlocked = false

function unlockAudio() {
  if (audioUnlocked) return
  try {
    if (!activeAudio) {
      activeAudio = new Audio()
    }
    // Tiny silent WAV to unlock browser autoplay on user gesture
    activeAudio.src = 'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA'
    activeAudio.volume = 0
    const p = activeAudio.play()
    if (p && typeof p.then === 'function') {
      p.then(() => {
        activeAudio.pause()
        activeAudio.volume = 1
        audioUnlocked = true
      }).catch(() => {
        activeAudio.volume = 1
      })
    }
  } catch {
    // ignore
  }
}

function toggleGlobalCommandMic() {
  if (globalListening.value) {
    stopGlobalCommandMic()
    return
  }
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRec) {
    globalFeedback.value = 'Voice commands are not supported in this browser.'
    return
  }
  try {
    globalRec = new SpeechRec()
    globalRec.continuous = false
    globalRec.interimResults = false
    globalRec.lang = preferredLang.value === 'te' ? 'te-IN' : 'en-IN'
    globalRec.onresult = (e) => {
      const spoken = e.results?.[0]?.[0]?.transcript || ''
      globalListening.value = false
      executeGlobalVoiceCommand(spoken)
    }
    globalRec.onerror = () => {
      globalListening.value = false
    }
    globalRec.onend = () => {
      globalListening.value = false
    }
    globalRec.start()
    globalListening.value = true
  } catch {
    globalListening.value = false
  }
}

function stopGlobalCommandMic() {
  globalListening.value = false
  if (globalRec) {
    try {
      globalRec.stop()
    } catch {
      // ignore
    }
    globalRec = null
  }
}

function runManualCommand(action) {
  showCommandsModal.value = false
  runCommandAction(action)
}

function executeGlobalVoiceCommand(spoken) {
  const match = matchVoiceCommand(spoken)
  if (!match) {
    globalFeedback.value = `Heard "${spoken}" — try saying "Raise complaint", "Status", "Settings", or "Set Telugu".`
    return
  }
  runCommandAction(match.action)
}

function runCommandAction(action) {
  switch (action) {
    case 'open_settings':
      openSettingsModal(false)
      globalFeedback.value = displayLang.value === 'te' ? 'సెట్టింగ్స్ తెరుస్తోంది.' : 'Opening Settings.'
      handleSpeak({ text: displayLang.value === 'te' ? 'సెట్టింగ్స్ తెరుస్తోంది.' : 'Opening settings.', language: displayLang.value })
      break
    case 'set_lang_telugu':
      saveGlobalSettings({ displayLang: 'te', alwaysPrefer: true, preferredLang: 'te' })
      globalFeedback.value = 'వెబ్‌సైట్ మరియు వాయిస్ తెలుగులోకి మార్చబడింది.'
      handleSpeak({ text: 'వెబ్‌సైట్ మరియు వాయిస్ తెలుగులోకి మార్చబడింది.', language: 'te' })
      break
    case 'set_lang_english':
      saveGlobalSettings({ displayLang: 'en', alwaysPrefer: true, preferredLang: 'en' })
      globalFeedback.value = 'Website and voice switched to English.'
      handleSpeak({ text: 'Website and voice switched to English.', language: 'en' })
      break
    case 'raise_complaint':
      globalFeedback.value = displayLang.value === 'te' ? 'ఫిర్యాదు ఫారమ్ తెరుస్తోంది...' : 'Opening Voice Complaint...'
      openRaiseModal('voice')
      break
    case 'raise_manual':
      globalFeedback.value = displayLang.value === 'te' ? 'మాన్యువల్ ఫారమ్ తెరుస్తోంది...' : 'Opening Manual Form...'
      openRaiseModal('manual')
      break
    case 'my_complaints':
      navigateTo('my-complaints')
      globalFeedback.value = displayLang.value === 'te' ? 'మీ ఫిర్యాదులు చూపిస్తోంది.' : 'Showing your complaints.'
      handleSpeak({ text: displayLang.value === 'te' ? 'మీ ఫిర్యాదులు చూపిస్తోంది.' : 'Showing your complaints.', language: displayLang.value })
      break
    case 'all_complaints':
      navigateTo('all-complaints')
      globalFeedback.value = displayLang.value === 'te' ? 'అన్ని యాక్టివ్ ఫిర్యాదులు చూపిస్తోంది.' : 'Showing all active complaints.'
      handleSpeak({ text: displayLang.value === 'te' ? 'అన్ని యాక్టివ్ ఫిర్యాదులు చూపిస్తోంది.' : 'Showing all active complaints.', language: displayLang.value })
      break
    case 'filter_open':
      navigateTo('my-complaints')
      nextTick(() => trackerRef.value?.setStatusFilter?.('Open'))
      globalFeedback.value = displayLang.value === 'te' ? 'ఓపెన్ ఫిర్యాదులు చూపిస్తోంది.' : 'Showing open complaints.'
      break
    case 'filter_in_progress':
      navigateTo('my-complaints')
      nextTick(() => trackerRef.value?.setStatusFilter?.('In Progress'))
      globalFeedback.value = displayLang.value === 'te' ? 'పురోగతిలో ఉన్న ఫిర్యాదులు.' : 'Filtered to In Progress complaints.'
      break
    case 'filter_resolved':
      navigateTo('my-complaints')
      nextTick(() => trackerRef.value?.setStatusFilter?.('Resolved'))
      globalFeedback.value = displayLang.value === 'te' ? 'పరిష్కరించబడిన ఫిర్యాదులు.' : 'Filtered to Closed / Resolved complaints.'
      break
    case 'refresh_data':
      loadMyComplaints()
      trackerRef.value?.loadComplaints?.()
      globalFeedback.value = displayLang.value === 'te' ? 'ఫిర్యాదులు రిఫ్రెష్ చేయబడ్డాయి.' : 'Complaints refreshed.'
      break
    case 'go_home':
      navigateTo('home')
      globalFeedback.value = displayLang.value === 'te' ? 'హోమ్ పేజీ.' : 'Going to Home.'
      break
    case 'logout':
      handleLogout()
      break
  }
}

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
  // Registered-navigation guard: only known internal targets; never arbitrary URLs.
  const registered = validateTarget(view)
  if (registered) view = registered.view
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
  setRoute(view, PAGE_TITLES[view] || view, PAGE_TITLES[view] || view)
  if (view === 'home') {
    loadMyComplaints()
  }
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

const PAGE_TITLES = {
  landing: 'Landing', login: 'Login', register: 'Register', home: 'Home',
  'my-complaints': 'My Complaints', 'all-complaints': 'All Active Complaints', help: 'Help',
}

function onAuthenticated(user, isNewRegistration = false) {
  currentUser.value = user
  authNotice.value = ''
  currentView.value = 'home'
  loadMyComplaints()
  if (isNewRegistration) {
    openSettingsModal(true)
  }
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

async function handleLogout() {
  stopGlobalCommandMic()
  showCommandsModal.value = false
  showSettingsModal.value = false
  closeRaiseModal()
  await logoutUser()
  currentUser.value = null
  myComplaints.value = []
  currentView.value = 'landing'
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function openRaiseModal(mode = 'choose') {
  unlockAudio()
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
    try {
      activeAudio.pause()
      activeAudio.currentTime = 0
    } catch {
      // ignore
    }
  }
  if (activeBlobUrl) {
    URL.revokeObjectURL(activeBlobUrl)
    activeBlobUrl = null
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel()
  }
}

function fallbackSpeechSynthesis(text, language = 'en') {
  return new Promise((resolve) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text) {
      resolve()
      return
    }
    try {
      window.speechSynthesis.cancel()
      const utterance = new SpeechSynthesisUtterance(text)
      const langTag = language === 'te' ? 'te-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
      utterance.lang = langTag
      utterance.rate = 1.0

      const voices = window.speechSynthesis.getVoices?.() || []
      const match =
        voices.find((v) => v.lang?.toLowerCase() === langTag.toLowerCase()) ||
        voices.find((v) => v.lang?.toLowerCase().startsWith(langTag.slice(0, 2).toLowerCase()))
      if (match) {
        utterance.voice = match
      }

      let done = false
      const finish = () => {
        if (!done) {
          done = true
          clearTimeout(safetyTimer)
          resolve()
        }
      }
      // Guard against browsers that occasionally drop onend
      const safetyTimer = setTimeout(finish, Math.max(4000, text.length * 120))
      utterance.onend = finish
      utterance.onerror = finish
      window.speechSynthesis.speak(utterance)
    } catch {
      resolve()
    }
  })
}

function base64ToBlobUrl(b64) {
  const clean = b64.includes(',') ? b64.split(',')[1] : b64
  const binary = atob(clean)
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i)
  }
  const blob = new Blob([bytes], { type: 'audio/mpeg' })
  return URL.createObjectURL(blob)
}

function playBase64Audio(b64, text, language) {
  return new Promise((resolve) => {
    if (!activeAudio) {
      activeAudio = new Audio()
    }
    if (activeBlobUrl) {
      URL.revokeObjectURL(activeBlobUrl)
      activeBlobUrl = null
    }
    let url = ''
    try {
      url = base64ToBlobUrl(b64)
      activeBlobUrl = url
    } catch {
      fallbackSpeechSynthesis(text, language).then(resolve)
      return
    }

    activeAudio.volume = 1
    activeAudio.src = url
    let done = false
    const finish = () => {
      if (!done) {
        done = true
        resolve()
      }
    }
    activeAudio.onended = finish
    activeAudio.onerror = async () => {
      await fallbackSpeechSynthesis(text, language)
      finish()
    }
    activeAudio.play().catch(async () => {
      await fallbackSpeechSynthesis(text, language)
      finish()
    })
  })
}

async function handleSpeak({ text, language = 'en', audioBase64 = null }) {
  if (!text) return
  unlockAudio()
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
  } catch (err) {
    console.warn('TTS fetch failed, using browser fallback:', err)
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
  stopGlobalCommandMic()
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

.voice-cmd-hints {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.4rem;
  margin-top: 0.65rem;
  font-size: 0.76rem;
  color: var(--text-muted);
}

.cmd-tag {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  color: var(--text-secondary);
  padding: 0.14rem 0.55rem;
  border-radius: var(--radius-full);
  font-weight: 600;
}

.home-hero-actions {
  display: flex;
  align-items: center;
  gap: 1.15rem;
  flex-wrap: wrap;
}

.global-mic-wrap {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.35rem;
}

.global-mic-halo {
  position: absolute;
  top: -6px;
  width: 74px;
  height: 74px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(253, 224, 71, 0.62) 0%, rgba(245, 158, 11, 0.28) 48%, rgba(245, 158, 11, 0) 74%);
  pointer-events: none;
}

.global-mic-btn {
  position: relative;
  z-index: 2;
  width: 62px;
  height: 62px;
  border-radius: 50%;
  border: 2.5px solid #fef9c3;
  background: linear-gradient(145deg, #f59e0b 0%, #d97706 42%, #1e40af 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  overflow: hidden;
  box-shadow:
    0 10px 24px rgba(245, 158, 11, 0.4),
    0 0 22px rgba(253, 224, 71, 0.55);
}

.global-mic-btn:hover {
  transform: scale(1.06);
}

.global-mic-btn.active {
  background: linear-gradient(145deg, #ef4444 0%, #dc2626 100%);
  border-color: #fecaca;
  box-shadow: 0 0 0 6px rgba(220, 38, 38, 0.22);
}

.global-mic-label {
  font-size: 0.72rem;
  font-weight: 700;
  color: var(--text-secondary);
}

.global-cmd-toast {
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-hover);
  padding: 0.65rem 1rem;
  border-radius: 12px;
  font-size: 0.86rem;
  font-weight: 600;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.toast-close {
  background: none;
  border: none;
  font-size: 1.15rem;
  color: inherit;
  cursor: pointer;
}

.btn-commands {
  min-height: 50px;
  padding: 0.7rem 1.25rem;
  border-radius: 12px;
  border: 1.5px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: 0.92rem;
  font-weight: 600;
  cursor: pointer;
  box-shadow: var(--shadow-sm);
}

.btn-commands:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-soft);
}

/* Commands Directory Modal */
.cmd-backdrop {
  position: fixed;
  inset: 0;
  z-index: 115;
  background: rgba(15, 23, 42, 0.52);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
}

.cmd-modal {
  width: 100%;
  max-width: 820px;
  max-height: 86vh;
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-top: 4px solid var(--primary);
  border-radius: 20px;
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.cmd-head {
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-light);
  padding: 1rem 1.35rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}

.cmd-head h2 {
  font-size: 1.12rem;
  font-weight: 700;
}

.cmd-head p {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.btn-close-cmd {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  border: 1px solid var(--border-light);
  background: var(--bg-muted);
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.cmd-sections {
  padding: 1rem 1.35rem 1.35rem;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.cmd-section-title {
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--primary);
}

.cmd-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
  gap: 0.65rem;
}

.cmd-ref-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.65rem;
}

.cmd-ref-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 12px;
  padding: 0.8rem 0.9rem;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  font-size: 0.76rem;
  color: var(--text-secondary);
}

.cmd-ref-card strong {
  font-size: 0.85rem;
  color: var(--text-primary);
}

.cmd-card {
  text-align: left;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 14px;
  padding: 0.9rem 1rem;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  box-shadow: var(--shadow-sm);
}

.cmd-card:hover {
  border-color: var(--primary);
  background: var(--primary-soft);
  transform: translateY(-1px);
}

.cmd-card-title {
  font-size: 0.9rem;
  font-weight: 700;
  color: var(--text-primary);
}

.cmd-card-desc {
  font-size: 0.76rem;
  color: var(--text-secondary);
}

.cmd-examples {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
  margin-top: 0.25rem;
}

.cmd-ex {
  font-size: 0.7rem;
  font-weight: 600;
  background: var(--bg-muted);
  color: var(--primary);
  padding: 0.14rem 0.5rem;
  border-radius: var(--radius-full);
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
