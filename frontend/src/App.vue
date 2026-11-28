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
              Speak in Telugu, Hindi, English, or mixed speech to report a civic issue or check your ticket status.
            </p>
          </div>
          <button type="button" class="btn-raise" @click="openRaiseModal">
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
        @ask-status-voice="handleAskStatusShortcut"
      />
    </main>

    <!-- Big Shadowed Pop-up Modal for Raising a Complaint -->
    <RaiseComplaintModal
      v-if="currentUser && showRaiseModal"
      :stage="stage"
      v-model:selected-lang="selectedLang"
      :languages="LANGUAGES"
      :samples="SAMPLE_PROMPTS"
      :messages="messages"
      :draft="draft"
      :submitted-complaint="submittedComplaint"
      :notice-banner="noticeBanner"
      :is-listening="isListening"
      :is-processing="isProcessing"
      :live-transcript="liveTranscript"
      :voice-output-enabled="voiceOutputEnabled"
      @close="closeRaiseModal"
      @reset="handleReset"
      @toggle-voice="toggleVoiceOutput"
      @toggle-recording="toggleRecording"
      @submit-text="submitText"
      @replay="(m) => speakReply(m.text, m.language, m.audioBase64, true)"
      @open-tracker="openTrackerFromModal"
      @clear-notice="noticeBanner = ''"
    />

    <SiteFooter :user="currentUser" @navigate="navigateTo" />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import {
  fetchComplaints,
  fetchCurrentUser,
  fetchTtsAudio,
  getAuthToken,
  logoutUser,
  resetSession,
  sendTextChat,
  sendVoiceChat,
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

const LANGUAGES = [
  { code: 'auto', label: 'Auto-Detect' },
  { code: 'te', label: 'తెలుగు (Telugu)' },
  { code: 'hi', label: 'हिन्दी (Hindi)' },
  { code: 'en', label: 'English' },
]

const SAMPLE_PROMPTS = [
  {
    label: 'Telugu: చెత్త సమస్య',
    lang: 'te',
    text: 'మా కాలనీలో చెత్త నాలుగు రోజులుగా ఎవరూ తీయలేదు',
  },
  {
    label: 'Hindi: सड़क खराब है',
    lang: 'hi',
    text: 'हमारे रोड पर बहुत गड्ढे हैं चार दिन से',
  },
  {
    label: 'Tenglish: Streetlight',
    lang: 'auto',
    text: 'Ma street lo streetlight 3 days nundi panicheyadam ledu near Ring Road',
  },
  {
    label: 'English: Water Supply',
    lang: 'en',
    text: 'No water supply near MG Road since yesterday',
  },
  {
    label: 'Check Status: CIV-2026-0001',
    lang: 'en',
    text: 'What is the status of CIV-2026-0001',
  },
]

const WELCOME_BY_LANG = {
  en: 'Namaste! Tell me what civic problem you are facing (garbage, drainage, road, streetlight, or water supply) in Telugu, Hindi, English, or mixed speech. You can also ask for complaint status.',
  te: 'నమస్కారం! మీరు ఎదుర్కొంటున్న సమస్యను (చెత్త, డ్రైనేజీ, రోడ్డు, వీధి దీపం లేదా నీటి సరఫరా) తెలుగులో చెప్పండి. మీ ఫిర్యాదు స్థితిని కూడా అడగవచ్చు.',
  hi: 'नमस्ते! कृपया अपनी नागरिक समस्या (कचरा, नाली, सड़क, स्ट्रीट लाइट या पानी की सप्लाई) हिंदी में बताएं। आप अपनी शिकायत की स्थिति भी पूछ सकते हैं।',
}

function sessionStorageKeyForUser(user) {
  return user?.id ? `civicvoice_session_id_${user.id}` : 'civicvoice_session_id_guest'
}

function getOrCreateSessionId(user = null) {
  const key = sessionStorageKeyForUser(user)
  let id = sessionStorage.getItem(key)
  if (!id) {
    id = typeof crypto !== 'undefined' && crypto.randomUUID
      ? crypto.randomUUID()
      : 'sess-' + Date.now()
    sessionStorage.setItem(key, id)
  }
  return id
}

const currentUser = ref(null)
const currentView = ref('landing')
const authNotice = ref('')
const showRaiseModal = ref(false)

const myComplaints = ref([])
const loadingMyComplaints = ref(false)

const sessionId = ref(getOrCreateSessionId())
const selectedLang = ref('auto')
const voiceOutputEnabled = ref(true)

const stage = ref('START')
const draft = ref({
  category: null,
  department: null,
  location: null,
  duration: null,
  details: null,
})
const submittedComplaint = ref(null)
const noticeBanner = ref('')

const isListening = ref(false)
const isProcessing = ref(false)
const liveTranscript = ref('')

const messages = ref([
  {
    id: 1,
    role: 'bot',
    text: WELCOME_BY_LANG.en,
    language: 'en',
    audioBase64: null,
  },
])

const trackerRef = ref(null)

watch(selectedLang, (newLang) => {
  if (messages.value.length === 1 && messages.value[0].role === 'bot' && stage.value === 'START') {
    const langKey = newLang === 'te' || newLang === 'hi' ? newLang : 'en'
    messages.value[0] = {
      ...messages.value[0],
      text: WELCOME_BY_LANG[langKey],
      language: langKey,
      audioBase64: null,
    }
  }
})

let mediaRecorder = null
let audioChunks = []
let mediaStream = null
let speechRec = null
let capturedSpeech = ''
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

function resetLocalFormState(user = null, clearStoredSession = false) {
  stopPlayback()
  if (isListening.value) {
    stopRecording()
  }
  if (clearStoredSession) {
    sessionStorage.removeItem(sessionStorageKeyForUser(currentUser.value))
    sessionStorage.removeItem('civicvoice_session_id')
  }
  sessionId.value = getOrCreateSessionId(user)
  noticeBanner.value = ''
  submittedComplaint.value = null
  stage.value = 'START'
  draft.value = {
    category: null,
    department: null,
    location: null,
    duration: null,
    details: null,
  }
  const welcomeLang = selectedLang.value === 'te' || selectedLang.value === 'hi' ? selectedLang.value : 'en'
  messages.value = [
    {
      id: Date.now(),
      role: 'bot',
      text: WELCOME_BY_LANG[welcomeLang],
      language: welcomeLang,
      audioBase64: null,
    },
  ]
}

function onAuthenticated(user) {
  currentUser.value = user
  authNotice.value = ''
  resetLocalFormState(user)
  currentView.value = 'home'
  loadMyComplaints()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

async function handleLogout() {
  closeRaiseModal()
  resetLocalFormState(null, true)
  await logoutUser()
  currentUser.value = null
  myComplaints.value = []
  currentView.value = 'landing'
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function openRaiseModal() {
  showRaiseModal.value = true
}

function closeRaiseModal() {
  stopPlayback()
  if (isListening.value) {
    stopRecording()
  }
  showRaiseModal.value = false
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

function toggleVoiceOutput() {
  voiceOutputEnabled.value = !voiceOutputEnabled.value
  if (!voiceOutputEnabled.value) {
    stopPlayback()
  }
}

async function playBase64Audio(b64, text, targetLang) {
  const src = b64.startsWith('data:') ? b64 : `data:audio/mpeg;base64,${b64}`
  activeAudio = new Audio(src)
  await activeAudio.play().catch(() => {
    fallbackSpeechSynthesis(text, targetLang)
  })
}

async function speakReply(text, language = 'en', audioBase64 = null, forceLang = false) {
  if (!voiceOutputEnabled.value && !forceLang) return
  if (!text) return
  stopPlayback()

  const targetLang =
    selectedLang.value && selectedLang.value !== 'auto'
      ? selectedLang.value
      : (language || 'en')

  if (audioBase64 && (!selectedLang.value || selectedLang.value === 'auto' || selectedLang.value === language)) {
    try {
      await playBase64Audio(audioBase64, text, targetLang)
      return
    } catch {
      // fall through
    }
  }

  // Fetch neural edge-tts audio from backend (works for Telugu, Hindi, English)
  try {
    const tts = await fetchTtsAudio({ text, language: targetLang })
    if (tts?.audio_base64) {
      await playBase64Audio(tts.audio_base64, text, targetLang)
      return
    }
  } catch {
    // fall through to browser speechSynthesis
  }

  fallbackSpeechSynthesis(text, targetLang)
}

function fallbackSpeechSynthesis(text, language) {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return
  const utter = new SpeechSynthesisUtterance(text)
  if (language === 'te') utter.lang = 'te-IN'
  else if (language === 'hi') utter.lang = 'hi-IN'
  else utter.lang = 'en-IN'
  window.speechSynthesis.speak(utter)
}

function applyBackendResponse(data, fallbackUserText = '') {
  if (data.session_id) {
    sessionId.value = data.session_id
    sessionStorage.setItem(sessionStorageKeyForUser(currentUser.value), data.session_id)
  }

  const userTranscript = (data.transcript || fallbackUserText || '').trim()
  if (userTranscript) {
    messages.value.push({
      id: Date.now() + Math.random(),
      role: 'user',
      text: userTranscript,
      language: data.detected_language || selectedLang.value,
    })
  }

  if (data.bot_text) {
    messages.value.push({
      id: Date.now() + Math.random() + 1,
      role: 'bot',
      text: data.bot_text,
      language: data.detected_language || 'en',
      audioBase64: data.bot_audio_base64 || null,
    })
    speakReply(data.bot_text, data.detected_language, data.bot_audio_base64)
  }

  stage.value = data.stage || 'START'
  if (data.draft_complaint) {
    draft.value = { ...data.draft_complaint }
  }
  if (data.submitted_complaint) {
    submittedComplaint.value = data.submitted_complaint
    loadMyComplaints()
    trackerRef.value?.loadComplaints?.()
  }
  if (data.key_warning) {
    noticeBanner.value = data.key_warning
  }
}

async function submitText(text, langOverride = null) {
  const clean = (text || '').trim()
  if (!clean || isProcessing.value) return

  isProcessing.value = true
  noticeBanner.value = ''
  const langToUse = langOverride || selectedLang.value
  if (langOverride) {
    selectedLang.value = langOverride
  }

  try {
    const data = await sendTextChat({
      sessionId: sessionId.value,
      text: clean,
      language: langToUse,
    })
    applyBackendResponse(data, clean)
  } catch (err) {
    noticeBanner.value = err.message || 'Failed to reach backend service.'
  } finally {
    isProcessing.value = false
  }
}

function startBrowserSpeechPreview() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRec) return
  try {
    speechRec = new SpeechRec()
    speechRec.continuous = true
    speechRec.interimResults = true
    if (selectedLang.value === 'te') speechRec.lang = 'te-IN'
    else if (selectedLang.value === 'hi') speechRec.lang = 'hi-IN'
    else speechRec.lang = 'en-IN'

    let finalChunks = ''
    speechRec.onresult = (event) => {
      let interim = ''
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const res = event.results[i]
        if (res.isFinal) {
          finalChunks += res[0].transcript + ' '
        } else {
          interim += res[0].transcript
        }
      }
      capturedSpeech = (finalChunks + interim).trim()
      liveTranscript.value = capturedSpeech
    }
    speechRec.onerror = () => {}
    speechRec.start()
  } catch {
    speechRec = null
  }
}

function stopBrowserSpeechPreview() {
  if (speechRec) {
    try {
      speechRec.stop()
    } catch {
      // ignore
    }
    speechRec = null
  }
}

async function startRecording() {
  stopPlayback()
  noticeBanner.value = ''
  liveTranscript.value = ''
  capturedSpeech = ''
  audioChunks = []

  if (!navigator.mediaDevices?.getUserMedia) {
    noticeBanner.value = 'Microphone access is not supported in this browser. Please use text input.'
    return
  }

  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true })
    mediaRecorder = new MediaRecorder(mediaStream)
    mediaRecorder.ondataavailable = (event) => {
      if (event.data && event.data.size > 0) {
        audioChunks.push(event.data)
      }
    }
    mediaRecorder.onstop = handleRecordingStopped
    mediaRecorder.start()
    isListening.value = true
    startBrowserSpeechPreview()
  } catch {
    noticeBanner.value = 'Microphone permission denied. You can still type your complaint below.'
    cleanupMediaStream()
  }
}

