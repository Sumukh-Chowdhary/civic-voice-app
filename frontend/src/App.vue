<template>
  <div class="voice-app">
    <div class="card">
      <div class="header">
        <div class="logo">🏛️ CivicVoice</div>
        <h1 class="prompt-main">
          "Tell us what problem you are facing.<br />You can speak in your preferred language."
        </h1>
        <div class="prompt-sub">
          <span>తెలుగు: "మీ సమస్యను చెప్పండి. మీరు మీ భాషలో మాట్లాడవచ్చు."</span>
          <span>हिन्दी: "अपनी समस्या बताएं। आप अपनी भाषा में बोल सकते हैं।"</span>
        </div>
      </div>

      <!-- 1-Click Language Tabs -->
      <div class="lang-tabs-container">
        <span class="lang-label">Select Your Language:</span>
        <div class="lang-tabs">
          <button 
            class="lang-tab" 
            :class="{ active: currentLang === 'te-IN' }" 
            @click="setLanguage('te-IN')"
          >
            🇮🇳 తెలుగు (Telugu)
          </button>
          <button 
            class="lang-tab" 
            :class="{ active: currentLang === 'hi-IN' }" 
            @click="setLanguage('hi-IN')"
          >
            🇮🇳 हिन्दी (Hindi)
          </button>
          <button 
            class="lang-tab" 
            :class="{ active: currentLang === 'en-IN' }" 
            @click="setLanguage('en-IN')"
          >
            🇬🇧 English
          </button>
          <button 
            class="lang-tab" 
            :class="{ active: currentLang === 'mixed' }" 
            @click="setLanguage('mixed')"
          >
            🌐 Tenglish / Hinglish
          </button>
        </div>
        <div class="lang-hint">
          <span v-if="currentLang === 'te-IN'">
            🇮🇳 <strong>తెలుగు మైక్రోఫోన్ సిద్ధంగా ఉంది.</strong> మాట్లాడండి (మధ్యలో ఆగినా మళ్లీ మాట్లాడవచ్చు)!
          </span>
          <span v-else-if="currentLang === 'hi-IN'">
            🇮🇳 <strong>हिन्दी माइक्रोफ़ोन चालू है।</strong> बोलें (रुक-रुक कर बोलने पर भी रिकॉर्ड होगा)!
          </span>
          <span v-else-if="currentLang === 'mixed'">
            🌐 <strong>Tenglish / Hinglish:</strong> Speak mixed words (e.g. "chettha clean cheyaledu")
          </span>
          <span v-else>
            🇬🇧 <strong>English Microphone Active.</strong> You can pause and resume speaking freely!
          </span>
        </div>
      </div>

      <!-- Central Microphone -->
      <div class="mic-container">
        <div class="pulse-wrapper" :class="{ 'is-listening': isListening }">
          <div class="pulse-ring"></div>
          <button 
            class="mic-btn" 
            :class="{ active: isListening }"
            @click="toggleListening"
            :title="isListening ? 'Click to stop' : 'Click to speak'"
          >
            <span class="mic-icon">{{ isListening ? '⏹️' : '🎙️' }}</span>
          </button>
        </div>

        <div class="status-text">
          <span v-if="isListening">
            <span class="red-dot"></span> Listening in <strong>{{ langName }}</strong>... Pause & resume anytime!
          </span>
          <span v-else-if="isProcessing">
            ⚙️ Translating speech & identifying problem...
          </span>
          <span v-else>
            👆 Tap the microphone and speak your problem
          </span>
        </div>

        <div v-if="isListening" class="sound-wave">
          <span class="bar" style="animation-delay: 0.1s"></span>
          <span class="bar" style="animation-delay: 0.25s"></span>
          <span class="bar" style="animation-delay: 0.15s"></span>
          <span class="bar" style="animation-delay: 0.35s"></span>
          <span class="bar" style="animation-delay: 0.2s"></span>
        </div>
      </div>

      <!-- Results: Transcribed Voice + English Translation + Identified Issue -->
      <div class="result-section">
        <!-- 1. Spoken voice continuous text -->
        <div class="box">
          <div class="box-header">
            <span>🗣️ Spoken Voice (Continuous Speech-to-Text):</span>
            <span v-if="detectedLang" class="lang-badge">{{ detectedLang }}</span>
          </div>
          <div class="box-content">
            {{ transcribedText || 'Waiting for voice input... Tap microphone and start speaking!' }}
          </div>
        </div>

        <!-- 2. English Translation -->
        <div v-if="translation" class="box box-translation">
          <div class="box-header">
            <span>🌐 English Translation:</span>
          </div>
          <div class="box-content">
            {{ translation }}
          </div>
        </div>

        <!-- 3. Identified Civic Issue -->
        <div v-if="identifiedIssue" class="box box-issue">
          <div class="issue-icon">{{ identifiedIssue.category_icon || '📋' }}</div>
          <div>
            <div class="issue-title">{{ identifiedIssue.category_name }}</div>
            <div class="issue-sub">
              Duration: {{ identifiedIssue.duration || 'recent' }} | Location: {{ identifiedIssue.location || 'locality' }}
            </div>
          </div>
        </div>
      </div>

      <!-- Quick sample test buttons -->
      <div class="test-chips">
        <div class="chips-title">🧪 Quick Voice Simulation:</div>
        <button class="chip-btn" @click="simulateVoice('మా కాలనీలో చెత్త కుప్పలు పేరుకుపోయాయి నాలుగు రోజులుగా ఎవరూ తీయలేదు', 'te-IN')">
          🇮🇳 Telugu: "మా కాలనీలో చెత్త కుప్పలు పేరుకుపోయాయి నాలుగు రోజులుగా ఎవరూ తీయలేదు"
        </button>
        <button class="chip-btn" @click="simulateVoice('हमारे घर के पास कचरा चार दिन से पड़ा है और कोई उठाने नहीं आया', 'hi-IN')">
          🇮🇳 Hindi: "हमारे घर के पास कचरा चार दिन से पड़ा है और कोई उठाने नहीं आया"
        </button>
        <button class="chip-btn" @click="simulateVoice('There has been garbage near our house for four days and nobody has collected it', 'en-IN')">
          🇬🇧 English: "There has been garbage near our house for four days and nobody has collected it"
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const VOICE_API = 'http://localhost:5001'

