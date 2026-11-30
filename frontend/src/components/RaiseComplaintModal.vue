<template>
  <div class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="raise-modal-title" @click.self="$emit('close')">
    <div class="modal-shell" :class="mode === 'choose' ? 'is-compact' : 'is-expanded'">
      <!-- Modal Header -->
      <header class="modal-header">
        <div class="header-left">
          <div class="title-row">
            <h2 id="raise-modal-title" class="modal-title">Raise a Civic Complaint</h2>
            <span v-if="mode === 'voice'" class="mode-badge voice">Hands-Free Voice</span>
            <span v-else-if="mode === 'manual'" class="mode-badge manual">Manual Form</span>
          </div>
          <p v-if="mode === 'voice'" class="modal-sub">
            Prompt reads aloud → mic starts immediately → pauses 1.8s after speaking to auto-fill &amp; advance.
          </p>
          <p v-else-if="mode === 'manual'" class="modal-sub">
            Fill in the details below and review before submitting.
          </p>
        </div>

        <div class="modal-header-actions">
          <template v-if="mode === 'manual' || (mode === 'voice' && !globalAlwaysPrefer)">
            <div class="lang-pills" role="group" aria-label="Language">
              <button
                type="button"
                class="lang-pill"
                :class="{ active: selectedLang === 'en' }"
                @click="setLang('en')"
              >
                English
              </button>
              <button
                type="button"
                class="lang-pill"
                :class="{ active: selectedLang === 'te' }"
                @click="setLang('te')"
              >
                తెలుగు (Telugu)
              </button>
            </div>
          </template>

          <template v-if="mode !== 'choose' && mode !== 'choose-lang'">
            <button
              v-if="mode === 'voice'"
              type="button"
              class="btn-switch"
              @click="switchMode('manual')"
            >
              Fill Manually
            </button>
            <button
              v-else-if="mode === 'manual'"
              type="button"
              class="btn-switch"
              @click="enterVoiceMode"
            >
              Use Voice
            </button>

            <button type="button" class="btn-subtle" @click="resetAll">
              Reset
            </button>
          </template>

          <button type="button" class="btn-close" aria-label="Close modal" @click="$emit('close')">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
      </header>

      <Transition name="stage-fade" mode="out-in">
      <!-- 1. LAUNCH SCREEN -->
      <div v-if="mode === 'choose'" key="choose" class="launch-stage">
        <div class="launch-center">
          <div class="mic-halo-wrap large">
            <div class="mic-halo" />
            <div class="mic-halo delay" />
            <button
              type="button"
              class="shining-mic-btn large"
              aria-label="Tap microphone to fill form by voice"
              @click="enterVoiceMode"
            >
              <span class="mic-sheen" aria-hidden="true" />
              <svg width="42" height="42" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="23" />
                <line x1="8" y1="23" x2="16" y2="23" />
              </svg>
            </button>
          </div>
          <p class="launch-hint">Tap the microphone to start hands-free voice reporting</p>
        </div>

        <div class="launch-bottom">
          <button type="button" class="btn-manual-bar" @click="switchMode('manual')">
            Fill out Form manually
          </button>
        </div>
      </div>

      <!-- 2. SUBMITTED TICKET VIEW -->
      <div v-else-if="submittedComplaint" key="submitted" class="submitted-stage">
        <div class="submitted-card">
          <div class="submitted-badge">Ticket Submitted</div>
          <h3 class="submitted-ref">{{ submittedComplaint.reference_id }}</h3>
          <p class="submitted-dept">Routed to {{ submittedComplaint.department }}</p>

          <div class="submitted-summary">
            <div><strong>Category:</strong> {{ submittedComplaint.category }}</div>
            <div><strong>Location:</strong> {{ submittedComplaint.location }}</div>
            <div><strong>Since:</strong> {{ submittedComplaint.duration }}</div>
            <div><strong>Details:</strong> {{ submittedComplaint.details }}</div>
          </div>

          <div class="submitted-actions">
            <button type="button" class="btn-secondary" @click="copyRef(submittedComplaint.reference_id)">
              {{ copied ? 'Copied ID' : 'Copy Reference ID' }}
            </button>
            <button type="button" class="btn-secondary" @click="resetAll">
              Raise Another
            </button>
            <button type="button" class="btn-primary" @click="$emit('open-tracker')">
              View in My Complaints
            </button>
          </div>
        </div>
      </div>

      <!-- 3. HANDS-FREE VOICE-GUIDED SMART FORM -->
      <div v-else-if="mode === 'voice'" key="voice" class="voice-form-stage">
        <div v-if="errorMsg" class="error-banner">
          <span>{{ errorMsg }}</span>
          <button type="button" class="notice-close" @click="errorMsg = ''">×</button>
        </div>

        <div class="voice-fields-grid">
          <!-- Field 1: Issue -->
          <div
            class="voice-field-card"
            :class="{ active: activeField === 'issue', filled: Boolean(form.issueText || form.category) }"
            @click="selectVoiceField('issue')"
          >
            <div class="vf-head">
              <div>
                <span class="vf-num">1</span>
                <span class="vf-label">{{ fieldLabel('issue') }}</span>
              </div>
              <button
                type="button"
                class="btn-speaker"
                title="Read prompt aloud"
                @click.stop="speakFieldAndListen('issue', false)"
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                  <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
                </svg>
              </button>
            </div>
            <p class="vf-prompt">{{ fieldPrompt('issue') }}</p>
            <div class="vf-value" :class="{ empty: !form.issueText && !form.category }">
              {{ form.issueText || form.category || 'Waiting for your voice...' }}
            </div>
            <div v-if="form.category" class="vf-tag-row">
              <span class="vf-cat-pill">{{ form.category }}</span>
              <span class="vf-dept-text">→ {{ form.department }}</span>
            </div>
          </div>

          <!-- Field 2: Location -->
          <div
            class="voice-field-card"
            :class="{ active: activeField === 'location', filled: Boolean(form.location) }"
            @click="selectVoiceField('location')"
          >
            <div class="vf-head">
              <div>
                <span class="vf-num">2</span>
                <span class="vf-label">{{ fieldLabel('location') }}</span>
              </div>
              <button
                type="button"
                class="btn-speaker"
                title="Read prompt aloud"
                @click.stop="speakFieldAndListen('location', false)"
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                  <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
                </svg>
              </button>
            </div>
            <p class="vf-prompt">{{ fieldPrompt('location') }}</p>
            <div class="vf-value" :class="{ empty: !form.location }">
              {{ form.location || 'Waiting for your voice...' }}
            </div>
          </div>

          <!-- Field 3: Since / Duration -->
          <div
            class="voice-field-card"
            :class="{ active: activeField === 'duration', filled: Boolean(form.duration) }"
            @click="selectVoiceField('duration')"
          >
            <div class="vf-head">
              <div>
                <span class="vf-num">3</span>
                <span class="vf-label">{{ fieldLabel('duration') }}</span>
              </div>
              <button
                type="button"
                class="btn-speaker"
                title="Read prompt aloud"
                @click.stop="speakFieldAndListen('duration', false)"
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                  <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
                </svg>
              </button>
            </div>
            <p class="vf-prompt">{{ fieldPrompt('duration') }}</p>
            <div class="vf-value" :class="{ empty: !form.duration }">
              {{ form.duration || 'Waiting for your voice...' }}
            </div>
          </div>

          <!-- Field 4: Additional Details -->
          <div
            class="voice-field-card"
            :class="{ active: activeField === 'details', filled: Boolean(form.details) }"
            @click="selectVoiceField('details')"
          >
            <div class="vf-head">
              <div>
                <span class="vf-num">4</span>
                <span class="vf-label">{{ fieldLabel('details') }}</span>
              </div>
              <button
                type="button"
                class="btn-speaker"
                title="Read prompt aloud"
                @click.stop="speakFieldAndListen('details', false)"
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                  <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
                </svg>
              </button>
            </div>
            <p class="vf-prompt">{{ fieldPrompt('details') }}</p>
            <div class="vf-value" :class="{ empty: !form.details }">
              {{ form.details || 'Optional — say "no" or Skip' }}
            </div>
          </div>
        </div>

        <!-- Middle Live Phase Transition Bar: Prompt -> Mic -> Processing -->
        <div class="phase-bridge" aria-live="polite">
          <div class="pb-node" :class="{ active: isSpeakingPrompt, passed: isListening || isProcessing }">
            <span class="pb-icon">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
              </svg>
            </span>
            <span class="pb-text">Prompt</span>
          </div>

          <div class="pb-line" :class="{ flowing: isSpeakingPrompt || isListening, filled: isListening || isProcessing }" />

          <div class="pb-node" :class="{ active: isListening, passed: isProcessing }">
            <span class="pb-icon">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
              </svg>
            </span>
            <span class="pb-text">Speak</span>
          </div>

          <div class="pb-line" :class="{ flowing: isProcessing, filled: isProcessing }" />

          <div class="pb-node" :class="{ active: isProcessing }">
            <span class="pb-icon" :class="{ spinning: isProcessing }">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M21 12a9 9 0 1 1-6.219-8.56" />
              </svg>
            </span>
            <span class="pb-text">Processing</span>
          </div>
        </div>

        <!-- Streamlined Single-Mic Status Dock with Speak/Submit Animations -->
        <div
          class="single-mic-dock"
          :class="{
            'is-speaking': isSpeakingPrompt,
            'is-listening': isListening,
            'is-submitting': isProcessing,
          }"
        >
          <div v-if="isProcessing" class="dock-shimmer-bar" aria-hidden="true" />
          <div class="dock-left">
            <div class="dock-status-row">
              <span v-if="isSpeakingPrompt" class="phase-pill speaking">
                <span class="eq-bars blue" aria-hidden="true"><i /><i /><i /></span>
                Reading prompt
              </span>
              <span v-else-if="isListening" class="phase-pill listening">
                <span class="live-dot" aria-hidden="true" />
                Speak now
              </span>
              <span v-else-if="isProcessing" class="phase-pill submitting">
                <span class="spin-ring" aria-hidden="true" />
                Submitting &amp; moving to next
              </span>
              <span v-else class="phase-pill idle">Ready</span>

              <span class="dock-target">
                <strong>{{ fieldLabel(activeField) }}</strong>
              </span>
            </div>
            <p v-if="liveTranscript" class="dock-live-text">"{{ liveTranscript }}"</p>
            <div v-else-if="isListening" class="eq-bars amber" aria-hidden="true">
              <i /><i /><i /><i /><i />
            </div>
          </div>

          <div class="dock-controls">
            <button
              v-if="activeField === 'details' && !isProcessing"
              type="button"
              class="btn-skip-field"
              @click="skipDetails"
            >
              Skip
            </button>

            <button
              type="button"
              class="dock-mic-btn"
              :class="{ active: isListening }"
              :disabled="isProcessing"
              :aria-label="isListening ? 'Stop recording' : 'Start speaking'"
              @click="toggleMic"
            >
              <span class="mic-sheen" aria-hidden="true" />
              <svg v-if="!isListening" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="23" />
                <line x1="8" y1="23" x2="16" y2="23" />
              </svg>
              <svg v-else width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <rect x="6" y="6" width="12" height="12" rx="2.5" />
              </svg>
            </button>

            <button
              v-if="canReview"
              type="button"
              class="btn-review"
              :disabled="isListening || isProcessing"
              @click="openConfirmPopup"
            >
              Review &amp; Submit
            </button>
          </div>
        </div>
      </div>

      <!-- 4. MANUAL FORM MODE (Zero mic overlap) -->
      <form v-else-if="mode === 'manual'" key="manual" class="manual-form-stage" @submit.prevent="openConfirmPopup">
        <div v-if="errorMsg" class="error-banner">
          <span>{{ errorMsg }}</span>
          <button type="button" class="notice-close" @click="errorMsg = ''">×</button>
        </div>

        <div class="manual-field">
          <label>1. Select Issue Category <span class="req">*</span></label>
          <div class="cat-chips">
            <button
              v-for="cat in CATEGORY_LIST"
              :key="cat.name"
              type="button"
              class="cat-chip"
              :class="{ active: form.category === cat.name }"
              @click="selectCategory(cat)"
            >
              {{ cat.name }}
            </button>
          </div>
          <span v-if="form.department" class="dept-hint">
            Routed Department: <strong>{{ form.department }}</strong>
          </span>
        </div>

        <div class="manual-row-2">
          <div class="manual-field">
            <label for="m-location">2. Location (Street, Ward, or Landmark) <span class="req">*</span></label>
            <input
              id="m-location"
              v-model.trim="form.location"
              type="text"
              placeholder="e.g. MG Road, Ward 12"
              required
            />
          </div>

          <div class="manual-field">
            <label for="m-duration">3. Since / Duration <span class="req">*</span></label>
            <input
              id="m-duration"
              v-model.trim="form.duration"
              type="text"
              placeholder="e.g. 4 days, since yesterday"
              required
            />
          </div>
        </div>

        <div class="manual-field">
          <label for="m-details">4. Additional Details (Optional)</label>
          <textarea
            id="m-details"
            v-model.trim="form.details"
            rows="3"
            placeholder="Any extra landmarks, severity, or notes..."
          />
        </div>

        <div class="manual-footer">
          <button type="submit" class="btn-review-large" :disabled="!canReview">
            Review &amp; Confirm Complaint →
          </button>
        </div>
      </form>
      </Transition>

      <!-- 5. READ-ALOUD CONFIRMATION POP-UP -->
      <Transition name="confirm-pop">
      <div v-if="showConfirmPopup" class="confirm-overlay" role="dialog" aria-modal="true">
        <div class="confirm-card">
          <div class="confirm-head">
            <h3>Confirm Your Complaint</h3>
            <button
              type="button"
              class="btn-read-aloud"
              @click="readComplaintAloud"
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
              </svg>
              Read Aloud ({{ selectedLang === 'te' ? 'Telugu' : 'English' }})
            </button>
          </div>

          <div class="confirm-summary">
            <div class="c-row"><span>Category</span><strong>{{ form.category || 'Other' }}</strong></div>
            <div class="c-row"><span>Department</span><strong>{{ form.department || 'General Civic Cell' }}</strong></div>
            <div class="c-row"><span>Location</span><strong>{{ form.location }}</strong></div>
            <div class="c-row"><span>Since</span><strong>{{ form.duration }}</strong></div>
            <div class="c-row"><span>Details</span><strong>{{ form.details || 'None provided' }}</strong></div>
          </div>

          <p v-if="listeningConfirm" class="confirm-voice-hint">
            Listening... Say <strong>"Yes"</strong> / <strong>"అవును"</strong> to submit, or <strong>"Edit"</strong> / <strong>"కాదు"</strong>.
          </p>

          <div class="confirm-actions">
            <button type="button" class="btn-secondary" :disabled="submitting" @click="editFromConfirm">
              Edit Form
            </button>
            <button type="button" class="btn-submit-final" :disabled="submitting" @click="submitFinalComplaint">
              {{ submitting ? 'Submitting...' : 'Confirm & Submit' }}
            </button>
          </div>
        </div>
      </div>
      </Transition>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref } from 'vue'
