<template>
  <div class="settings-backdrop" role="dialog" aria-modal="true" aria-labelledby="settings-title" @click.self="onBackdrop">
    <div class="settings-card">
      <div class="settings-head">
        <div>
          <h2 id="settings-title">
            {{ onboarding ? 'Choose Your Languages' : 'Language & Voice Settings' }}
          </h2>
          <p v-if="onboarding" class="head-sub">
            Select one or multiple languages below, or tap the mic to choose by voice.
          </p>
        </div>
        <button v-if="!onboarding" type="button" class="btn-close" aria-label="Close settings" @click="$emit('close')">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <line x1="18" y1="6" x2="6" y2="18" />
            <line x1="6" y1="6" x2="18" y2="18" />
          </svg>
        </button>
      </div>

      <div class="settings-body">
        <!-- Creative Multi-Language Interactive List -->
        <div class="lang-section">
          <div class="section-header-row">
            <span class="section-label">Voice Languages (Select one or both)</span>
            <button
              v-if="speakFn"
              type="button"
              class="btn-speak-all"
              @click="readAllLanguages"
            >
              {{ isReadingList ? 'Speaking...' : 'Read List Aloud' }}
            </button>
          </div>

          <div class="lang-list">
            <div
              v-for="item in LANGUAGE_ITEMS"
              :key="item.code"
              class="lang-row"
              :class="{
                selected: selectedVoiceLangs.includes(item.code),
                speaking: speakingLangCode === item.code,
              }"
              @click="toggleVoiceLang(item.code)"
            >
              <div class="row-left">
                <input
                  type="checkbox"
                  :checked="selectedVoiceLangs.includes(item.code)"
                  class="row-check"
                  @click.stop="toggleVoiceLang(item.code)"
                />
                <div>
                  <div class="row-title">{{ item.label }}</div>
                  <div class="row-sub">{{ item.samplePrompt }}</div>
                </div>
              </div>
              <button
                v-if="speakFn"
                type="button"
                class="btn-row-speaker"
                title="Listen"
                @click.stop="speakSingleLang(item)"
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                  <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
                </svg>
              </button>
            </div>
          </div>
        </div>

        <!-- Website Display Language -->
        <div class="lang-section">
          <div class="section-label">Website Display Language</div>
          <div class="lang-options">
            <button
              type="button"
              class="lang-opt"
              :class="{ active: localDisplayLang === 'en' }"
              @click="localDisplayLang = 'en'"
            >
              English
            </button>
            <button
              type="button"
              class="lang-opt"
              :class="{ active: localDisplayLang === 'te' }"
              @click="localDisplayLang = 'te'"
            >
              తెలుగు (Telugu)
            </button>
          </div>
        </div>

        <!-- Global Voice Language Toggle -->
        <label class="toggle-row">
          <div>
            <div class="toggle-title">Turn on Global Voice Language</div>
            <div class="toggle-sub">
              Always use your primary voice language without asking again in forms.
            </div>
          </div>
          <input v-model="localAlwaysPrefer" type="checkbox" class="toggle-checkbox" />
        </label>

        <!-- Voice Command Bar inside Onboarding / Settings -->
        <div class="voice-cmd-bar">
          <span class="cmd-hint">
            {{ isListening ? 'Listening... Say "English", "Telugu", "Both", or "Save"' : 'Or tap mic & say "English", "Telugu", "Both", or "Save"' }}
          </span>
          <button
            type="button"
            class="btn-mini-mic"
            :class="{ active: isListening }"
            aria-label="Use voice command"
            @click="toggleVoiceCmd"
          >
            <svg v-if="!isListening" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
              <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
              <line x1="12" y1="19" x2="12" y2="23" />
            </svg>
            <svg v-else width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
              <rect x="6" y="6" width="12" height="12" rx="2" />
            </svg>
          </button>
        </div>
      </div>

      <div class="settings-footer">
        <button v-if="!onboarding" type="button" class="btn-cancel" @click="$emit('close')">Cancel</button>
        <button type="button" class="btn-save" @click="save">
          {{ onboarding ? 'Save & Continue →' : 'Save Settings' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref } from 'vue'

const LANGUAGE_ITEMS = [
  {
    code: 'en',
    label: 'English',
    samplePrompt: 'Choose English for voice reporting and read-aloud.',
  },
  {
    code: 'te',
    label: 'తెలుగు (Telugu)',
    samplePrompt: 'తెలుగులో మాట్లాడి ఫిర్యాదు చేయడానికి తెలుగును ఎంచుకోండి.',
  },
]

const props = defineProps({
  onboarding: { type: Boolean, default: false },
  displayLang: { type: String, default: 'en' },
  alwaysPrefer: { type: Boolean, default: false },
  preferredLang: { type: String, default: 'en' },
  speakFn: { type: Function, default: null },
  stopSpeakFn: { type: Function, default: null },
})

const emit = defineEmits(['close', 'save'])

const localDisplayLang = ref(props.displayLang === 'te' ? 'te' : 'en')
const localAlwaysPrefer = ref(props.alwaysPrefer)
const selectedVoiceLangs = ref([props.preferredLang === 'te' ? 'te' : 'en'])
const speakingLangCode = ref('')
const isReadingList = ref(false)
const isListening = ref(false)

let speechRec = null
let cancelled = false

function toggleVoiceLang(code) {
  const idx = selectedVoiceLangs.value.indexOf(code)
  if (idx !== -1) {
    if (selectedVoiceLangs.value.length > 1) {
      selectedVoiceLangs.value.splice(idx, 1)
    }
  } else {
    selectedVoiceLangs.value.push(code)
  }
  if (selectedVoiceLangs.value.length === 1) {
    localDisplayLang.value = selectedVoiceLangs.value[0]
  }
}

async function speakSingleLang(item) {
  if (!props.speakFn) return
  speakingLangCode.value = item.code
  await props.speakFn({ text: item.samplePrompt, language: item.code })
  speakingLangCode.value = ''
}

async function readAllLanguages() {
  if (!props.speakFn || isReadingList.value) return
  isReadingList.value = true
  for (const item of LANGUAGE_ITEMS) {
    if (cancelled) break
    speakingLangCode.value = item.code
    await props.speakFn({ text: item.samplePrompt, language: item.code })
  }
  speakingLangCode.value = ''
  isReadingList.value = false
}

function toggleVoiceCmd() {
  if (isListening.value) {
    stopVoiceCmd()
    return
  }
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRec) return
  try {
    speechRec = new SpeechRec()
    speechRec.continuous = false
    speechRec.interimResults = false
    speechRec.lang = 'en-IN'
    speechRec.onresult = (e) => {
      const spoken = (e.results?.[0]?.[0]?.transcript || '').toLowerCase()
      isListening.value = false
      if (spoken.includes('both') || spoken.includes('all') || spoken.includes('రెండు')) {
        selectedVoiceLangs.value = ['en', 'te']
        localAlwaysPrefer.value = false
      } else if (spoken.includes('telugu') || spoken.includes('తెలుగు')) {
        selectedVoiceLangs.value = ['te']
        localDisplayLang.value = 'te'
        localAlwaysPrefer.value = true
      } else if (spoken.includes('english')) {
        selectedVoiceLangs.value = ['en']
        localDisplayLang.value = 'en'
        localAlwaysPrefer.value = true
      }
      if (spoken.includes('save') || spoken.includes('continue') || spoken.includes('done')) {
        save()
      }
    }
    speechRec.onerror = () => { isListening.value = false }
    speechRec.onend = () => { isListening.value = false }
    speechRec.start()
    isListening.value = true
  } catch {
    isListening.value = false
  }
}