const currentLang = ref('en-IN')
const isListening = ref(false)
const isProcessing = ref(false)
const transcribedText = ref('')
const translation = ref('')
const detectedLang = ref('')
const identifiedIssue = ref(null)

let recognition = null
let accumulatedTranscript = ''
let autoRestartTimer = null
let isStarting = false

const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition

const langName = computed(() => {
  if (currentLang.value === 'te-IN') return 'Telugu (తెలుగు)'
  if (currentLang.value === 'hi-IN') return 'Hindi (हिन्दी)'
  return 'English'
})

function setLanguage(code) {
  currentLang.value = code
  if (isListening.value) {
    safeStopRecognition()
    startListening()
  }
}

function createRecognitionInstance() {
  if (!SpeechRec) {
    alert('Web Speech API is not supported in this browser. Please use Chrome, Edge, or Brave.')
    return null
  }

  const rec = new SpeechRec()
  rec.continuous = true
  rec.interimResults = true

  if (currentLang.value === 'te-IN') {
    rec.lang = 'te-IN'
  } else if (currentLang.value === 'hi-IN') {
    rec.lang = 'hi-IN'
  } else {
    rec.lang = 'en-IN'
  }

  rec.onresult = (e) => {
    let interim = ''
    let newFinal = ''

    for (let i = e.resultIndex; i < e.results.length; i++) {
      const item = e.results[i]
      if (item.isFinal) {
        newFinal += item[0].transcript + ' '
      } else {
        interim += item[0].transcript
      }
    }

    if (newFinal) {
      accumulatedTranscript += newFinal
    }

    const fullText = (accumulatedTranscript + ' ' + interim).trim()
    if (fullText) {
      transcribedText.value = fullText
    }
  }

  rec.onerror = (e) => {
    console.warn('Speech error:', e.error)
    if (e.error === 'no-speech') {
      // Normal pause in speech, will auto reconnect seamlessly
      return
    }
  }

  rec.onend = () => {
    // Seamlessly reconnect on pause so subsequent words are never dropped!
    if (isListening.value) {
      clearTimeout(autoRestartTimer)
      autoRestartTimer = setTimeout(() => {
        if (isListening.value) {
          try {
            recognition = createRecognitionInstance()
            recognition.start()
          } catch(err) {
            console.warn('Pause reconnect:', err)
          }
        }
      }, 120)
    }
  }

  return rec
}

