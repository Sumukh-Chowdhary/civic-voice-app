<template>
  <section class="tracker">
    <div class="tracker-header">
      <div>
        <h2 class="tracker-title">
          {{ scope === 'mine' ? t(displayLang, 'navMyComplaints') : t(displayLang, 'navAllActive') }}
        </h2>
        <p class="tracker-sub">
          {{
            scope === 'mine'
              ? t(displayLang, 'trackerMineSub')
              : t(displayLang, 'trackerActiveSub')
          }}
        </p>
      </div>
      <div class="header-actions">
        <div class="lang-toggle" role="group" aria-label="Voice language">
          <button
            type="button"
            class="lang-btn"
            :class="{ active: voiceLang === 'en' }"
            @click="voiceLang = 'en'"
          >
            EN
          </button>
          <button
            type="button"
            class="lang-btn"
            :class="{ active: voiceLang === 'te' }"
            @click="voiceLang = 'te'"
          >
            తెలుగు
          </button>
        </div>
        <button class="btn-refresh" type="button" :disabled="loading" @click="loadComplaints">
          {{ loading ? t(displayLang, 'refreshing') : t(displayLang, 'refresh') }}
        </button>
      </div>
    </div>

    <!-- Dynamic Search + Voice Filter Mic + Category Select -->
    <div class="controls-bar">
      <div class="search-box">
        <svg class="search-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="11" cy="11" r="8" />
          <line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>
        <input
          v-model="searchQuery"
          type="search"
          class="search-input"
          :placeholder="isListening ? t(displayLang, 'searchListening') : t(displayLang, 'searchPlaceholder')"
          aria-label="Search complaints"
        />
        <button
          type="button"
          class="btn-voice-search"
          :class="{ active: isListening }"
          :title="isListening ? 'Stop listening' : 'Filter or ask status by voice'"
          aria-label="Filter or ask status by voice"
          @click="toggleVoiceSearch"
        >
          <svg v-if="!isListening" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
            <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
            <line x1="12" y1="19" x2="12" y2="23" />
          </svg>
          <svg v-else width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
            <rect x="6" y="6" width="12" height="12" rx="2" />
          </svg>
        </button>
      </div>

      <select v-model="categoryFilter" class="cat-select" aria-label="Filter by category">
        <option value="All">{{ displayLang === 'te' ? 'అన్ని వర్గాలు' : 'All Categories' }}</option>
        <option v-for="cat in CATEGORIES" :key="cat" :value="cat">{{ cat }}</option>
      </select>

      <button
        v-if="hasActiveFilters"
        type="button"
        class="btn-clear-filters"
        @click="clearFilters"
      >
        {{ displayLang === 'te' ? 'ఫిల్టర్లు క్లియర్' : 'Clear Filters' }}
      </button>
    </div>

    <!-- Status Filter Pills (including Open & Closed/Resolved) -->
    <div class="filter-row">
      <div class="filter-pills" role="group" aria-label="Filter by status">
        <button
          v-for="status in FILTER_OPTIONS"
          :key="status"
          type="button"
          class="filter-pill"
          :class="{ active: statusFilter === status }"
          @click="statusFilter = status"
        >
          {{ statusLabel(status) }}
        </button>
      </div>
      <span class="voice-hint-text">
        {{
          displayLang === 'te'
            ? 'వాయిస్ ద్వారా: "ఓపెన్ చూపించు", "పరిష్కరించబడినవి", "చెత్త", "రోడ్డు", "0001"'
            : 'Voice filters: "Show open", "Closed", "Garbage", "Road", "Water", "0001"'
        }}
      </span>
    </div>

    <div v-if="voiceReplyBanner" class="voice-reply-banner">
      <span>{{ voiceReplyBanner }}</span>
      <button type="button" class="banner-close" @click="voiceReplyBanner = ''">×</button>
    </div>

    <div v-if="error" class="alert-error">
      <span>{{ error }}</span>
      <button class="btn-retry" type="button" @click="loadComplaints">Retry</button>
    </div>

    <div v-if="loading && complaints.length === 0" class="empty-state">
      {{ t(displayLang, 'loadingComplaints') }}
    </div>

    <div v-else-if="filteredComplaints.length === 0" class="empty-state">
      {{ t(displayLang, 'noMatch') }}
    </div>

    <div v-else class="complaints-grid">
      <article
        v-for="item in filteredComplaints"
        :key="item.reference_id"
        class="complaint-card"
      >
        <div class="card-top">
          <div class="ref-group">
            <span class="ref-id">{{ item.reference_id }}</span>
            <span class="lang-tag">{{ formatLang(item.language) }}</span>
          </div>
          <div class="card-top-right">
            <button
              type="button"
              class="btn-card-speak"
              title="Read status aloud"
              aria-label="Read complaint status aloud"
              @click="speakComplaintStatus(item)"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
              </svg>
            </button>
            <span class="status-badge" :class="statusClass(item.status)">
              {{ tStatus(displayLang, item.status) }}
            </span>
          </div>
        </div>

        <div class="card-category">
          <h3 class="cat-name">{{ item.category }}</h3>
          <p class="dept-name">{{ item.department }}</p>
        </div>

        <!-- Compact 4-Step Visual Status Timeline -->
        <div class="status-timeline" aria-label="Status progress">
          <div
            v-for="(step, idx) in STATUSES"
            :key="step"
            class="tl-step"
            :class="{
              done: idx <= statusIndex(item.status),
              current: idx === statusIndex(item.status),
            }"
          >
            <div class="tl-dot" />
            <span class="tl-label">{{ tStatus(displayLang, step) }}</span>
          </div>
        </div>

        <div class="card-details">
          <div class="detail-row">
            <span class="detail-label">{{ t(displayLang, 'locationLbl') }}</span>
            <span class="detail-val">{{ item.location || t(displayLang, 'notSpecified') }}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label">{{ t(displayLang, 'sinceLbl') }}</span>
            <span class="detail-val">{{ item.duration || t(displayLang, 'notSpecified') }}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label">{{ t(displayLang, 'detailsLbl') }}</span>
            <span class="detail-val">{{ item.details || t(displayLang, 'noneProvided') }}</span>
          </div>
        </div>

        <div class="card-footer">
          <span class="created-at">{{ formatDate(item.created_at) }}</span>
          <label class="status-updater">
            <span class="updater-label">{{ t(displayLang, 'updateStatusLbl') }}</span>
            <select
              :value="item.status"
              :disabled="updatingId === item.reference_id"
              @change="onStatusChange(item.reference_id, $event.target.value)"
            >
              <option v-for="s in STATUSES" :key="s" :value="s">{{ tStatus(displayLang, s) }}</option>
            </select>
          </label>
        </div>
      </article>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { fetchComplaints, updateComplaintStatus } from '../api'