function stopVoiceCmd() {
  isListening.value = false
  if (speechRec) {
    try { speechRec.stop() } catch { /* ignore */ }
    speechRec = null
  }
}

function onBackdrop() {
  if (!props.onboarding) emit('close')
}

function save() {
  cancelled = true
  props.stopSpeakFn?.()
  stopVoiceCmd()
  const primary = selectedVoiceLangs.value[0] || localDisplayLang.value
  // If user chose multiple languages, keep alwaysPrefer off so auto-detect works across both
  const effectiveAlways = selectedVoiceLangs.value.length > 1 ? false : localAlwaysPrefer.value
  emit('save', {
    displayLang: localDisplayLang.value,
    alwaysPrefer: effectiveAlways,
    preferredLang: primary,
  })
}

onMounted(() => {
  if (props.onboarding) {
    readAllLanguages()
  }
})

onUnmounted(() => {
  cancelled = true
  stopVoiceCmd()
  props.stopSpeakFn?.()
})
</script>

<style scoped>
.settings-backdrop {
  position: fixed;
  inset: 0;
  z-index: 120;
  background: rgba(15, 23, 42, 0.52);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
}

.settings-card {
  width: 100%;
  max-width: 520px;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-top: 4px solid var(--primary);
  border-radius: 18px;
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}