import { createDirectComplaint, extractVoiceFields } from '../api'

const props = defineProps({
  initialMode: { type: String, default: 'choose' },
  initialLang: { type: String, default: 'en' },
  globalAlwaysPrefer: { type: Boolean, default: false },
  speakFn: { type: Function, required: true },
  stopSpeakFn: { type: Function, required: true },
})

const emit = defineEmits(['close', 'submitted', 'open-tracker', 'save-global-lang'])

const CATEGORY_LIST = [
  { name: 'Garbage Collection', department: 'Sanitation Department' },
  { name: 'Blocked Drainage', department: 'Stormwater & Drainage Wing' },
  { name: 'Damaged Road', department: 'Roads & Buildings Dept' },
  { name: 'Broken Streetlight', department: 'Electrical & Streetlight Wing' },
  { name: 'Water Supply', department: 'Municipal Water Works' },
  { name: 'Other', department: 'General Civic Cell' },
]

const CATEGORY_TE = {
  'Garbage Collection': 'చెత్త సేకరణ సమస్య',
  'Blocked Drainage': 'డ్రైనేజీ అడ్డంకి సమస్య',
  'Damaged Road': 'రోడ్డు మరమ్మత్తు సమస్య',
  'Broken Streetlight': 'వీధి దీపం సమస్య',
  'Water Supply': 'నీటి సరఫరా సమస్య',
  Other: 'ఇతర పౌర సమస్య',
}