import { t, tStatus } from '../i18n'

const props = defineProps({
  scope: { type: String, default: 'mine' },
  displayLang: { type: String, default: 'en' },
  initialLang: { type: String, default: 'en' },
  speakFn: { type: Function, default: null },
})

const STATUSES = ['Submitted', 'Assigned', 'In Progress', 'Resolved']
const FILTER_OPTIONS = ['All', 'Open', 'Submitted', 'Assigned', 'In Progress', 'Resolved']
const CATEGORIES = [
  'Garbage Collection',
  'Blocked Drainage',
  'Damaged Road',
  'Broken Streetlight',
  'Water Supply',
  'Other',
]

const CATEGORY_VOICE_MAP = [
  { cat: 'Garbage Collection', words: ['garbage', 'trash', 'waste', 'rubbish', 'kachra', 'chetha', 'chettha', 'చెత్త'] },
  { cat: 'Blocked Drainage', words: ['drain', 'drainage', 'sewer', 'gutter', 'nala', 'డ్రైనేజీ', 'కాలువ', 'నాలా'] },
  { cat: 'Damaged Road', words: ['road', 'pothole', 'potholes', 'guntha', 'రోడ్డు', 'గుంత'] },
  { cat: 'Broken Streetlight', words: ['streetlight', 'street light', 'lamp', 'light', 'bulb', 'వీధి దీపం', 'దీపం', 'లైట్'] },
  { cat: 'Water Supply', words: ['water', 'tap', 'pipe', 'supply', 'neellu', 'నీళ్లు', 'నీటి', 'నీరు'] },
]