.settings-head {
  padding: 1rem 1.35rem;
  border-bottom: 1px solid var(--border-light);
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.75rem;
}

.settings-head h2 {
  font-size: 1.08rem;
  font-weight: 700;
  color: var(--text-primary);
}

.head-sub {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin-top: 0.2rem;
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
  flex-shrink: 0;
}

.settings-body {
  padding: 1.15rem 1.35rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.section-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.45rem;
}

.section-label {
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-muted);
  margin-bottom: 0.4rem;
}

.section-header-row .section-label {
  margin-bottom: 0;
}

.btn-speak-all {
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary);
  font-size: 0.74rem;
  font-weight: 600;
  padding: 0.22rem 0.65rem;
  border-radius: var(--radius-full);
  cursor: pointer;
}

.lang-list {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
}

.lang-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.7rem 0.85rem;
  border-radius: 12px;
  border: 1.5px solid var(--border-light);
  background: var(--bg-page);
  cursor: pointer;
  transition: all 0.16s var(--ease-smooth);
}

.lang-row.selected {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.lang-row.speaking {
  border-color: var(--gold);
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.18);
}

.row-left {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.row-check {
  width: 18px;
  height: 18px;
  accent-color: var(--primary);
  cursor: pointer;
}

.row-title {
  font-size: 0.9rem;
  font-weight: 700;
  color: var(--text-primary);
}

.row-sub {
  font-size: 0.76rem;
  color: var(--text-muted);
}

.btn-row-speaker {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  border: 1px solid var(--border-light);
  background: var(--bg-surface);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
}

.lang-options {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.65rem;
}

.lang-opt {
  min-height: 42px;
  border-radius: 10px;
  border: 1.5px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
}

.lang-opt.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--btn-bevel);
}

.toggle-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.8rem 0.95rem;
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 12px;
  cursor: pointer;
}

.toggle-title {
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--text-primary);
}

.toggle-sub {
  font-size: 0.76rem;
  color: var(--text-muted);
  margin-top: 0.15rem;
}

.toggle-checkbox {
  width: 20px;
  height: 20px;
  accent-color: var(--primary);
  margin-top: 0.15rem;
  cursor: pointer;
  flex-shrink: 0;
}

.voice-cmd-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.55rem 0.85rem;
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 12px;
}

.cmd-hint {
  font-size: 0.78rem;
  color: var(--text-secondary);
}

.btn-mini-mic {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  border: 2px solid #fef9c3;
  background: linear-gradient(145deg, #f59e0b 0%, #d97706 45%, #1e40af 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
}

.btn-mini-mic.active {
  background: var(--danger);
  border-color: #fecaca;
}

.settings-footer {
  padding: 0.85rem 1.35rem;
  border-top: 1px solid var(--border-light);
  background: var(--bg-page);
  display: flex;
  justify-content: flex-end;
  gap: 0.65rem;
}

.btn-cancel,
.btn-save {
  min-height: 42px;
  padding: 0.45rem 1.2rem;
  border-radius: 10px;
  font-size: 0.86rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-cancel {
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-secondary);
}

.btn-save {
  border: none;
  background: var(--primary);
  color: #ffffff;
  box-shadow: var(--btn-bevel);
}
</style>