function stopRecording() {
  isListening.value = false
  stopBrowserSpeechPreview()
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop()
  } else {
    cleanupMediaStream()
  }
}

function cleanupMediaStream() {
  if (mediaStream) {
    mediaStream.getTracks().forEach((track) => track.stop())
    mediaStream = null
  }
}

async function handleRecordingStopped() {
  cleanupMediaStream()
  const mimeType = mediaRecorder?.mimeType || 'audio/webm'
  const blob = new Blob(audioChunks, { type: mimeType })
  const fallbackTranscript = capturedSpeech.trim()

  if (blob.size === 0 && !fallbackTranscript) {
    return
  }

  isProcessing.value = true
  try {
    const data = await sendVoiceChat({
      sessionId: sessionId.value,
      language: selectedLang.value,
      audioBlob: blob,
    })

    if (!data.transcript && fallbackTranscript) {
      const textData = await sendTextChat({
        sessionId: sessionId.value,
        text: fallbackTranscript,
        language: selectedLang.value,
      })
      applyBackendResponse(textData, fallbackTranscript)
    } else {
      applyBackendResponse(data)
    }
  } catch (err) {
    if (fallbackTranscript) {
      await submitText(fallbackTranscript)
    } else {
      noticeBanner.value = err.message || 'Could not process voice recording.'
    }
  } finally {
    isProcessing.value = false
    liveTranscript.value = ''
  }
}

