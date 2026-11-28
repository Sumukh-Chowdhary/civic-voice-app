<template>
  <div class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="raise-modal-title" @click.self="$emit('close')">
    <div class="modal-shell" :class="expanded ? 'is-expanded' : 'is-compact'">
      <!-- Modal Header -->
      <header class="modal-header">
        <div>
          <h2 id="raise-modal-title" class="modal-title">Raise a Civic Complaint</h2>
          <p v-if="expanded" class="modal-sub">Speak or type in Telugu, Hindi, English, or mixed speech.</p>
        </div>
        <div class="modal-header-actions">
          <template v-if="expanded">
            <button type="button" class="btn-subtle" @click="$emit('toggle-voice')">
              {{ voiceOutputEnabled ? 'Voice Replies: On' : 'Voice Replies: Off' }}
            </button>
            <button type="button" class="btn-subtle" @click="onReset">
              New Session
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

      <!-- INITIAL SIMPLE LAUNCH VIEW -->
      <div v-if="!expanded" class="launch-stage">
        <div class="launch-center">
          <div class="mic-halo-wrap large">
            <div class="mic-halo" />
            <div class="mic-halo delay" />
            <button
              type="button"
              class="shining-mic-btn large"
              aria-label="Tap microphone to speak"
              @click="startByVoice"
            >
              <span class="mic-sheen" aria-hidden="true" />
              <svg
                width="42"
                height="42"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="23" />
                <line x1="8" y1="23" x2="16" y2="23" />
              </svg>
            </button>
          </div>
          <p class="launch-hint">Tap the microphone to speak your complaint</p>
        </div>

        <div class="launch-bottom">
          <button type="button" class="btn-manual-bar" @click="startManually">
            Fill out Form manually
          </button>
        </div>
      </div>

      <!-- EXPANDED WIDE PROGRESSIVE CHAT VIEW -->
      <template v-else>
        <div class="modal-toolbar">
          <div class="toolbar-top">
            <StageStepper :stage="stage" class="stepper-flex" />
            <div class="lang-pills" role="group" aria-label="Language selection">
              <button
                v-for="opt in languages"
                :key="opt.code"
                type="button"
                class="lang-pill"
                :class="{ active: selectedLang === opt.code }"
                @click="$emit('update:selectedLang', opt.code)"
              >
                {{ opt.label }}
              </button>
            </div>
          </div>

          <!-- Progressive Live Summary Strip (replaces bulky side panel) -->
          <div class="progress-strip">
            <div class="strip-item" :class="{ filled: Boolean(draft.category), waiting: stage === 'START' || stage === 'CONFIRM_ISSUE' }">
              <span class="strip-k">Issue</span>
              <span class="strip-v">{{ draft.category || 'Pending' }}</span>
            </div>
            <div class="strip-item" :class="{ filled: Boolean(draft.department) }">
              <span class="strip-k">Department</span>
              <span class="strip-v">{{ draft.department || 'Auto-assigned' }}</span>
            </div>
            <div class="strip-item" :class="{ filled: Boolean(draft.location), waiting: stage === 'ASK_LOCATION' }">
              <span class="strip-k">Location</span>
              <span class="strip-v">{{ draft.location || 'Pending' }}</span>
            </div>
            <div class="strip-item" :class="{ filled: Boolean(draft.duration), waiting: stage === 'ASK_DURATION' }">
              <span class="strip-k">Duration</span>
              <span class="strip-v">{{ draft.duration || 'Pending' }}</span>
            </div>
            <div class="strip-item" :class="{ filled: Boolean(draft.details), waiting: stage === 'ASK_DETAILS' }">
              <span class="strip-k">Details</span>
              <span class="strip-v">{{ draft.details || 'Optional' }}</span>
            </div>
          </div>
        </div>

        <!-- Full-Width Clean Chat Pane -->
        <section class="chat-workspace">
          <div v-if="noticeBanner" class="notice-banner">
            <span>{{ noticeBanner }}</span>
            <button type="button" class="notice-close" @click="$emit('clear-notice')">×</button>
          </div>

          <!-- Ticket Created Banner -->
          <div v-if="submittedComplaint" class="ticket-banner">
            <div class="ticket-info">
              <span class="ticket-badge">Ticket Created</span>
              <strong class="ticket-id">{{ submittedComplaint.reference_id }}</strong>
              <span class="ticket-meta">
                {{ submittedComplaint.category }} · {{ submittedComplaint.department }}
              </span>
            </div>
            <div class="ticket-btns">
              <button type="button" class="btn-ticket-copy" @click="copyRef(submittedComplaint.reference_id)">
                {{ copied ? 'Copied' : 'Copy ID' }}
              </button>
              <button type="button" class="btn-ticket-view" @click="$emit('open-tracker')">
                View in My Complaints
              </button>
            </div>
          </div>

          <!-- Scrollable Chat Thread -->
          <div ref="threadRef" class="chat-thread">
            <div
              v-for="msg in messages"
              :key="msg.id"
              class="msg-row"
              :class="msg.role === 'user' ? 'is-user' : 'is-bot'"
            >
              <div class="msg-bubble">
                <div class="msg-meta">
                  <span>{{ msg.role === 'user' ? 'You' : 'CivicVoice Assistant' }}</span>
                  <span v-if="msg.language" class="msg-lang">{{ formatLang(msg.language) }}</span>
                </div>
                <p class="msg-text">{{ msg.text }}</p>
                <div v-if="msg.role === 'bot'" class="msg-actions">
                  <button
                    type="button"
                    class="btn-replay"
                    @click="$emit('replay', msg)"
                  >
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                      <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                      <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
                    </svg>
                    Replay ({{ formatLang(effectiveLang(msg.language)) }})
                  </button>
                </div>
              </div>
            </div>

            <div v-if="isListening" class="msg-row is-user">
              <div class="msg-bubble is-live">
                <div class="msg-meta"><span>Listening...</span></div>
                <p class="msg-text">
                  {{ liveTranscript || 'Speak clearly in Telugu, Hindi, English, or Tenglish/Hinglish...' }}
                </p>
              </div>
            </div>

            <div v-if="isProcessing" class="msg-row is-bot">
              <div class="msg-bubble is-thinking">Processing your message...</div>
            </div>
          </div>

          <!-- Quick Confirm / Skip -->
          <div v-if="stage === 'CONFIRM_ISSUE' || stage === 'CONFIRM_SUBMIT'" class="quick-confirm">
            <button
              type="button"
              class="btn-confirm-yes"
              :disabled="isProcessing || isListening"
              @click="$emit('submit-text', 'yes')"
            >
              Yes, Confirm
            </button>
            <button
              type="button"
              class="btn-confirm-no"
              :disabled="isProcessing || isListening"
              @click="$emit('submit-text', 'no')"
            >
              No, Change
            </button>
          </div>

          <div v-else-if="stage === 'ASK_DETAILS'" class="quick-confirm">
            <button
              type="button"
              class="btn-skip"
              :disabled="isProcessing || isListening"
              @click="$emit('submit-text', 'no')"
            >
              Skip (No extra details)
            </button>
          </div>

          <!-- Sample Prompts at START -->
          <div v-if="stage === 'START'" class="samples-row">
            <button
              v-for="sample in samples"
              :key="sample.label"
              type="button"
              class="sample-chip"
              :disabled="isProcessing || isListening"
              @click="$emit('submit-text', sample.text, sample.lang)"
            >
              {{ sample.label }}
            </button>
          </div>

          <!-- Bottom Input Bar with Neat Shining Mic -->
          <form class="composer-bar" @submit.prevent="onTypeSend">
            <input
              ref="typeInputRef"
              v-model="localInput"
              type="text"
              class="type-input"
              :disabled="isProcessing || isListening"
              placeholder="Type your complaint or reply, or tap the mic to speak..."
              aria-label="Type your complaint or reply"
            />
            <button
              type="button"
              class="compact-mic-btn"
              :class="{ active: isListening }"
              :disabled="isProcessing"
              :title="isListening ? 'Stop recording' : 'Speak'"
              :aria-label="isListening ? 'Stop recording' : 'Start voice recording'"
              @click="$emit('toggle-recording')"
            >
              <span class="mic-sheen" aria-hidden="true" />
              <svg
                v-if="!isListening"
                width="20"
                height="20"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.1"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="23" />
                <line x1="8" y1="23" x2="16" y2="23" />
              </svg>
              <svg
                v-else
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="currentColor"
              >
                <rect x="6" y="6" width="12" height="12" rx="2" />
              </svg>
            </button>
            <button
              type="submit"
              class="btn-send"
              :disabled="!localInput.trim() || isProcessing || isListening"
            >
              Send
            </button>
          </form>
        </section>
      </template>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import StageStepper from './StageStepper.vue'

