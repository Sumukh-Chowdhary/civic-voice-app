<template>
  <div class="voice-controls">
    <button
      type="button"
      class="vc-mic"
      :class="{ listening }"
      :disabled="!supported"
      :title="listening ? 'Stop listening' : 'Speak'"
      @click="toggle"
    >
      <span v-if="!listening">🎤</span><span v-else>■</span>
    </button>
    <button type="button" class="vc-speak" :title="'Speak last reply'" @click="$emit('repeat')">🔊</button>
    <button type="button" class="vc-stop" title="Stop speaking" @click="$emit('stop')">⏹</button>
    <span class="vc-status">{{ listening ? 'Listening…' : (supported ? 'Voice ready' : 'Voice unsupported') }}</span>
  </div>
</template>

<script setup>
import { onUnmounted, ref } from 'vue'

const props = defineProps({
  language: { type: String, default: 'en' },
})
const emit = defineEmits(['transcript', 'start', 'end', 'repeat', 'stop'])

const listening = ref(false)
const supported = ref(
  typeof window !== 'undefined' && !!(window.SpeechRecognition || window.webkitSpeechRecognition),
)
let rec = null

function speechLang() {
  if (props.language === 'te') return 'te-IN'
  if (props.language === 'hi') return 'hi-IN'
  return 'en-IN'
}

function toggle() {
  if (listening.value) return stop()
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRec) return
  try {
    rec = new SpeechRec()
    rec.continuous = false
    rec.interimResults = false
    rec.lang = speechLang()
    rec.onresult = (e) => {
      const spoken = e.results?.[0]?.[0]?.transcript || ''
      emit('transcript', spoken)
    }
    rec.onerror = () => { listening.value = false; emit('end') }
    rec.onend = () => { listening.value = false; emit('end') }
    rec.start()
    listening.value = true
    emit('start')
  } catch {
    listening.value = false
  }
}

function stop() {
  listening.value = false
  if (rec) { try { rec.stop() } catch { /* noop */ } rec = null }
}

onUnmounted(stop)
</script>

<style scoped>
.voice-controls { display: flex; align-items: center; gap: 0.4rem; }
.vc-mic, .vc-speak, .vc-stop { border: 1px solid var(--border-light, #e2e8f0); background: #fff; border-radius: 999px; width: 34px; height: 34px; cursor: pointer; font-size: 0.95rem; }
.vc-mic.listening { background: #ef4444; color: #fff; border-color: #ef4444; }
.vc-mic:disabled { opacity: 0.5; cursor: not-allowed; }
.vc-status { font-size: 0.7rem; color: var(--text-muted, #64748b); }
</style>