const STATUS_TE = {
  Submitted: 'సమర్పించబడింది',
  Assigned: 'కేటాయించబడింది',
  'In Progress': 'పురోగతిలో ఉంది',
  Resolved: 'పరిష్కరించబడింది',
}

const complaints = ref([])
const loading = ref(false)
const error = ref('')
const searchQuery = ref('')
const statusFilter = ref('All')
const categoryFilter = ref('All')
const updatingId = ref('')
const voiceLang = ref(props.initialLang === 'te' ? 'te' : 'en')
const isListening = ref(false)
const voiceReplyBanner = ref('')

let speechRec = null

const hasActiveFilters = computed(
  () =>
    statusFilter.value !== 'All' ||
    categoryFilter.value !== 'All' ||
    searchQuery.value.trim().length > 0,
)

const filteredComplaints = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  return complaints.value.filter((item) => {
    if (statusFilter.value === 'Open' && item.status === 'Resolved') {
      return false
    }
    if (
      statusFilter.value !== 'All' &&
      statusFilter.value !== 'Open' &&
      item.status !== statusFilter.value
    ) {
      return false
    }
    if (categoryFilter.value !== 'All' && item.category !== categoryFilter.value) {
      return false
    }
    if (!q) return true
    const haystack = [
      item.reference_id,
      item.category,
      item.department,
      item.location,
      item.details,
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase()
    return haystack.includes(q)
  })
})

function statusLabel(status) {
  if (status === 'All') return t(props.displayLang, 'allFilter')
  if (status === 'Open') return props.displayLang === 'te' ? 'ఓపెన్ (యాక్టివ్)' : 'Open'
  return tStatus(props.displayLang, status)
}

function clearFilters() {
  statusFilter.value = 'All'
  categoryFilter.value = 'All'
  searchQuery.value = ''
  voiceReplyBanner.value = ''
}

function statusIndex(status) {
  const idx = STATUSES.indexOf(status)
  return idx === -1 ? 0 : idx
}

function statusClass(status) {
  switch (status) {
    case 'Resolved':
      return 'status-resolved'
    case 'In Progress':
      return 'status-progress'
    case 'Assigned':
      return 'status-assigned'
    default:
      return 'status-submitted'
  }
}

function formatLang(lang) {
  if (lang === 'te') return 'Telugu'
  return 'English'
}