const DEPT_TE = {
  'Sanitation Department': 'పారిశుద్ధ్య విభాగం',
  'Stormwater & Drainage Wing': 'డ్రైనేజీ విభాగం',
  'Roads & Buildings Dept': 'రోడ్లు మరియు భవనాల విభాగం',
  'Electrical & Streetlight Wing': 'విద్యుత్ మరియు వీధి దీపాల విభాగం',
  'Municipal Water Works': 'మున్సిపల్ నీటి సరఫరా విభాగం',
  'General Civic Cell': 'సాధారణ పౌర విభాగం',
}

const FIELD_TEXT = {
  en: {
    issue: { label: 'Issue / Problem', prompt: 'What civic problem are you facing?' },
    location: { label: 'Location', prompt: 'Where is this happening? Tell us the street, ward, or landmark.' },
    duration: { label: 'Since / Duration', prompt: 'How long has this problem been going on?' },
    details: { label: 'Additional Details', prompt: 'Any additional details? Or say no.' },
  },
  te: {
    issue: { label: 'సమస్య (Issue)', prompt: 'మీరు ఎదుర్కొంటున్న పౌర సమస్య ఏమిటి?' },
    location: { label: 'ప్రదేశం (Location)', prompt: 'ఈ సమస్య ఎక్కడ ఉంది? వీధి పేరు లేదా ల్యాండ్‌మార్క్ చెప్పండి.' },
    duration: { label: 'ఎప్పటి నుండి (Since)', prompt: 'ఈ సమస్య ఎన్ని రోజులుగా ఉంది?' },
    details: { label: 'అదనపు వివరాలు (Details)', prompt: 'ఇంకేమైనా వివరాలు ఉన్నాయా? లేకపోతే లేదు అని చెప్పండి.' },
  },
}

const mode = ref(props.initialMode)
const selectedLang = ref(props.initialLang === 'te' ? 'te' : 'en')
const autoDetectedOnce = ref(false)
const activeField = ref('issue')
const showConfirmPopup = ref(false)
const submitting = ref(false)
const submittedComplaint = ref(null)
const errorMsg = ref('')
const copied = ref(false)

const isSpeakingPrompt = ref(false)
const micCountdown = ref(false)
const isListening = ref(false)
const isProcessing = ref(false)
const liveTranscript = ref('')
const listeningConfirm = ref(false)

const form = reactive({
  issueText: '',
  category: '',
  department: '',
  location: '',
  duration: '',
  details: '',
})

let speechRec = null
let confirmRec = null
let capturedText = ''
let autoMicTimer = null
let silenceTimer = null
let noSpeechTimer = null
let noSpeechRetries = 0
let flowToken = 0

const canReview = computed(() =>
  Boolean((form.category || form.issueText) && form.location.trim() && form.duration.trim()),
)

function clearAutomationTimers() {
  flowToken += 1
  if (autoMicTimer) {
    clearTimeout(autoMicTimer)
    autoMicTimer = null
  }
  if (silenceTimer) {
    clearTimeout(silenceTimer)
    silenceTimer = null
  }
  if (noSpeechTimer) {
    clearTimeout(noSpeechTimer)
    noSpeechTimer = null
  }
  micCountdown.value = false
  isSpeakingPrompt.value = false
}

function fieldLabel(field) {
  return FIELD_TEXT[selectedLang.value][field].label
}

function fieldPrompt(field) {
  return FIELD_TEXT[selectedLang.value][field].prompt
}

function setLang(lang) {
  selectedLang.value = lang
  if (mode.value === 'voice' && !showConfirmPopup.value) {
    stopMic(false)
    speakFieldAndListen(activeField.value, true)
  }
}

function selectCategory(cat) {
  form.category = cat.name
  form.department = cat.department
  if (!form.issueText) {
    form.issueText = cat.name
  }
}

async function speakFieldAndListen(field, autoStartMic = true) {
  clearAutomationTimers()
  props.stopSpeakFn()
  noSpeechRetries = 0
  const myToken = flowToken
  activeField.value = field

  isSpeakingPrompt.value = true
  try {
    await props.speakFn({
      text: fieldPrompt(field),
      language: selectedLang.value,
    })
  } finally {
    if (myToken === flowToken) {
      isSpeakingPrompt.value = false
    }
  }

  if (myToken !== flowToken || !autoStartMic || mode.value !== 'voice' || showConfirmPopup.value) {
    return
  }

  startMic()
}

function enterVoiceMode() {
  clearAutomationTimers()
  stopMic(false)
  mode.value = 'voice'
  const firstBlank = nextBlankField() || 'issue'
  activeField.value = firstBlank

  if (props.globalAlwaysPrefer) {
    selectedLang.value = props.initialLang === 'te' ? 'te' : 'en'
  } else {
    autoDetectedOnce.value = false
  }
  speakFieldAndListen(firstBlank, true)
}

function switchMode(target) {
  clearAutomationTimers()
  stopMic(false)
  props.stopSpeakFn()
  mode.value = target
  errorMsg.value = ''
  if (target === 'voice') {
    const firstBlank = nextBlankField() || 'issue'
    speakFieldAndListen(firstBlank, true)
  }
}

function selectVoiceField(field) {
  if (isListening.value || isProcessing.value) return
  speakFieldAndListen(field, true)
}

function nextBlankField() {
  if (!form.category && !form.issueText.trim()) return 'issue'
  if (!form.location.trim()) return 'location'
  if (!form.duration.trim()) return 'duration'
  if (!form.details.trim()) return 'details'
  return null
}

