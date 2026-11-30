<template>
  <div class="cv-assistant">
    <!-- Floating launcher -->
    <button type="button" class="cv-fab" :class="{ open }" @click="toggle" aria-label="CivicVoice AI assistant">
      <span v-if="!open">💬</span><span v-else>×</span>
    </button>

    <!-- Panel -->
    <div v-if="open" class="cv-panel" role="dialog" aria-label="CivicVoice assistant">
      <header class="cv-head">
        <div class="cv-title">CivicVoice Assistant</div>
        <div class="cv-sub">{{ welcomeLine }}</div>
      </header>

      <div class="cv-messages" ref="msgBox">
        <AssistantMessage
          v-for="(m, i) in messages"
          :key="i"
          :role="m.role"
          :text="m.text"
          :sources="m.sources || []"
        />

        <!-- Welcome + Enable Voice (autoplay may be blocked) -->
        <div v-if="!voiceEnabled" class="cv-voice-gate">
          <p>Need a hand? I can answer questions, navigate, and help fill the complaint form by voice or text.</p>
          <button type="button" class="cv-enable-voice" @click="enableVoice">🔊 Enable Voice</button>
        </div>
      </div>

      <div v-if="showSettings" class="cv-settings">
        <VoiceSettings v-model:language="asstLang" v-model:speak="speakReplies" />
      </div>

      <div class="cv-input-row">
        <input
          v-model="draft"
          class="cv-input"
          type="text"
          placeholder="Ask me anything…"
          @keyup.enter="send(draft)"
        />
        <button type="button" class="cv-send" @click="send(draft)">Send</button>
        <button type="button" class="cv-gear" title="Voice settings" @click="showSettings = !showSettings">⚙</button>
      </div>

      <VoiceControls
        :language="asstLang"
        @transcript="onVoiceTranscript"
        @repeat="repeatLast"
        @stop="stopSpeaking"
      />

      <p class="cv-disclaimer">Answers are grounded in CivicVoice info. I never submit anything without your confirmation.</p>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onMounted, onUnmounted, ref } from 'vue'
import { assistantMessage, assistantSpeak, fetchTtsAudio } from '../api'
import { contextSnapshot, setConversationState, websiteContext } from '../WebsiteContext'
import { highlightElement, validateTarget } from '../NavigationRegistry'
import { COMPLAINT_FORM_ID } from '../FormAssistant'
import AssistantMessage from './AssistantMessage.vue'
import VoiceControls from './VoiceControls.vue'
import VoiceSettings from './VoiceSettings.vue'

const props = defineProps({
  language: { type: String, default: 'en' },
  speakFn: { type: Function, default: null },     // existing app TTS (handleSpeak)
  stopSpeakFn: { type: Function, default: null },
  navigate: { type: Function, default: null },    // (viewName) => void  (registered-only)
  openForm: { type: Function, default: null },    // open complaint form
  openSettings: { type: Function, default: null },
})
const emit = defineEmits(['navigate', 'open-form', 'open-settings', 'fill-field', 'enable-voice'])

const open = ref(false)
const draft = ref('')
const messages = ref([])
const asstLang = ref(props.language === 'te' ? 'te' : 'en')
const speakReplies = ref(true)
const voiceEnabled = ref(false)
const showSettings = ref(false)
const msgBox = ref(null)
let lastBotText = ''
let activeAudio = null

const WELCOME =
  "Hi! I'm your CivicVoice assistant. I can explain what this app does, help you submit a civic complaint " +
  '(garbage, blocked drainage, damaged road, broken streetlight, water supply, or other), navigate you to ' +
  'pages, check complaint status, and help fill forms. Ask anything, or say "open complaint registration".'

const welcomeLine = ref('How can I help you today?')

function toggle() { open.value = !open.value }

async function enableVoice() {
  // User gesture → unlock browser autoplay, then speak welcome.
  voiceEnabled.value = true
  emit('enable-voice')
  try {
    activeAudio = new Audio()
    activeAudio.volume = 0
    await activeAudio.play().catch(() => {})
    activeAudio.pause()
  } catch { /* noop */ }
  await speak(WELCOME)
}