function safeStopRecognition() {
  clearTimeout(autoRestartTimer)
  if (recognition) {
    try {
      recognition.abort()
    } catch(err) {}
    recognition = null
  }
}

function startListening() {
  if (isStarting) return
  isStarting = true

  if (!isListening.value) {
    accumulatedTranscript = ''
    transcribedText.value = 'Listening in ' + langName.value + '... Speak freely (pauses supported)!'
    translation.value = ''
    identifiedIssue.value = null
  }

  isListening.value = true
  safeStopRecognition()

  setTimeout(() => {
    recognition = createRecognitionInstance()
    if (recognition) {
      try {
        recognition.start()
      } catch (err) {
        console.warn('Start error:', err)
      }
    }
    isStarting = false
  }, 80)
}

function stopListening() {
  isListening.value = false
  isProcessing.value = true

  safeStopRecognition()

  setTimeout(() => {
    const spoken = transcribedText.value.trim()
    if (spoken && !spoken.startsWith('Listening')) {
      analyzeVoice(spoken)
    } else {
      isProcessing.value = false
    }
  }, 500)
}

function toggleListening() {
  if (isListening.value) {
    stopListening()
  } else {
    startListening()
  }
}

async function analyzeVoice(text) {
  isProcessing.value = true
  try {
    const res = await fetch(`${VOICE_API}/identify-issue`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: text,
        language: currentLang.value
      })
    })

    if (res.ok) {
      const json = await res.json()
      const d = json.data
      identifiedIssue.value = d
      translation.value = d.translation || ''
      detectedLang.value = d.detected_language ? `Detected: ${d.detected_language}` : ''
    }
  } catch (err) {
    console.error('Error connecting to voice service:', err)
  } finally {
    isProcessing.value = false
  }
}

function simulateVoice(sample, lang) {
  setLanguage(lang)
  transcribedText.value = sample
  analyzeVoice(sample)
}
</script>

<style scoped>
.voice-app {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f8fafc;
  padding: 1.5rem;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Noto Sans Telugu', 'Noto Sans Devanagari', sans-serif;
  color: #1e293b;
}

.card {
  width: 100%;
  max-width: 640px;
  background: white;
  border-radius: 20px;
  padding: 2rem;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05);
  border: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.header {
  text-align: center;
}

.logo {
  font-size: 1.3rem;
  font-weight: 800;
  color: #2563eb;
  margin-bottom: 0.25rem;
}

.prompt-main {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  line-height: 1.4;
  margin-bottom: 0.4rem;
}

.prompt-sub {
  font-size: 0.85rem;
  color: #64748b;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.lang-tabs-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.4rem;
  background: #f1f5f9;
  padding: 0.75rem;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
}

.lang-label {
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  color: #64748b;
}

.lang-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  justify-content: center;
  width: 100%;
}

.lang-tab {
  flex: 1;
  min-width: 120px;
  background: white;
  border: 2px solid #cbd5e1;
  padding: 0.5rem 0.6rem;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 700;
  color: #334155;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.3rem;
  transition: all 0.2s;
}