function skipDetails() {
  clearAutomationTimers()
  stopMic(false)
  form.details = 'None provided'
  if (canReview.value) {
    openConfirmPopup()
  }
}

function toggleMic() {
  if (isListening.value) {
    stopMic(true)
  } else {
    clearAutomationTimers()
    props.stopSpeakFn()
    startMic()
  }
}

async function handleNoVoiceDetected() {
  const myToken = flowToken
  noSpeechRetries += 1
  if (noSpeechRetries <= 1) {
    const msg =
      selectedLang.value === 'te'
        ? 'మీ వాయిస్ వినిపించలేదు. దయచేసి స్పష్టంగా మాట్లాడండి.'
        : "I didn't hear anything. Please speak clearly."
    errorMsg.value = msg
    await props.speakFn({ text: msg, language: selectedLang.value })
    if (myToken === flowToken && mode.value === 'voice' && !showConfirmPopup.value) {
      startMic()
    }
  } else {
    noSpeechRetries = 0
    const bye =
      selectedLang.value === 'te'
        ? 'వాయిస్ గుర్తించబడలేదు. మీరు సిద్ధంగా ఉన్నప్పుడు మైక్ నొక్కండి.'
        : 'No voice detected. Tap the microphone whenever you are ready.'
    errorMsg.value = bye
    await props.speakFn({ text: bye, language: selectedLang.value })
  }
}

function scheduleSilenceAutoSubmit() {
  if (noSpeechTimer) {
    clearTimeout(noSpeechTimer)
    noSpeechTimer = null
  }
  if (silenceTimer) {
    clearTimeout(silenceTimer)
  }
  silenceTimer = setTimeout(() => {
    silenceTimer = null
    if (isListening.value && capturedText.trim()) {
      stopMic(true)
    }
  }, 1800)
}

function startMic() {
  errorMsg.value = ''
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRec) {
    errorMsg.value = 'Browser voice recognition is unavailable here. Please switch to Fill Manually.'
    return
  }

  // Clean up any prior instance before starting a fresh session
  if (speechRec) {
    try {
      speechRec.onend = null
      speechRec.onerror = null
      speechRec.onresult = null
      speechRec.abort()
    } catch {
      // ignore
    }
    speechRec = null
  }
  if (noSpeechTimer) {
    clearTimeout(noSpeechTimer)
    noSpeechTimer = null
  }
  if (silenceTimer) {
    clearTimeout(silenceTimer)
    silenceTimer = null
  }

  capturedText = ''
  liveTranscript.value = ''
  const micStartedAt = Date.now()
  let finalChunks = ''

  // Wait up to 10s for the user to start speaking before prompting
  noSpeechTimer = setTimeout(() => {
    noSpeechTimer = null
    if (isListening.value && !capturedText.trim()) {
      stopMic(false)
      handleNoVoiceDetected()
    }
  }, 10000)

  const attachAndStart = () => {
    if (!isListening.value) return
    try {
      const rec = new SpeechRec()
      rec.continuous = true
      rec.interimResults = true
      rec.lang = selectedLang.value === 'te' ? 'te-IN' : 'en-IN'

      rec.onsoundstart = () => {
        if (!capturedText) {
          liveTranscript.value = selectedLang.value === 'te' ? 'మాటలు వినబడుతున్నాయి...' : 'Hearing sound...'
        }
      }

      rec.onresult = (event) => {
        let interim = ''
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const res = event.results[i]
          if (res.isFinal) {
            finalChunks += res[0].transcript + ' '
          } else {
            interim += res[0].transcript
          }
        }
        capturedText = (finalChunks + interim).trim()
        liveTranscript.value = capturedText
        if (capturedText) {
          noSpeechRetries = 0
          scheduleSilenceAutoSubmit()
        }
      }

      rec.onerror = (e) => {
        if (e.error === 'no-speech' || e.error === 'aborted') {
          // Let onend / noSpeechTimer handle silent pauses instead of failing early
          return
        }
        // Fatal errors: stop retrying and show the actual reason instead of "I didn't hear anything"
        if (noSpeechTimer) {
          clearTimeout(noSpeechTimer)
          noSpeechTimer = null
        }
        if (silenceTimer) {
          clearTimeout(silenceTimer)
          silenceTimer = null
        }
        isListening.value = false
        speechRec = null

        if (e.error === 'not-allowed' || e.error === 'service-not-allowed') {
          errorMsg.value = 'Microphone access denied. Please allow mic permission in your browser.'
        } else if (e.error === 'audio-capture') {
          errorMsg.value = 'No working microphone found or mic is busy in another app.'
        } else if (e.error === 'network') {
          errorMsg.value = 'Speech recognition network error. Check your internet connection or use Chrome/Edge.'
        } else if (e.error === 'language-not-supported') {
          errorMsg.value = `Selected language (${rec.lang}) is not supported by this browser's speech engine.`
        } else {
          errorMsg.value = `Speech error (${e.error}). Tap the microphone to try again.`
        }
      }

      rec.onend = () => {
        if (!isListening.value) return

        // If user already spoke, process it
        if (capturedText.trim()) {
          if (silenceTimer) {
            clearTimeout(silenceTimer)
            silenceTimer = null
          }
          if (noSpeechTimer) {
            clearTimeout(noSpeechTimer)
            noSpeechTimer = null
          }
          isListening.value = false
          speechRec = null
          processCapturedSpeech()
          return
        }

        // Browser ended early due to silence before our 10s window expired: reconnect seamlessly
        if (Date.now() - micStartedAt < 9000) {
          setTimeout(() => {
            if (isListening.value && !capturedText.trim()) {
              attachAndStart()
            }
          }, 150)
        } else {
          if (noSpeechTimer) {
            clearTimeout(noSpeechTimer)
            noSpeechTimer = null
          }
          isListening.value = false
          speechRec = null
          handleNoVoiceDetected()
        }
      }

      speechRec = rec
      rec.start()
    } catch {
      errorMsg.value = 'Could not start microphone. Please check browser permissions.'
      isListening.value = false
    }
  }

  isListening.value = true
  // Brief delay so Windows audio output finishes releasing before mic capture opens
  setTimeout(() => {
    if (isListening.value) {
      attachAndStart()
    }
  }, 150)
}

function stopMic(shouldProcess = true) {
  if (silenceTimer) {
    clearTimeout(silenceTimer)
    silenceTimer = null
  }
  if (noSpeechTimer) {
    clearTimeout(noSpeechTimer)
    noSpeechTimer = null
  }
  if (speechRec) {
    const wasListening = isListening.value
    isListening.value = false
    try {
      speechRec.stop()
    } catch {
      // ignore
    }
    speechRec = null
    if (wasListening && shouldProcess) {
      if (capturedText.trim()) {
        processCapturedSpeech()
      } else {
        handleNoVoiceDetected()
      }
    }
  }
}