const props = defineProps({
  stage: { type: String, default: 'START' },
  selectedLang: { type: String, default: 'auto' },
  languages: { type: Array, default: () => [] },
  samples: { type: Array, default: () => [] },
  messages: { type: Array, default: () => [] },
  draft: { type: Object, default: () => ({}) },
  submittedComplaint: { type: Object, default: null },
  noticeBanner: { type: String, default: '' },
  isListening: { type: Boolean, default: false },
  isProcessing: { type: Boolean, default: false },
  liveTranscript: { type: String, default: '' },
  voiceOutputEnabled: { type: Boolean, default: true },
})

const emit = defineEmits([
  'close',
  'reset',
  'toggle-voice',
  'toggle-recording',
  'submit-text',
  'replay',
  'open-tracker',
  'clear-notice',
  'update:selectedLang',
])

const expanded = ref(props.messages.length > 1 || Boolean(props.noticeBanner))
const localInput = ref('')
const copied = ref(false)
const threadRef = ref(null)
const typeInputRef = ref(null)

function startByVoice() {
  expanded.value = true
  nextTick(() => {
    if (!props.isListening) {
      emit('toggle-recording')
    }
  })
}

function startManually() {
  expanded.value = true
  nextTick(() => {
    typeInputRef.value?.focus()
  })
}