function formatDate(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleString(undefined, {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return iso
  }
}

function speakComplaintStatus(item) {
  const lang = voiceLang.value
  const text =
    lang === 'te'
      ? `ఫిర్యాదు ${item.reference_id}, ${item.location || ''} వద్ద సమస్య, ప్రస్తుత స్థితి ${STATUS_TE[item.status] || item.status}.`
      : `Complaint ${item.reference_id} for ${item.category} at ${item.location || 'your area'} is currently ${item.status}, handled by ${item.department}.`
  voiceReplyBanner.value = text
  props.speakFn?.({ text, language: lang })
}

function handleSpokenQuery(spoken) {
  const raw = spoken.trim()
  if (!raw) return
  if (complaints.value.length === 0) {
    const emptyMsg =
      voiceLang.value === 'te'
        ? 'మీకు ఇంకా ఏ ఫిర్యాదులు లేవు.'
        : 'You have no complaints yet.'
    voiceReplyBanner.value = emptyMsg
    props.speakFn?.({ text: emptyMsg, language: voiceLang.value })
    return
  }
  const lower = raw.toLowerCase()

  // 1. Reset / show all
  if (
    lower.includes('show all') ||
    lower.includes('all complaints') ||
    lower.includes('clear') ||
    lower.includes('reset') ||
    raw.includes('అన్నీ')
  ) {
    clearFilters()
    const msg =
      voiceLang.value === 'te'
        ? `మొత్తం ${filteredComplaints.value.length} ఫిర్యాదులు చూపిస్తోంది.`
        : `Showing all ${filteredComplaints.value.length} complaints.`
    voiceReplyBanner.value = msg
    props.speakFn?.({ text: msg, language: voiceLang.value })
    return
  }

  // 2. Ticket reference ID lookup
  const refMatch = raw.match(/(?:civ[- ]?2026[- ]?)?(\d{4})/i)
  if (refMatch) {
    const code = `CIV-2026-${refMatch[1]}`
    statusFilter.value = 'All'
    categoryFilter.value = 'All'
    searchQuery.value = code
    const found = complaints.value.find((c) => c.reference_id.toUpperCase() === code)
    if (found) {
      speakComplaintStatus(found)
      return
    }
  }

  // 3. Dynamic Status + Category extraction (can combine both!)
  let matchedStatus = null
  if (
    lower.includes('open') ||
    lower.includes('pending') ||
    lower.includes('unresolved') ||
    lower.includes('active') ||
    raw.includes('ఓపెన్') ||
    raw.includes('పెండింగ్')
  ) {
    matchedStatus = 'Open'
  } else if (
    lower.includes('closed') ||
    lower.includes('resolved') ||
    lower.includes('completed') ||
    lower.includes('done') ||
    raw.includes('పరిష్కరించబడిన') ||
    raw.includes('పూర్తయిన')
  ) {
    matchedStatus = 'Resolved'
  } else if (lower.includes('in progress') || lower.includes('working') || raw.includes('పురోగతిలో')) {
    matchedStatus = 'In Progress'
  } else if (lower.includes('assigned') || raw.includes('కేటాయించబడిన')) {
    matchedStatus = 'Assigned'
  } else if (lower.includes('submitted') || raw.includes('సమర్పించబడిన')) {
    matchedStatus = 'Submitted'
  }

  let matchedCat = null
  for (const entry of CATEGORY_VOICE_MAP) {
    if (entry.words.some((w) => lower.includes(w) || raw.includes(w))) {
      matchedCat = entry.cat
      break
    }
  }

  if (matchedStatus || matchedCat) {
    statusFilter.value = matchedStatus || 'All'
    categoryFilter.value = matchedCat || 'All'
    searchQuery.value = ''
    const count = filteredComplaints.value.length
    const msg =
      voiceLang.value === 'te'
        ? `${count} ఫిర్యాదులు కనుగొనబడ్డాయి.`
        : `Found ${count} ${matchedStatus ? matchedStatus.toLowerCase() + ' ' : ''}${matchedCat ? matchedCat + ' ' : ''}complaint${count === 1 ? '' : 's'}.`
    voiceReplyBanner.value = msg
    props.speakFn?.({ text: msg, language: voiceLang.value })
    return
  }

  // 4. Latest status shortcut
  if (lower.includes('latest') || lower.includes('last') || lower.includes('status') || raw.includes('స్థితి')) {
    const target = filteredComplaints.value[0] || complaints.value[0]
    if (target) {
      speakComplaintStatus(target)
      return
    }
  }

  // 5. Fallback location/text search
  searchQuery.value = raw
  const count = filteredComplaints.value.length
  const msg =
    count > 0
      ? voiceLang.value === 'te'
        ? `"${raw}" కు ${count} ఫిర్యాదులు దొరికాయి.`
        : `Found ${count} complaint${count === 1 ? '' : 's'} matching "${raw}".`
      : voiceLang.value === 'te'
        ? `"${raw}" కు సరిపోయే ఫిర్యాదులు లేవు.`
        : `No complaints found matching "${raw}".`
  voiceReplyBanner.value = msg
  props.speakFn?.({ text: msg, language: voiceLang.value })
}

function toggleVoiceSearch() {
  if (isListening.value) {
    stopVoiceSearch()
  } else {
    startVoiceSearch()
  }
}

function startVoiceSearch() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SpeechRec) {
    error.value = 'Voice search is not supported in this browser.'
    return
  }
  try {
    speechRec = new SpeechRec()
    speechRec.continuous = false
    speechRec.interimResults = false
    speechRec.lang = voiceLang.value === 'te' ? 'te-IN' : 'en-IN'
    speechRec.onresult = (e) => {
      const transcript = e.results?.[0]?.[0]?.transcript || ''
      isListening.value = false
      if (transcript) {
        handleSpokenQuery(transcript)
      }
    }
    speechRec.onerror = () => {
      isListening.value = false
    }
    speechRec.onend = () => {
      isListening.value = false
    }
    speechRec.start()
    isListening.value = true
  } catch {
    isListening.value = false
  }
}