function toggleRecording() {
  if (isListening.value) {
    stopRecording()
  } else {
    startRecording()
  }
}

async function handleReset() {
  stopPlayback()
  if (isListening.value) {
    stopRecording()
  }
  noticeBanner.value = ''
  submittedComplaint.value = null
  stage.value = 'START'
  draft.value = {
    category: null,
    department: null,
    location: null,
    duration: null,
    details: null,
  }
  const welcomeLang = selectedLang.value === 'te' || selectedLang.value === 'hi' ? selectedLang.value : 'en'
  messages.value = [
    {
      id: Date.now(),
      role: 'bot',
      text: WELCOME_BY_LANG[welcomeLang],
      language: welcomeLang,
      audioBase64: null,
    },
  ]

  try {
    await resetSession(sessionId.value)
  } catch {
    // local state already reset
  }
}

function handleAskStatusShortcut() {
  showRaiseModal.value = true
  noticeBanner.value = 'Tap the microphone and say "status" or quote your reference ID (e.g. CIV-2026-0001).'
}

async function restoreAuthSession() {
  const token = getAuthToken()
  if (!token) return
  try {
    const data = await fetchCurrentUser()
    if (data.user) {
      currentUser.value = data.user
      sessionId.value = getOrCreateSessionId(data.user)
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
    resetLocalFormState(null, true)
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
  stopBrowserSpeechPreview()
  cleanupMediaStream()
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