async function processCapturedSpeech() {
  const spoken = capturedText.trim()
  capturedText = ''
  liveTranscript.value = ''
  if (!spoken) return

  isProcessing.value = true
  errorMsg.value = ''
  try {
    const extracted = await extractVoiceFields({
      text: spoken,
      language: props.globalAlwaysPrefer ? selectedLang.value : 'auto',
    })

    if (!props.globalAlwaysPrefer && !autoDetectedOnce.value) {
      selectedLang.value = extracted.detected_language === 'te' ? 'te' : 'en'
      autoDetectedOnce.value = true
    }

    const cur = activeField.value
    const spokenNorm = spoken.toLowerCase()

    if (cur === 'issue') {
      if (!extracted.issue_valid) {
        isProcessing.value = false
        errorMsg.value = extracted.issue_error
        await props.speakFn({ text: extracted.issue_error, language: selectedLang.value })
        if (mode.value === 'voice' && !showConfirmPopup.value) startMic()
        return
      }
      form.issueText = spoken
      form.category = extracted.category
      form.department = extracted.department || 'General Civic Cell'
      if (
        extracted.location_valid &&
        extracted.location &&
        extracted.location.toLowerCase() !== spokenNorm &&
        !form.location
      ) {
        form.location = extracted.location
      }
      if (
        extracted.duration_valid &&
        extracted.duration &&
        extracted.duration.toLowerCase() !== spokenNorm &&
        extracted.duration !== form.location &&
        !form.duration
      ) {
        form.duration = extracted.duration
      }
    } else if (cur === 'location') {
      if (!extracted.location_valid || extracted.location === form.issueText) {
        isProcessing.value = false
        errorMsg.value = extracted.location_error || 'Please give a specific location.'
        await props.speakFn({ text: errorMsg.value, language: selectedLang.value })
        if (mode.value === 'voice' && !showConfirmPopup.value) startMic()
        return
      }
      form.location = extracted.location
      if (
        extracted.duration_valid &&
        extracted.duration &&
        extracted.duration.toLowerCase() !== spokenNorm &&
        extracted.duration !== form.location &&
        !form.duration
      ) {
        form.duration = extracted.duration
      }
    } else if (cur === 'duration') {
      if (!extracted.duration_valid) {
        isProcessing.value = false
        errorMsg.value = extracted.duration_error
        await props.speakFn({ text: extracted.duration_error, language: selectedLang.value })
        if (mode.value === 'voice' && !showConfirmPopup.value) startMic()
        return
      }
      form.duration = extracted.duration
    } else if (cur === 'details') {
      form.details = extracted.is_nothing ? 'None provided' : spoken
    }

    const next = nextBlankField()
    if (next) {
      isProcessing.value = false
      speakFieldAndListen(next, true)
    } else {
      isProcessing.value = false
      openConfirmPopup()
    }
  } catch (err) {
    errorMsg.value = err.message || 'Could not process voice input.'
    isProcessing.value = false
  }
}

function buildReadAloudText() {
  const cat = form.category || 'Other'
  const dept = form.department || 'General Civic Cell'
  const details = form.details || 'None provided'
  if (selectedLang.value === 'te') {
    const teCat = CATEGORY_TE[cat] || cat
    const teDept = DEPT_TE[dept] || dept
    const teDetails = details === 'None provided' ? 'ఏమీ లేదు' : details
    return `మీ ఫిర్యాదు వివరాలు: సమస్య ${teCat}, విభాగం ${teDept}, ప్రదేశం ${form.location}, వ్యవధి ${form.duration}, అదనపు వివరాలు ${teDetails}. సమర్పించడానికి కన్ఫర్మ్ నొక్కండి.`
  }
  return `Here is your complaint: ${cat}, routed to ${dept}, at ${form.location}, since ${form.duration}, details: ${details}. Press Confirm and Submit to file this complaint.`
}

async function readComplaintAloud(listenAfter = false) {
  await props.speakFn({
    text: buildReadAloudText(),
    language: selectedLang.value,
  })
  if (listenAfter && showConfirmPopup.value && mode.value === 'voice') {
    startConfirmVoiceListener()
  }
}

function stopConfirmVoiceListener() {
  listeningConfirm.value = false
  if (confirmRec) {
    try {
      confirmRec.stop()
    } catch {
      // ignore
    }
    confirmRec = null
  }
}

function startConfirmVoiceListener() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRec || !showConfirmPopup.value) return
  stopConfirmVoiceListener()
  try {
    confirmRec = new SpeechRec()
    confirmRec.continuous = false
    confirmRec.interimResults = false
    confirmRec.lang = selectedLang.value === 'te' ? 'te-IN' : 'en-IN'
    listeningConfirm.value = true
    confirmRec.onresult = (e) => {
      const spoken = (e.results?.[0]?.[0]?.transcript || '').toLowerCase()
      listeningConfirm.value = false
      if (!showConfirmPopup.value) return
      if (
        spoken.includes('yes') ||
        spoken.includes('submit') ||
        spoken.includes('confirm') ||
        spoken.includes('ok') ||
        spoken.includes('అవును') ||
        spoken.includes('సరే')
      ) {
        submitFinalComplaint()
      } else if (
        spoken.includes('no') ||
        spoken.includes('edit') ||
        spoken.includes('cancel') ||
        spoken.includes('కాదు') ||
        spoken.includes('వద్దు')
      ) {
        editFromConfirm()
      }
    }
    confirmRec.onerror = () => { listeningConfirm.value = false }
    confirmRec.onend = () => { listeningConfirm.value = false }
    confirmRec.start()
  } catch {
    listeningConfirm.value = false
  }
}

const VAGUE_LOCS = new Set([
  'home', 'my home', 'house', 'my house', 'street', 'my street', 'road',
  'area', 'place', 'here', 'there', 'colony', 'ward', 'ఇల్లు', 'మా ఇల్లు',
  'వీధి', 'రోడ్డు', 'ఇక్కడ', 'అక్కడ', 'కాలనీ',
])

function openConfirmPopup() {
  clearAutomationTimers()
  stopMic(false)
  errorMsg.value = ''
  if (!canReview.value) {
    errorMsg.value = 'Please fill Issue, Location, and Since/Duration before reviewing.'
    return
  }
  if (VAGUE_LOCS.has(form.location.trim().toLowerCase())) {
    errorMsg.value =
      selectedLang.value === 'te'
        ? 'దయచేసి ఖచ్చితమైన వీధి పేరు, కాలనీ లేదా ల్యాండ్‌మార్క్ ఇవ్వండి.'
        : "Please enter a specific street, colony, or landmark — not just 'home' or 'street'."
    return
  }
  if (!form.category) {
    form.category = 'Other'
    form.department = 'General Civic Cell'
  }
  showConfirmPopup.value = true
  readComplaintAloud(mode.value === 'voice')
}

function editFromConfirm() {
  stopConfirmVoiceListener()
  props.stopSpeakFn()
  showConfirmPopup.value = false
}

async function submitFinalComplaint() {
  if (submitting.value) return
  stopConfirmVoiceListener()
  submitting.value = true
  errorMsg.value = ''
  try {
    const res = await createDirectComplaint({
      category: form.category,
      issueText: form.issueText || form.category,
      location: form.location,
      duration: form.duration,
      details: form.details || 'None provided',
      language: selectedLang.value,
    })
    showConfirmPopup.value = false
    submittedComplaint.value = res.complaint
    emit('submitted', res.complaint)
    if (res.spoken_text) {
      props.speakFn({
        text: res.spoken_text,
        language: selectedLang.value,
        audioBase64: res.audio_base64,
      })
    }
  } catch (err) {
    errorMsg.value = err.message || 'Could not submit complaint.'
    showConfirmPopup.value = false
  } finally {
    submitting.value = false
  }
}