function stopVoiceSearch() {
  isListening.value = false
  if (speechRec) {
    try {
      speechRec.stop()
    } catch {
      // ignore
    }
    speechRec = null
  }
}

async function loadComplaints() {
  loading.value = true
  error.value = ''
  try {
    const data = await fetchComplaints(props.scope)
    complaints.value = data.complaints || []
  } catch (err) {
    error.value = err.message || 'Could not load complaints from backend.'
  } finally {
    loading.value = false
  }
}

async function onStatusChange(referenceId, newStatus) {
  updatingId.value = referenceId
  try {
    const data = await updateComplaintStatus(referenceId, newStatus)
    if (data.complaint) {
      const idx = complaints.value.findIndex((c) => c.reference_id === referenceId)
      if (idx !== -1) {
        complaints.value[idx] = data.complaint
      }
    }
  } catch (err) {
    error.value = err.message || 'Could not update status.'
  } finally {
    updatingId.value = ''
  }
}

watch(
  () => props.scope,
  () => {
    clearFilters()
    loadComplaints()
  },
)

watch(
  () => props.displayLang,
  (newLang) => {
    voiceLang.value = newLang === 'te' ? 'te' : 'en'
  },
)

onMounted(loadComplaints)
onUnmounted(stopVoiceSearch)

function setStatusFilter(status) {
  statusFilter.value = status
}

defineExpose({ loadComplaints, setStatusFilter })
</script>

<style scoped>
.tracker {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.tracker-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 1.15rem 1.25rem;
  box-shadow: var(--shadow-sm);
}

.tracker-title {
  font-size: 1.18rem;
  font-weight: 700;
  color: var(--text-primary);
}

.tracker-sub {
  font-size: 0.85rem;
  color: var(--text-muted);
}

.header-actions {
  display: flex;
  gap: 0.6rem;
  align-items: center;
  flex-wrap: wrap;
}

.lang-toggle {
  display: inline-flex;
  background: var(--bg-muted);
  padding: 0.22rem;
  border-radius: 9px;
  border: 1px solid var(--border-light);
}

.lang-btn {
  min-height: 32px;
  padding: 0.2rem 0.65rem;
  border: none;
  border-radius: 7px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
}

.lang-btn.active {
  background: var(--bg-surface);
  color: var(--primary);
  box-shadow: var(--shadow-sm);
}

.btn-refresh {
  min-height: 38px;
  padding: 0.45rem 0.95rem;
  border-radius: var(--radius-sm);
  font-size: 0.86rem;
  font-weight: 600;
  cursor: pointer;
  background: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-medium);
}

.btn-refresh:hover:not(:disabled) {
  background: var(--bg-muted);
}

.controls-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
  align-items: center;
}

.search-box {
  position: relative;
  flex: 1 1 300px;
  display: flex;
  align-items: center;
}

.search-icon {
  position: absolute;
  left: 0.85rem;
  color: var(--text-muted);
  pointer-events: none;
}

.search-input {
  width: 100%;
  min-height: 44px;
  padding: 0.55rem 3rem 0.55rem 2.4rem;
  background: var(--bg-surface);
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  font-size: 0.88rem;
  color: var(--text-primary);
}