function push(role, text, sources) {
  messages.value.push({ role, text, sources })
  nextTick(() => { if (msgBox.value) msgBox.value.scrollTop = msgBox.value.scrollHeight })
}

async function speak(text) {
  if (!speakReplies.value || !text) return
  // Primary: backend natural voice (LLM/Gemini TTS -> edge-tts) in the user's language.
  try {
    const tts = await assistantSpeak({ text, language: asstLang.value }).catch(() => null)
      || await fetchTtsAudio({ text, language: asstLang.value }).catch(() => null)
    if (tts && tts.audio_base64) { await playBase64(tts.audio_base64); return }
  } catch { /* fall back */ }
  // App-level speaker (existing handleSpeak)
  try {
    if (props.speakFn) { await props.speakFn({ text, language: asstLang.value }); return }
  } catch { /* fall back */ }
  // Browser speech synthesis last resort
  try {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel()
      const u = new SpeechSynthesisUtterance(text)
      u.lang = asstLang.value === 'te' ? 'te-IN' : (asstLang.value === 'hi' ? 'hi-IN' : 'en-IN')
      window.speechSynthesis.speak(u)
    }
  } catch { /* noop */ }
}

let speakAudio = null
let speakUrl = null
function playBase64(b64) {
  return new Promise((resolve) => {
    try {
      const clean = b64.includes(',') ? b64.split(',')[1] : b64
      const binary = atob(clean)
      const bytes = new Uint8Array(binary.length)
      for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
      if (speakUrl) { URL.revokeObjectURL(speakUrl); speakUrl = null }
      speakUrl = URL.createObjectURL(new Blob([bytes]))  // no forced mime; browser sniffs
      if (!speakAudio) speakAudio = new Audio()
      speakAudio.volume = 1
      speakAudio.src = speakUrl
      speakAudio.onended = () => resolve()
      speakAudio.onerror = () => resolve()
      speakAudio.play().catch(() => resolve())
    } catch { resolve() }
  })
}

function repeatLast() { if (lastBotText) speak(lastBotText) }
function stopSpeaking() {
  try { if (speakAudio) { speakAudio.pause(); speakAudio.currentTime = 0 } } catch { /* noop */ }
  try { if (props.stopSpeakFn) props.stopSpeakFn() } catch { /* noop */ }
  try { if (typeof window !== 'undefined') window.speechSynthesis.cancel() } catch { /* noop */ }
}

function onVoiceTranscript(text) { if (text) send(text) }

async function send(text) {
  const msg = (text || '').trim()
  if (!msg) return
  draft.value = ''
  push('user', msg)
  setConversationState('thinking')
  try {
    const res = await assistantMessage({
      message: msg,
      language: asstLang.value,
      context: { ...contextSnapshot(), route: websiteContext.route, page: websiteContext.page },
    })
    const bot = res.response || "Sorry, I didn't understand."
    push('bot', bot, res.sources || [])
    lastBotText = bot
    await applyAction(res.action || {}, res)
    await speak(bot)
  } catch (e) {
    push('bot', 'Sorry, I had trouble reaching the assistant. Please try again.')
  } finally {
    setConversationState('idle')
  }
}

