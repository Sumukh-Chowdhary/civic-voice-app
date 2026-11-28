<template>
  <section class="tracker">
    <div class="tracker-header">
      <div>
        <h2 class="tracker-title">
          {{ scope === 'mine' ? 'My Complaints' : 'All Active Complaints' }}
        </h2>
        <p class="tracker-sub">
          {{
            scope === 'mine'
              ? 'Complaints submitted from your citizen account.'
              : 'All unresolved civic issues currently active across the city.'
          }}
        </p>
      </div>
      <div class="header-actions">
        <button class="btn-outline" type="button" @click="$emit('ask-status-voice')">
          Ask Status by Voice
        </button>
        <button class="btn-refresh" type="button" :disabled="loading" @click="loadComplaints">
          {{ loading ? 'Refreshing...' : 'Refresh' }}
        </button>
      </div>
    </div>

    <!-- Search and Filter Controls -->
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
          placeholder="Search by Reference ID (e.g. CIV-2026-0001), location, or category..."
          aria-label="Search complaints"
        />
      </div>
      <div class="filter-pills" role="group" aria-label="Filter by status">
        <button
          v-for="status in ['All', ...STATUSES]"
          :key="status"
          type="button"
          class="filter-pill"
          :class="{ active: statusFilter === status }"
          @click="statusFilter = status"
        >
          {{ status }}
        </button>
      </div>
    </div>

    <div v-if="error" class="alert-error">
      <span>⚠️ {{ error }}</span>
      <button class="btn-retry" type="button" @click="loadComplaints">Retry</button>
    </div>

    <div v-if="loading && complaints.length === 0" class="empty-state">
      Loading complaints from backend...
    </div>

    <div v-else-if="filteredComplaints.length === 0" class="empty-state">
      No complaints match your filter. Try clearing the search or report a new issue!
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
          <span class="status-badge" :class="statusClass(item.status)">
            {{ item.status }}
          </span>
        </div>

        <div class="card-category">
          <div>
            <h3 class="cat-name">{{ item.category }}</h3>
            <p class="dept-name">{{ item.department }}</p>
          </div>
        </div>

        <div class="card-details">
          <div class="detail-row">
            <span class="detail-label">Location:</span>
            <span class="detail-val">{{ item.location || 'Not specified' }}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label">Duration:</span>
            <span class="detail-val">{{ item.duration || 'Not specified' }}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label">Details:</span>
            <span class="detail-val">{{ item.details || 'None provided' }}</span>
          </div>
        </div>

        <div class="card-footer">
          <span class="created-at">{{ formatDate(item.created_at) }}</span>
          <label class="status-updater">
            <span class="updater-label">Demo Status:</span>
            <select
              :value="item.status"
              :disabled="updatingId === item.reference_id"
              @change="onStatusChange(item.reference_id, $event.target.value)"
            >
              <option v-for="s in STATUSES" :key="s" :value="s">{{ s }}</option>
            </select>
          </label>
        </div>
      </article>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { fetchComplaints, updateComplaintStatus } from '../api'

const props = defineProps({
  scope: {
    type: String,
    default: 'mine', // 'mine' | 'active'
  },
})

defineEmits(['ask-status-voice'])

const STATUSES = ['Submitted', 'Assigned', 'In Progress', 'Resolved']

const CATEGORY_ICONS = {
  'Garbage Collection': '🗑️',
  'Blocked Drainage': '🌊',
  'Damaged Road': '🛣️',
  'Broken Streetlight': '💡',
  'Water Supply': '🚰',
  Other: '📋',
}

const complaints = ref([])
const loading = ref(false)
const error = ref('')
const searchQuery = ref('')
const statusFilter = ref('All')
const updatingId = ref('')

const filteredComplaints = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  return complaints.value.filter((item) => {
    if (statusFilter.value !== 'All' && item.status !== statusFilter.value) {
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

function categoryIcon(cat) {
  return CATEGORY_ICONS[cat] || '📋'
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
  if (lang === 'hi') return 'Hindi'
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

watch(
  () => props.scope,
  () => {
    statusFilter.value = 'All'
    loadComplaints()
  },
)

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

onMounted(loadComplaints)

defineExpose({ loadComplaints })
</script>

<style scoped>
.tracker {
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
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
  font-size: 1.15rem;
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
  flex-wrap: wrap;
}

.btn-outline,
.btn-refresh {
  min-height: 42px;
  padding: 0.5rem 0.95rem;
  border-radius: var(--radius-sm);
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-outline {
  background: var(--primary-soft);
  color: var(--primary);
  border: 1px solid var(--primary-border);
}

.btn-outline:hover {
  background: #dbeafe;
}

.btn-refresh {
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
  gap: 0.75rem;
  align-items: center;
  justify-content: space-between;
}

.search-box {
  position: relative;
  flex: 1 1 280px;
}

.search-icon {
  position: absolute;
  left: 0.8rem;
  top: 50%;
  transform: translateY(-50%);
  font-size: 0.95rem;
  pointer-events: none;
}

.search-input {
  width: 100%;
  min-height: 44px;
  padding: 0.55rem 0.9rem 0.55rem 2.3rem;
  background: var(--bg-surface);
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  font-size: 0.9rem;
  color: var(--text-primary);
}

.filter-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.filter-pill {
  min-height: 40px;
  padding: 0.4rem 0.85rem;
  background: var(--bg-surface);
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-full);
  font-size: 0.84rem;
  font-weight: 600;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.15s ease;
}

.filter-pill.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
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
  font-weight: 500;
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
  font-size: 0.95rem;
}

.complaints-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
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

.ref-id {
  font-size: 0.9rem;
  font-weight: 800;
  color: var(--text-primary);
  background: var(--bg-muted);
  padding: 0.25rem 0.55rem;
  border-radius: var(--radius-sm);
}

.lang-tag {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  border: 1px solid var(--border-light);
  padding: 0.15rem 0.45rem;
  border-radius: var(--radius-full);
}

.status-badge {
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.25rem 0.65rem;
  border-radius: var(--radius-full);
}

.status-submitted {
  background: var(--primary-soft);
  color: var(--primary);
}

.status-assigned {
  background: #f3e8ff;
  color: #7e22ce;
}

.status-progress {
  background: var(--warning-soft);
  color: var(--warning);
}

.status-resolved {
  background: var(--success-soft);
  color: var(--success);
}

.card-category {
  display: flex;
  align-items: center;
  gap: 0.7rem;
}

.cat-icon {
  font-size: 1.65rem;
  width: 42px;
  height: 42px;
  border-radius: var(--radius-md);
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.cat-name {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
}

.dept-name {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.card-details {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  background: var(--bg-page);
  border-radius: var(--radius-md);
  padding: 0.75rem;
  font-size: 0.85rem;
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
  font-size: 0.75rem;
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