.btn-voice-search {
  position: absolute;
  right: 0.4rem;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1.5px solid #fef9c3;
  background: linear-gradient(145deg, #f59e0b 0%, #d97706 45%, #1e40af 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(245, 158, 11, 0.35);
}

.btn-voice-search.active {
  background: var(--danger);
  border-color: #fecaca;
  box-shadow: 0 0 0 4px rgba(220, 38, 38, 0.2);
}

.cat-select {
  min-height: 44px;
  padding: 0.5rem 0.85rem;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: 0.86rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-clear-filters {
  min-height: 44px;
  padding: 0.5rem 0.9rem;
  border-radius: var(--radius-md);
  border: 1px solid var(--danger-border);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}

.filter-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.65rem;
}

.filter-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.filter-pill {
  min-height: 36px;
  padding: 0.3rem 0.85rem;
  background: var(--bg-surface);
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-full);
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-secondary);
  cursor: pointer;
}

.filter-pill.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.voice-hint-text {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.voice-reply-banner {
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-hover);
  padding: 0.7rem 1rem;
  border-radius: 12px;
  font-size: 0.88rem;
  font-weight: 600;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
}

.banner-close {
  background: none;
  border: none;
  font-size: 1.15rem;
  color: inherit;
  cursor: pointer;
}

.alert-error {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  background: var(--danger-soft);
  border: 1px solid var(--danger-border);
  color: var(--danger-hover);
  padding: 0.8rem 1rem;
  border-radius: var(--radius-md);
  font-size: 0.9rem;
}

.btn-retry {
  background: #ffffff;
  border: 1px solid var(--danger-border);
  color: var(--danger);
  padding: 0.35rem 0.75rem;
  border-radius: var(--radius-sm);
  font-weight: 600;
  cursor: pointer;
}

.empty-state {
  background: var(--bg-surface);
  border: 1px dashed var(--border-medium);
  border-radius: var(--radius-lg);
  padding: 2.5rem 1.5rem;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.92rem;
}

.complaints-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
  gap: 1rem;
}

.complaint-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 1.1rem;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}

.ref-group {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}

.card-top-right {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}

.btn-card-speak {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  border: 1px solid var(--border-light);
  background: var(--bg-page);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.btn-card-speak:hover {
  background: var(--primary-soft);
  border-color: var(--primary-border);
}

.ref-id {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--text-primary);
  background: var(--bg-muted);
  padding: 0.22rem 0.55rem;
  border-radius: var(--radius-sm);
}

.lang-tag {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  border: 1px solid var(--border-light);
  padding: 0.14rem 0.45rem;
  border-radius: var(--radius-full);
}

.status-badge {
  font-size: 0.74rem;
  font-weight: 700;
  padding: 0.22rem 0.65rem;
  border-radius: var(--radius-full);
}

.status-submitted { background: var(--primary-soft); color: var(--primary); }
.status-assigned { background: #f3e8ff; color: #7e22ce; }
.status-progress { background: var(--warning-soft); color: var(--warning); }
.status-resolved { background: var(--success-soft); color: var(--success); }

.cat-name {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
}

.dept-name {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.status-timeline {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.25rem;
  padding: 0.45rem 0.2rem 0.15rem;
}

.tl-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
}

.tl-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--border-medium);
}

.tl-step.done .tl-dot {
  background: var(--primary);
}

.tl-step.current .tl-dot {
  background: var(--success);
  box-shadow: 0 0 0 3px var(--success-soft);
}

.tl-label {
  font-size: 0.66rem;
  font-weight: 600;
  color: var(--text-muted);
  text-align: center;
}

.tl-step.done .tl-label {
  color: var(--text-primary);
}

.card-details {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  background: var(--bg-page);
  border-radius: var(--radius-md);
  padding: 0.75rem;
  font-size: 0.84rem;
}

.detail-row {
  display: flex;
  gap: 0.4rem;
}

.detail-label {
  color: var(--text-muted);
  font-weight: 600;
  white-space: nowrap;
}

.detail-val {
  color: var(--text-primary);
  word-break: break-word;
}

.card-footer {
  margin-top: auto;
  padding-top: 0.65rem;
  border-top: 1px solid var(--border-light);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.created-at {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.status-updater {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.updater-label {
  font-size: 0.74rem;
  font-weight: 600;
  color: var(--text-muted);
}

.status-updater select {
  min-height: 34px;
  padding: 0.25rem 0.5rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-primary);
  cursor: pointer;
}
</style>