function resetAll() {
  clearAutomationTimers()
  stopMic(false)
  props.stopSpeakFn()
  showConfirmPopup.value = false
  submittedComplaint.value = null
  errorMsg.value = ''
  form.issueText = ''
  form.category = ''
  form.department = ''
  form.location = ''
  form.duration = ''
  form.details = ''
  activeField.value = 'issue'
  if (mode.value === 'voice') {
    speakFieldAndListen('issue', true)
  }
}

async function copyRef(refId) {
  try {
    await navigator.clipboard.writeText(refId)
    copied.value = true
    setTimeout(() => { copied.value = false }, 2000)
  } catch {
    copied.value = false
  }
}

function handleEsc(e) {
  if (e.key === 'Escape') {
    if (showConfirmPopup.value) editFromConfirm()
    else emit('close')
  }
}

// ---- AI assistant form filling: stable field ids; never auto-submits ----
const FIELD_TARGETS = {
  issue: 'issueText', issueText: 'issueText', 'field-issue': 'issueText',
  category: 'category', 'field-category': 'category',
  location: 'location', 'm-location': 'location', 'field-location': 'location',
  duration: 'duration', 'm-duration': 'duration', 'field-duration': 'duration',
  details: 'details', 'm-details': 'details', 'field-details': 'details',
}
const VALID_CATEGORIES = ['Garbage Collection', 'Blocked Drainage', 'Damaged Road', 'Broken Streetlight', 'Water Supply', 'Other']

function applyAssistantFill(field, value) {
  const target = FIELD_TARGETS[field] || FIELD_TARGETS[String(field).toLowerCase()] || field
  if (!(target in form)) return
  let v = value == null ? '' : String(value)
  if (target === 'category') {
    const match = VALID_CATEGORIES.find((c) => c.toLowerCase() === v.toLowerCase()) ||
      VALID_CATEGORIES.find((c) => c.toLowerCase().includes(v.toLowerCase()) || v.toLowerCase().includes(c.toLowerCase()))
    if (!match) return
    v = match
  }
  form[target] = v
  if (target === 'issueText' && !form.category) { /* keep category for user to confirm */ }
  nextTick(() => {
    const ids = { issueText: 'm-issue', category: 'field-category', location: 'm-location', duration: 'm-duration', details: 'm-details' }
    const el = document.getElementById(ids[target] || '')
    if (el) el.classList.add('cv-assistant-highlight')
    window.setTimeout(() => el && el.classList.remove('cv-assistant-highlight'), 2400)
  })
}

function onAssistantFill(ev) {
  const { field, value } = (ev && ev.detail) || {}
  if (field) applyAssistantFill(field, value)
}

onMounted(() => {
  document.addEventListener('keydown', handleEsc)
  window.addEventListener('cv-assistant-fill-field', onAssistantFill)
  if (mode.value === 'voice') {
    speakFieldAndListen(activeField.value, true)
  }
})

onUnmounted(() => {
  document.removeEventListener('keydown', handleEsc)
  window.removeEventListener('cv-assistant-fill-field', onAssistantFill)
  clearAutomationTimers()
  stopMic(false)
  stopConfirmVoiceListener()
  props.stopSpeakFn()
})
</script>

<style scoped>
.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 100;
  background: rgba(15, 23, 42, 0.56);
  backdrop-filter: blur(5px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
}

.modal-shell {
  position: relative;
  width: 100%;
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 22px;
  box-shadow: 0 28px 60px -12px rgba(15, 23, 42, 0.34);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.modal-shell.is-compact {
  max-width: 760px;
  min-height: 470px;
}

.modal-shell.is-expanded {
  max-width: 1080px;
  max-height: 92vh;
}

.modal-header {
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-light);
  padding: 0.95rem 1.35rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}

.title-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.modal-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-primary);
}

.mode-badge {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.18rem 0.6rem;
  border-radius: var(--radius-full);
}

.mode-badge.voice {
  background: var(--gold-soft);
  color: #b45309;
  border: 1px solid #fde68a;
}

.mode-badge.manual {
  background: var(--primary-soft);
  color: var(--primary);
  border: 1px solid var(--primary-border);
}

.modal-sub {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin-top: 0.15rem;
}

.modal-header-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.lang-pills {
  display: flex;
  gap: 0.3rem;
}

.lang-pill {
  min-height: 34px;
  padding: 0.28rem 0.75rem;
  border-radius: var(--radius-full);
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
}

.lang-pill.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.btn-switch,
.btn-subtle {
  min-height: 34px;
  padding: 0.3rem 0.75rem;
  border-radius: 9px;
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-switch {
  border-color: var(--primary-border);
  color: var(--primary);
  background: var(--primary-soft);
}

.btn-close {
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

/* Launch Stage */
.launch-stage {
  flex: 1;
  background: radial-gradient(circle at 50% 44%, #fef9c3 0%, #eff6ff 38%, #ffffff 78%);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 2.5rem 1.5rem 2rem;
  min-height: 400px;
}

.launch-center {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
}

.launch-hint {
  font-size: 0.96rem;
  font-weight: 500;
  color: var(--text-secondary);
}

.launch-bottom {
  display: flex;
  justify-content: center;
  padding-top: 1.5rem;
}

.btn-manual-bar {
  width: 100%;
  max-width: 420px;
  min-height: 48px;
  padding: 0.65rem 1.5rem;
  border-radius: 12px;
  border: 1.5px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: 0.92rem;
  font-weight: 600;
  cursor: pointer;
  box-shadow: var(--shadow-sm);
}

.btn-manual-bar:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-soft);
}

/* IVR Language Selection Gate */
.lang-gate-stage {
  padding: 2.5rem 1.5rem;
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 360px;
}

.lang-gate-card {
  width: 100%;
  max-width: 480px;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-top: 4px solid var(--primary);
  border-radius: 18px;
  padding: 1.75rem;
  text-align: center;
  box-shadow: var(--shadow-md);
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
}

.lang-gate-card h3 {
  font-size: 1.2rem;
  font-weight: 700;
}

.lang-gate-sub {
  font-size: 0.88rem;
  color: var(--text-secondary);
}

.lang-gate-btns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
}

.btn-lang-choice {
  min-height: 54px;
  border-radius: 12px;
  border: 1.5px solid var(--primary-border);
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 1rem;
  font-weight: 700;
  cursor: pointer;
}

.btn-lang-choice:hover {
  background: var(--primary);
  color: #ffffff;
}

.btn-lang-choice.te {
  border-color: #fde68a;
  background: var(--gold-soft);
  color: #b45309;
}

.btn-lang-choice.te:hover {
  background: var(--gold);
  color: #ffffff;
}

.always-prefer-check {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  font-size: 0.82rem;
  color: var(--text-secondary);
  cursor: pointer;
}

.always-prefer-check input {
  width: 16px;
  height: 16px;
  accent-color: var(--primary);
}

/* Shining Legendary Mic */
.mic-halo-wrap.large {
  position: relative;
  width: 168px;
  height: 168px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.mic-halo {
  position: absolute;
  inset: -6px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(253, 224, 71, 0.65) 0%, rgba(245, 158, 11, 0.32) 45%, rgba(245, 158, 11, 0) 74%);
  pointer-events: none;
  animation: gentle-glow 2.2s infinite ease-in-out;
}