async function applyAction(action, full) {
  const type = (action.type || 'NONE').toUpperCase()

  // Language switching
  if (full && full.target_language) {
    asstLang.value = full.target_language
  }

  if (type === 'NAVIGATE' || type === 'OPEN_FORM') {
    const tgt = validateTarget(action.target)   // registered-only; never arbitrary URL
    if (!tgt) { push('bot', 'I can only open known pages.'); return }

    // OPEN_FORM for the complaint form
    if (action.target === 'complaint-registration' || tgt.opens === 'RaiseComplaintModal') {
      emit('open-form', { form: action.form || COMPLAINT_FORM_ID })
      if (props.openForm) props.openForm({ form: action.form || COMPLAINT_FORM_ID })
    }
    if (tgt.opens === 'SettingsModal') {
      emit('open-settings')
      if (props.openSettings) props.openSettings()
    }
    if (type === 'NAVIGATE' || tgt.view !== websiteContext.route) {
      emit('navigate', tgt.view === 'complaint-registration' ? 'home' : tgt.view)
      if (props.navigate) props.navigate(tgt.view === 'complaint-registration' ? 'home' : tgt.view)
    }
    // highlight destination
    highlightElement(tgt.elementId || 'app')

    // Feature D: populate form fields via stable ids (never auto-submits)
    const values = (full && (full.field_values || full.extracted)) || {}
    if (Object.keys(values).length) {
      await nextTick()
      const order = ['category', 'issue', 'issueText', 'location', 'duration', 'details']
      for (const key of order) {
        if (values[key]) {
          window.dispatchEvent(new CustomEvent('cv-assistant-fill-field', {
            detail: { field: key === 'issueText' ? 'issue' : key, value: values[key] },
          }))
        }
      }
    }
    return
  }

  if (type === 'FILL_FIELD' && action.field) {
    emit('fill-field', { field: action.field, value: action.value })
    window.dispatchEvent(new CustomEvent('cv-assistant-fill-field', {
      detail: { field: action.field, value: action.value },
    }))
  }

  if (type === 'HIGHLIGHT' && action.target) {
    const tgt = validateTarget(action.target)
    highlightElement(tgt ? (tgt.elementId || 'app') : action.target)
  }
}

onMounted(() => {
  // Friendly automatic welcome (visual only; spoken welcome after Enable Voice).
  push('bot', WELCOME)
  lastBotText = WELCOME
  welcomeLine.value = 'How can I help you today?'
})
onUnmounted(stopSpeaking)
</script>

<style scoped>
.cv-assistant { position: fixed; right: 18px; bottom: 18px; z-index: 9999; font-family: inherit; }
.cv-fab { width: 56px; height: 56px; border-radius: 50%; border: none; background: var(--primary, #2563eb); color: #fff; font-size: 1.4rem; cursor: pointer; box-shadow: 0 10px 24px rgba(37,99,235,.4); }
.cv-fab.open { background: #475569; }
.cv-panel { position: absolute; right: 0; bottom: 68px; width: 340px; max-width: 92vw; max-height: 70vh; display: flex; flex-direction: column; background: #fff; border: 1px solid var(--border-light, #e2e8f0); border-radius: 16px; box-shadow: 0 18px 40px rgba(0,0,0,.18); overflow: hidden; }
.cv-head { padding: 0.75rem 0.9rem; background: linear-gradient(135deg,#2563eb,#7c3aed); color: #fff; }
.cv-title { font-weight: 700; font-size: 0.95rem; }
.cv-sub { font-size: 0.72rem; opacity: .9; }
.cv-messages { flex: 1; overflow-y: auto; padding: 0.7rem; min-height: 140px; }
.cv-voice-gate { margin-top: 0.5rem; padding: 0.6rem; background: #f1f5f9; border-radius: 12px; font-size: 0.78rem; }
.cv-enable-voice { margin-top: 0.45rem; width: 100%; padding: 0.5rem; border: none; border-radius: 10px; background: var(--primary,#2563eb); color: #fff; font-weight: 600; cursor: pointer; }
.cv-settings { border-top: 1px solid var(--border-light,#e2e8f0); padding: 0 0.7rem; }
.cv-input-row { display: flex; gap: 0.35rem; padding: 0.55rem 0.6rem; border-top: 1px solid var(--border-light,#e2e8f0); }
.cv-input { flex: 1; padding: 0.45rem 0.55rem; border: 1px solid var(--border-light,#e2e8f0); border-radius: 10px; font-size: 0.85rem; }
.cv-send { border: none; background: var(--primary,#2563eb); color: #fff; border-radius: 10px; padding: 0 0.7rem; cursor: pointer; }
.cv-gear { border: 1px solid var(--border-light,#e2e8f0); background: #fff; border-radius: 10px; cursor: pointer; }
.cv-disclaimer { font-size: 0.66rem; color: var(--text-muted,#64748b); padding: 0 0.7rem 0.5rem; margin: 0; }
</style>

<style>
.cv-assistant-highlight { outline: 3px solid #f59e0b !important; outline-offset: 3px; border-radius: 8px; transition: outline .2s; }
</style>