function onReset() {
  emit('reset')
}

function effectiveLang(msgLang) {
  if (props.selectedLang && props.selectedLang !== 'auto') {
    return props.selectedLang
  }
  return msgLang || 'en'
}

function formatLang(code) {
  if (code === 'te') return 'Telugu'
  if (code === 'hi') return 'Hindi'
  if (code === 'en') return 'English'
  return code || ''
}

function onTypeSend() {
  const txt = localInput.value.trim()
  if (!txt) return
  localInput.value = ''
  emit('submit-text', txt)
}

async function copyRef(refId) {
  try {
    await navigator.clipboard.writeText(refId)
    copied.value = true
    setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch {
    copied.value = false
  }
}

watch(
  () => [props.messages.length, props.isListening, props.isProcessing],
  () => {
    if (props.messages.length > 1 || props.isListening) {
      expanded.value = true
    }
    nextTick(() => {
      if (threadRef.value) {
        threadRef.value.scrollTop = threadRef.value.scrollHeight
      }
    })
  },
)

function handleEsc(e) {
  if (e.key === 'Escape') emit('close')
}

onMounted(() => document.addEventListener('keydown', handleEsc))
onUnmounted(() => document.removeEventListener('keydown', handleEsc))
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
  animation: fade-in 0.2s ease-out;
}

@keyframes fade-in {
  from { opacity: 0; }
  to { opacity: 1; }
}

.modal-shell {
  width: 100%;
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 22px;
  box-shadow: 0 28px 60px -12px rgba(15, 23, 42, 0.32);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: pop-in 0.22s var(--ease-smooth);
}

.modal-shell.is-compact {
  max-width: 780px;
  min-height: 480px;
}

.modal-shell.is-expanded {
  max-width: 1160px;
  height: 90vh;
}

@keyframes pop-in {
  from {
    opacity: 0;
    transform: translateY(10px) scale(0.985);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.modal-header {
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-light);
  padding: 0.9rem 1.35rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}

.modal-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-primary);
}

.modal-sub {
  font-size: 0.82rem;
  color: var(--text-muted);
}