.mic-halo.delay {
  inset: -16px;
  background: conic-gradient(
    from 0deg,
    rgba(253, 224, 71, 0) 0deg,
    rgba(253, 224, 71, 0.38) 45deg,
    rgba(253, 224, 71, 0) 90deg,
    rgba(250, 204, 21, 0.34) 180deg,
    rgba(253, 224, 71, 0) 240deg,
    rgba(245, 158, 11, 0.35) 310deg,
    rgba(253, 224, 71, 0) 360deg
  );
  filter: blur(8px);
  animation: beam-spin 8s linear infinite;
}

@keyframes beam-spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@keyframes gentle-glow {
  0%, 100% { transform: scale(0.95); opacity: 0.78; }
  50% { transform: scale(1.14); opacity: 1; }
}

.shining-mic-btn.large {
  position: relative;
  z-index: 2;
  width: 112px;
  height: 112px;
  border-radius: 50%;
  border: 3px solid #fef9c3;
  background: linear-gradient(145deg, #f59e0b 0%, #d97706 42%, #1e40af 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  overflow: hidden;
  box-shadow:
    0 16px 36px rgba(245, 158, 11, 0.45),
    0 0 32px rgba(253, 224, 71, 0.6),
    0 0 0 8px rgba(254, 240, 138, 0.35),
    inset 0 3px 8px rgba(255, 255, 255, 0.7);
}

.mic-sheen {
  position: absolute;
  top: -30%;
  left: -60%;
  width: 65%;
  height: 160%;
  background: linear-gradient(120deg, transparent, rgba(255, 255, 255, 0.4), transparent);
  transform: rotate(25deg);
  animation: sheen-sweep 3s infinite ease-in-out;
  pointer-events: none;
}

@keyframes sheen-sweep {
  0%, 55% { left: -70%; }
  100% { left: 130%; }
}

.error-banner {
  background: var(--danger-soft);
  border: 1px solid var(--danger-border);
  color: var(--danger-hover);
  padding: 0.6rem 1rem;
  border-radius: 10px;
  font-size: 0.84rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.notice-close {
  background: none;
  border: none;
  font-size: 1.1rem;
  color: inherit;
  cursor: pointer;
}

/* Voice-Guided Smart Form */
.voice-form-stage {
  padding: 1.15rem 1.35rem 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  overflow-y: auto;
}

.voice-fields-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.9rem;
}

@media (max-width: 720px) {
  .voice-fields-grid {
    grid-template-columns: 1fr;
  }
}

.voice-field-card {
  background: var(--bg-surface);
  border: 1.5px solid var(--border-light);
  border-radius: 14px;
  padding: 0.95rem 1.05rem;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  cursor: pointer;
  transition: all 0.18s var(--ease-smooth);
}

.voice-field-card.active {
  border-color: var(--gold);
  background: #fffdf5;
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.15);
}

.voice-field-card.filled:not(.active) {
  border-color: var(--success-border);
  background: #f6fef9;
}

.vf-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.vf-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--bg-muted);
  color: var(--text-primary);
  font-size: 0.74rem;
  font-weight: 700;
  margin-right: 0.45rem;
}

.voice-field-card.active .vf-num {
  background: var(--gold);
  color: #ffffff;
}

.voice-field-card.filled .vf-num {
  background: var(--success);
  color: #ffffff;
}

.vf-label {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--text-primary);
}

.btn-speaker {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  border: 1px solid var(--border-light);
  background: var(--bg-page);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.btn-speaker:hover {
  background: var(--primary-soft);
  border-color: var(--primary-border);
}

.vf-prompt {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.vf-value {
  font-size: 0.94rem;
  font-weight: 600;
  color: var(--text-primary);
  padding: 0.45rem 0.65rem;
  background: var(--bg-page);
  border-radius: 8px;
  border: 1px solid var(--border-light);
  min-height: 38px;
}

.vf-value.empty {
  font-weight: 400;
  color: var(--text-muted);
  font-style: italic;
}

.vf-tag-row {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex-wrap: wrap;
}

.vf-cat-pill {
  font-size: 0.72rem;
  font-weight: 700;
  background: var(--primary-soft);
  color: var(--primary);
  padding: 0.15rem 0.55rem;
  border-radius: var(--radius-full);
}

.vf-dept-text {
  font-size: 0.75rem;
  color: var(--text-secondary);
}

/* Middle Phase Bridge (Prompt -> Speak -> Processing) */
.phase-bridge {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.55rem;
  padding: 0.45rem 0.9rem;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 12px;
}

.pb-node {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--text-muted);
  transition: color 0.2s ease, transform 0.2s ease;
}

.pb-icon {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--bg-muted);
  border: 1.5px solid var(--border-medium);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all 0.22s var(--ease-smooth);
}

.pb-node.passed {
  color: var(--success);
}

.pb-node.passed .pb-icon {
  background: var(--success-soft);
  border-color: var(--success-border);
  color: var(--success);
}

.pb-node.active {
  color: var(--primary);
  transform: scale(1.04);
}

.pb-node.active .pb-icon {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.16);
}

.pb-icon.spinning svg {
  animation: spin-fast 0.8s linear infinite;
}

.pb-line {
  flex: 1;
  max-width: 90px;
  height: 3px;
  border-radius: 3px;
  background: var(--border-light);
  position: relative;
  overflow: hidden;
  transition: background-color 0.25s ease;
}

.pb-line.filled {
  background: var(--primary-border);
}

.pb-line.flowing::after {
  content: '';
  position: absolute;
  inset: 0;
  width: 50%;
  background: linear-gradient(90deg, transparent, var(--primary), var(--gold), transparent);
  animation: bridge-flow 1s infinite linear;
}

@keyframes bridge-flow {
  from { transform: translateX(-100%); }
  to { transform: translateX(220%); }
}

/* Single Mic Control Dock & Phase Animations */
.single-mic-dock {
  position: relative;
  overflow: hidden;
  background: var(--bg-surface);
  border: 1.5px solid var(--border-light);
  border-radius: 16px;
  padding: 0.9rem 1.2rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  box-shadow: var(--shadow-sm);
  transition: border-color 0.22s ease, background-color 0.22s ease, box-shadow 0.22s ease;
}

.single-mic-dock.is-speaking {
  border-color: var(--primary-border);
  background: #f8fbff;
}

.single-mic-dock.is-listening {
  border-color: #fde68a;
  background: #fffdf4;
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.14);
}

.single-mic-dock.is-submitting {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.dock-shimmer-bar {
  position: absolute;
  top: 0;
  left: -40%;
  width: 45%;
  height: 3px;
  background: linear-gradient(90deg, transparent, var(--primary), var(--gold), transparent);
  animation: shimmer-slide 1.1s infinite ease-in-out;
}

@keyframes shimmer-slide {
  0% { left: -45%; }
  100% { left: 105%; }
}

.dock-status-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.phase-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.74rem;
  font-weight: 700;
  padding: 0.2rem 0.65rem;
  border-radius: var(--radius-full);
}

.phase-pill.speaking {
  background: var(--primary-soft);
  color: var(--primary);
}

.phase-pill.listening {
  background: #fef3c7;
  color: #b45309;
}

.phase-pill.submitting {
  background: #dbeafe;
  color: #1e40af;
}

.phase-pill.idle {
  background: var(--bg-muted);
  color: var(--text-muted);
}

.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #dc2626;
  animation: pulse-dot 1s infinite ease-in-out;
}

@keyframes pulse-dot {
  0%, 100% { transform: scale(0.85); opacity: 0.7; }
  50% { transform: scale(1.25); opacity: 1; }
}