.lang-tab.active {
  background: #2563eb;
  color: white;
  border-color: #1d4ed8;
  box-shadow: 0 4px 10px rgba(37, 99, 235, 0.3);
}

.lang-hint {
  font-size: 0.8rem;
  color: #1e40af;
  font-weight: 600;
}

.mic-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin: 0.5rem 0;
}

.pulse-wrapper {
  position: relative;
  width: 125px;
  height: 125px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.pulse-ring {
  position: absolute;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  background: #dc2626;
  opacity: 0;
  pointer-events: none;
}

.is-listening .pulse-ring {
  animation: ripple 1.5s infinite ease-out;
}

@keyframes ripple {
  0% { transform: scale(0.9); opacity: 0.5; }
  100% { transform: scale(1.6); opacity: 0; }
}

.mic-btn {
  width: 95px;
  height: 95px;
  border-radius: 50%;
  border: 4px solid white;
  background: linear-gradient(135deg, #2563eb, #1d4ed8);
  box-shadow: 0 10px 20px -3px rgba(37, 99, 235, 0.4);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2;
  outline: none;
  transition: all 0.2s ease;
}

.mic-btn.active {
  background: linear-gradient(135deg, #dc2626, #b91c1c);
  box-shadow: 0 10px 20px -3px rgba(220, 38, 38, 0.5);
}

.mic-icon {
  font-size: 2.5rem;
}

.status-text {
  margin-top: 0.75rem;
  font-size: 0.95rem;
  font-weight: 600;
  color: #64748b;
  min-height: 24px;
}

.red-dot {
  width: 9px;
  height: 9px;
  background: #dc2626;
  border-radius: 50%;
  display: inline-block;
  margin-right: 4px;
}

.sound-wave {
  display: flex;
  gap: 5px;
  height: 20px;
  align-items: center;
  margin-top: 0.4rem;
}

.bar {
  width: 4px;
  height: 6px;
  background: #dc2626;
  border-radius: 2px;
  animation: wave 0.8s infinite alternate ease-in-out;
}

@keyframes wave {
  from { height: 4px; }
  to { height: 22px; }
}

.result-section {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 0.9rem 1.15rem;
}

.box-header {
  font-size: 0.75rem;
  font-weight: 800;
  text-transform: uppercase;
  color: #64748b;
  margin-bottom: 0.35rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.lang-badge {
  background: #e2e8f0;
  color: #334155;
  padding: 0.15rem 0.45rem;
  border-radius: 4px;
  font-size: 0.7rem;
}

.box-content {
  font-size: 1.1rem;
  line-height: 1.5;
  color: #0f172a;
}

.box-translation {
  background: #eff6ff;
  border-color: #bfdbfe;
}

.box-translation .box-header {
  color: #1e40af;
}

.box-translation .box-content {
  color: #1e3a8a;
  font-weight: 600;
}

.box-issue {
  background: #f0fdf4;
  border-color: #bbf7d0;
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.issue-icon {
  font-size: 1.8rem;
}

.issue-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: #166534;
}

.issue-sub {
  font-size: 0.8rem;
  color: #15803d;
}

.test-chips {
  border-top: 1px dashed #cbd5e1;
  padding-top: 0.75rem;
}

.chips-title {
  font-size: 0.75rem;
  font-weight: 700;
  color: #64748b;
  margin-bottom: 0.4rem;
}

.chip-btn {
  display: block;
  width: 100%;
  text-align: left;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  padding: 0.45rem 0.75rem;
  border-radius: 6px;
  font-size: 0.82rem;
  color: #334155;
  cursor: pointer;
  margin-bottom: 0.35rem;
  transition: all 0.15s;
}

.chip-btn:hover {
  background: #eff6ff;
  border-color: #93c5fd;
  color: #2563eb;
}
</style>