.modal-header-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-subtle {
  min-height: 36px;
  padding: 0.35rem 0.8rem;
  border-radius: 9px;
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-subtle:hover {
  background: var(--bg-muted);
  color: var(--text-primary);
}

.btn-close {
  width: 36px;
  height: 36px;
  border-radius: 9px;
  border: 1px solid var(--border-light);
  background: var(--bg-muted);
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.btn-close:hover {
  background: var(--danger-soft);
  color: var(--danger);
  border-color: var(--danger-border);
}

/* Initial Simple Launch Stage */
.launch-stage {
  flex: 1;
  background: radial-gradient(circle at 50% 44%, #fef9c3 0%, #eff6ff 38%, #ffffff 78%);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 2.5rem 1.5rem 2rem;
  min-height: 410px;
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

/* Large Shining Mic on Launch */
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
  background: radial-gradient(
    circle,
    rgba(253, 224, 71, 0.65) 0%,
    rgba(245, 158, 11, 0.32) 45%,
    rgba(245, 158, 11, 0) 74%
  );
  pointer-events: none;
  animation: gentle-glow 2.2s infinite ease-in-out;
}

.mic-halo.delay {
  inset: -16px;
  background: conic-gradient(
    from 0deg,
    rgba(253, 224, 71, 0.0) 0deg,
    rgba(253, 224, 71, 0.38) 45deg,
    rgba(253, 224, 71, 0.0) 90deg,
    rgba(250, 204, 21, 0.34) 180deg,
    rgba(253, 224, 71, 0.0) 240deg,
    rgba(245, 158, 11, 0.35) 310deg,
    rgba(253, 224, 71, 0.0) 360deg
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

.shining-mic-btn.large:hover {
  transform: scale(1.05);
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

/* Expanded Progressive Toolbar */
.modal-toolbar {
  padding: 0.8rem 1.35rem 0.65rem;
  background: var(--bg-page);
  border-bottom: 1px solid var(--border-light);
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.toolbar-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.stepper-flex {
  flex: 1 1 520px;
}

.lang-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
}

.lang-pill {
  min-height: 36px;
  padding: 0.32rem 0.85rem;
  border-radius: var(--radius-full);
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.lang-pill.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--btn-bevel);
}

/* Progressive Summary Strip */
.progress-strip {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 0.5rem;
}

@media (max-width: 780px) {
  .progress-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.strip-item {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 10px;
  padding: 0.42rem 0.7rem;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.strip-item.waiting {
  border-color: var(--primary-border);
  background: var(--primary-soft);
}

.strip-item.filled {
  border-color: var(--success-border);
  background: var(--success-soft);
}

.strip-k {
  font-size: 0.66rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-muted);
}

.strip-v {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Full-Width Chat Workspace */
.chat-workspace {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: var(--bg-surface);
}

.notice-banner {
  background: var(--warning-soft);
  border-bottom: 1px solid var(--warning-border);
  color: #92400e;
  padding: 0.55rem 1.25rem;
  font-size: 0.82rem;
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

.ticket-banner {
  background: var(--success-soft);
  border-bottom: 1px solid var(--success-border);
  padding: 0.7rem 1.35rem;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
}

.ticket-info {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem;
}

.ticket-badge {
  background: var(--success);
  color: #ffffff;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.2rem 0.6rem;
  border-radius: var(--radius-full);
}

.ticket-id {
  font-size: 1rem;
  color: var(--text-primary);
}

.ticket-meta {
  font-size: 0.82rem;
  color: var(--text-secondary);
}

.ticket-btns {
  display: flex;
  gap: 0.5rem;
}

.btn-ticket-copy,
.btn-ticket-view {
  min-height: 34px;
  padding: 0.3rem 0.8rem;
  border-radius: 8px;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-ticket-copy {
  background: #ffffff;
  border: 1px solid var(--success-border);
  color: var(--text-primary);
}

.btn-ticket-view {
  background: var(--success);
  border: none;
  color: #ffffff;
}

.chat-thread {
  flex: 1;
  min-height: 0;
  padding: 1.15rem 1.35rem;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  overflow-y: auto;
  background: #fcfdff;
}

.msg-row {
  display: flex;
}

.msg-row.is-user {
  justify-content: flex-end;
}

.msg-row.is-bot {
  justify-content: flex-start;
}

.msg-bubble {
  max-width: 72%;
  padding: 0.78rem 1.05rem;
  border-radius: 14px;
  border: 1px solid var(--border-light);
  background: var(--bg-surface);
  box-shadow: var(--shadow-sm);
}

.msg-row.is-user .msg-bubble {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.msg-row.is-user .msg-bubble.is-live {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.msg-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.65rem;
  font-size: 0.72rem;
  font-weight: 700;
  opacity: 0.82;
  margin-bottom: 0.25rem;
}

.msg-lang {
  background: rgba(15, 23, 42, 0.08);
  padding: 0.1rem 0.45rem;
  border-radius: var(--radius-full);
}

.msg-row.is-user .msg-lang {
  background: rgba(255, 255, 255, 0.2);
}

.msg-text {
  font-size: 0.92rem;
  white-space: pre-line;
  word-break: break-word;
}

.msg-actions {
  margin-top: 0.4rem;
  display: flex;
  justify-content: flex-end;
}

.btn-replay {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  background: var(--bg-muted);
  border: 1px solid var(--border-light);
  color: var(--text-secondary);
  font-size: 0.74rem;
  font-weight: 600;
  padding: 0.22rem 0.6rem;
  border-radius: 7px;
  cursor: pointer;
}

.btn-replay:hover {
  background: var(--primary-soft);
  color: var(--primary);
}

.is-thinking {
  font-size: 0.86rem;
  color: var(--text-muted);
  font-style: italic;
}

.quick-confirm {
  display: flex;
  gap: 0.65rem;
  padding: 0.65rem 1.35rem;
  background: var(--bg-page);
  border-top: 1px solid var(--border-light);
}

.btn-confirm-yes,
.btn-confirm-no,
.btn-skip {
  flex: 1;
  min-height: 42px;
  border-radius: 10px;
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid transparent;
}

.btn-confirm-yes {
  background: var(--success);
  color: #ffffff;
}

.btn-confirm-no {
  background: var(--bg-surface);
  border-color: var(--danger-border);
  color: var(--danger);
}

.btn-skip {
  background: var(--bg-surface);
  border-color: var(--border-medium);
  color: var(--text-primary);
}

.samples-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  padding: 0.6rem 1.35rem;
  background: var(--bg-page);
  border-top: 1px solid var(--border-light);
}

.sample-chip {
  min-height: 32px;
  padding: 0.25rem 0.7rem;
  border-radius: var(--radius-full);
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 0.76rem;
  font-weight: 500;
  cursor: pointer;
}

.sample-chip:hover:not(:disabled) {
  border-color: var(--primary);
  background: var(--primary-soft);
  color: var(--primary);
}

/* Bottom Composer Bar with Compact Shining Mic */
.composer-bar {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.85rem 1.35rem;
  border-top: 1px solid var(--border-light);
  background: var(--bg-surface);
}

.type-input {
  flex: 1;
  min-height: 46px;
  padding: 0.6rem 1rem;
  border-radius: 12px;
  border: 1px solid var(--border-medium);
  background: var(--bg-page);
  color: var(--text-primary);
  font-size: 0.9rem;
}

.type-input:focus {
  background: var(--bg-surface);
  border-color: var(--primary);
}

.compact-mic-btn {
  position: relative;
  width: 46px;
  height: 46px;
  border-radius: 50%;
  border: 2px solid #fef9c3;
  background: linear-gradient(145deg, #f59e0b 0%, #d97706 45%, #1e40af 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  overflow: hidden;
  flex-shrink: 0;
  box-shadow:
    0 4px 12px rgba(245, 158, 11, 0.35),
    0 0 14px rgba(253, 224, 71, 0.55);
}

.compact-mic-btn:hover:not(:disabled) {
  transform: scale(1.06);
}

.compact-mic-btn.active {
  background: linear-gradient(145deg, #ef4444 0%, #dc2626 100%);
  border-color: #fecaca;
  box-shadow: 0 0 0 4px rgba(220, 38, 38, 0.2);
}

.btn-send {
  min-height: 46px;
  padding: 0 1.35rem;
  border-radius: 12px;
  border: none;
  background: var(--primary);
  color: #ffffff;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  box-shadow: var(--btn-bevel);
}

.btn-send:disabled {
  background: var(--bg-subtle);
  color: var(--text-muted);
  box-shadow: none;
  cursor: not-allowed;
}
</style>