.spin-ring {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid rgba(30, 64, 175, 0.25);
  border-top-color: #1e40af;
  animation: spin-fast 0.7s linear infinite;
}

@keyframes spin-fast {
  to { transform: rotate(360deg); }
}

.eq-bars {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 14px;
  margin-top: 0.25rem;
}

.eq-bars.blue {
  margin-top: 0;
  height: 12px;
}

.eq-bars i {
  display: block;
  width: 3px;
  height: 5px;
  border-radius: 2px;
  background: var(--gold);
  animation: eq-bounce 0.65s infinite alternate ease-in-out;
}

.eq-bars.blue i {
  background: var(--primary);
}

.eq-bars i:nth-child(2) { animation-delay: 0.15s; }
.eq-bars i:nth-child(3) { animation-delay: 0.3s; }
.eq-bars i:nth-child(4) { animation-delay: 0.1s; }
.eq-bars i:nth-child(5) { animation-delay: 0.25s; }

@keyframes eq-bounce {
  from { height: 4px; }
  to { height: 14px; }
}

/* Smooth Form & Popup Transitions */
.stage-fade-enter-active,
.stage-fade-leave-active {
  transition: opacity 0.2s var(--ease-smooth), transform 0.2s var(--ease-smooth);
}

.stage-fade-enter-from {
  opacity: 0;
  transform: translateY(8px);
}

.stage-fade-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}

.confirm-pop-enter-active,
.confirm-pop-leave-active {
  transition: opacity 0.2s ease, transform 0.2s var(--ease-smooth);
}

.confirm-pop-enter-from,
.confirm-pop-leave-to {
  opacity: 0;
  transform: scale(0.97);
}

.dock-left {
  flex: 1 1 260px;
}

.dock-target {
  font-size: 0.86rem;
  color: var(--text-secondary);
}

.dock-target strong {
  color: var(--primary);
}

.dock-live-text {
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--text-primary);
  margin-top: 0.2rem;
}

.dock-controls {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.dock-mic-btn {
  position: relative;
  width: 54px;
  height: 54px;
  border-radius: 50%;
  border: 2.5px solid #fef9c3;
  background: linear-gradient(145deg, #f59e0b 0%, #d97706 45%, #1e40af 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  overflow: hidden;
  box-shadow:
    0 6px 18px rgba(245, 158, 11, 0.38),
    0 0 18px rgba(253, 224, 71, 0.55);
}

.dock-mic-btn.active {
  background: linear-gradient(145deg, #ef4444 0%, #dc2626 100%);
  border-color: #fecaca;
  box-shadow: 0 0 0 5px rgba(220, 38, 38, 0.22);
}

.btn-skip-field {
  min-height: 38px;
  padding: 0.35rem 0.85rem;
  border-radius: 9px;
  border: 1px solid var(--border-medium);
  background: var(--bg-page);
  color: var(--text-secondary);
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-review {
  min-height: 40px;
  padding: 0.45rem 1.15rem;
  border-radius: 10px;
  border: none;
  background: var(--primary);
  color: #ffffff;
  font-size: 0.86rem;
  font-weight: 600;
  cursor: pointer;
  box-shadow: var(--btn-bevel);
}

/* Manual Form Mode */
.manual-form-stage {
  padding: 1.25rem 1.5rem 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  overflow-y: auto;
}

.manual-field {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.manual-field label {
  font-size: 0.84rem;
  font-weight: 600;
  color: var(--text-primary);
}

.req {
  color: var(--danger);
}

.manual-field input,
.manual-field textarea {
  padding: 0.65rem 0.9rem;
  border-radius: 10px;
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: 0.9rem;
  font-family: inherit;
}

.manual-field input:focus,
.manual-field textarea:focus {
  outline: none;
  border-color: var(--primary);
}

.manual-row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

@media (max-width: 640px) {
  .manual-row-2 {
    grid-template-columns: 1fr;
  }
}

.cat-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.cat-chip {
  min-height: 38px;
  padding: 0.4rem 0.9rem;
  border-radius: var(--radius-full);
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 0.84rem;
  font-weight: 600;
  cursor: pointer;
}

.cat-chip.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--btn-bevel);
}

.dept-hint {
  font-size: 0.8rem;
  color: var(--text-secondary);
}

.manual-footer {
  display: flex;
  justify-content: flex-end;
  padding-top: 0.5rem;
}

.btn-review-large {
  min-height: 46px;
  padding: 0.65rem 1.5rem;
  border-radius: 11px;
  border: none;
  background: var(--primary);
  color: #ffffff;
  font-size: 0.92rem;
  font-weight: 600;
  cursor: pointer;
  box-shadow: var(--btn-bevel);
}

.btn-review-large:disabled {
  background: var(--bg-subtle);
  color: var(--text-muted);
  box-shadow: none;
  cursor: not-allowed;
}

/* Read-Aloud Confirmation Popup */
.confirm-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  background: rgba(15, 23, 42, 0.48);
  backdrop-filter: blur(3px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1.25rem;
}

.confirm-card {
  width: 100%;
  max-width: 520px;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-top: 4px solid var(--primary);
  border-radius: 18px;
  padding: 1.4rem 1.5rem;
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.confirm-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.confirm-head h3 {
  font-size: 1.1rem;
  font-weight: 700;
}

.btn-read-aloud {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  min-height: 34px;
  padding: 0.3rem 0.75rem;
  border-radius: 8px;
  border: 1px solid var(--primary-border);
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
}

.confirm-summary {
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 12px;
  padding: 0.85rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.c-row {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  font-size: 0.86rem;
}

.c-row span {
  color: var(--text-muted);
}

.c-row strong {
  color: var(--text-primary);
  text-align: right;
}

.confirm-voice-hint {
  font-size: 0.82rem;
  color: var(--primary);
  background: var(--primary-soft);
  padding: 0.5rem 0.75rem;
  border-radius: 9px;
  text-align: center;
}

.confirm-actions {
  display: flex;
  gap: 0.65rem;
}

.btn-secondary,
.btn-submit-final,
.btn-primary {
  flex: 1;
  min-height: 44px;
  border-radius: 10px;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid transparent;
  padding: 0.5rem 1rem;
}

.btn-secondary {
  background: var(--bg-surface);
  border-color: var(--border-medium);
  color: var(--text-primary);
}

.btn-submit-final,
.btn-primary {
  background: var(--success);
  color: #ffffff;
}

/* Submitted Ticket View */
.submitted-stage {
  padding: 2rem 1.5rem;
  display: flex;
  justify-content: center;
}

.submitted-card {
  width: 100%;
  max-width: 540px;
  background: var(--bg-surface);
  border: 1px solid var(--success-border);
  border-top: 4px solid var(--success);
  border-radius: 18px;
  padding: 1.6rem;
  text-align: center;
  box-shadow: var(--shadow-md);
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.submitted-badge {
  align-self: center;
  background: var(--success-soft);
  color: var(--success);
  font-size: 0.76rem;
  font-weight: 700;
  padding: 0.25rem 0.75rem;
  border-radius: var(--radius-full);
}

.submitted-ref {
  font-size: 1.6rem;
  font-weight: 800;
  color: var(--text-primary);
}

.submitted-dept {
  font-size: 0.88rem;
  color: var(--text-secondary);
}

.submitted-summary {
  text-align: left;
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 12px;
  padding: 0.9rem 1rem;
  font-size: 0.86rem;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.submitted-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-top: 0.25rem;
}
</style>
