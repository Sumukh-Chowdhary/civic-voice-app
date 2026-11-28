<template>
  <aside class="draft-panel">
    <!-- Submitted Ticket Banner -->
    <div v-if="submittedComplaint" class="ticket-card">
      <div class="ticket-top">
        <span class="ticket-pill">✓ Ticket Created</span>
        <span class="ticket-status">{{ submittedComplaint.status }}</span>
      </div>
      <div class="ticket-ref-row">
        <div>
          <div class="ticket-ref-label">Reference Number</div>
          <div class="ticket-ref-value">{{ submittedComplaint.reference_id }}</div>
        </div>
        <button class="btn-copy" type="button" @click="copyRef(submittedComplaint.reference_id)">
          {{ copied ? 'Copied ✓' : 'Copy ID' }}
        </button>
      </div>
      <div class="ticket-meta">
        <div><strong>Category:</strong> {{ submittedComplaint.category }}</div>
        <div><strong>Department:</strong> {{ submittedComplaint.department }}</div>
        <div><strong>Location:</strong> {{ submittedComplaint.location }}</div>
        <div><strong>Duration:</strong> {{ submittedComplaint.duration }}</div>
        <div><strong>Details:</strong> {{ submittedComplaint.details || 'None provided' }}</div>
      </div>
      <div class="ticket-actions">
        <button class="btn-secondary" type="button" @click="$emit('open-tracker')">
          View in Tracker
        </button>
        <button class="btn-primary" type="button" @click="$emit('new-report')">
          + Report Another
        </button>
      </div>
    </div>

    <!-- Live Complaint Draft -->
    <div class="draft-card">
      <div class="draft-header">
        <div>
          <h2 class="draft-title">Live Complaint Summary</h2>
          <p class="draft-sub">Updates automatically as you speak or type</p>
        </div>
        <span class="stage-chip">{{ stageLabel }}</span>
      </div>

      <div class="field-list">
        <div class="field-row" :class="{ 'is-waiting': stage === 'START' || stage === 'CONFIRM_ISSUE' }">
          <div class="field-body">
            <div class="field-label">Issue Category</div>
            <div class="field-value" :class="{ empty: !draft.category }">
              {{ draft.category || 'Waiting for issue description...' }}
            </div>
          </div>
        </div>

        <div class="field-row">
          <div class="field-body">
            <div class="field-label">Routed Department</div>
            <div class="field-value" :class="{ empty: !draft.department }">
              {{ draft.department || 'Auto-assigned once identified' }}
            </div>
          </div>
        </div>

        <div class="field-row" :class="{ 'is-waiting': stage === 'ASK_LOCATION' }">
          <div class="field-body">
            <div class="field-label">Location / Landmark</div>
            <div class="field-value" :class="{ empty: !draft.location }">
              {{ draft.location || 'Not provided yet' }}
            </div>
          </div>
        </div>

        <div class="field-row" :class="{ 'is-waiting': stage === 'ASK_DURATION' }">
          <div class="field-body">
            <div class="field-label">Duration</div>
            <div class="field-value" :class="{ empty: !draft.duration }">
              {{ draft.duration || 'Not provided yet' }}
            </div>
          </div>
        </div>

        <div class="field-row" :class="{ 'is-waiting': stage === 'ASK_DETAILS' }">
          <div class="field-body">
            <div class="field-label">Additional Details</div>
            <div class="field-value" :class="{ empty: !draft.details }">
              {{ draft.details || 'Optional — asked after duration' }}
            </div>
          </div>
        </div>
      </div>

      <div class="supported-issues">
        <div class="supported-title">Supported Civic Issues</div>
        <div class="issue-tags">
          <span class="issue-tag">Garbage</span>
          <span class="issue-tag">Drainage</span>
          <span class="issue-tag">Roads</span>
          <span class="issue-tag">Streetlights</span>
          <span class="issue-tag">Water Supply</span>
        </div>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  draft: {
    type: Object,
    default: () => ({}),
  },
  stage: {
    type: String,
    default: 'START',
  },
  submittedComplaint: {
    type: Object,
    default: null,
  },
})

defineEmits(['open-tracker', 'new-report'])

const copied = ref(false)

const CATEGORY_ICONS = {
  'Garbage Collection': '🗑️',
  'Blocked Drainage': '🌊',
  'Damaged Road': '🛣️',
  'Broken Streetlight': '💡',
  'Water Supply': '🚰',
  Other: '📋',
}

const STAGE_LABELS = {
  START: 'Ready',
  CONFIRM_ISSUE: 'Confirm Issue',
  ASK_LOCATION: 'Need Location',
  ASK_DURATION: 'Need Duration',
  ASK_DETAILS: 'Extra Details',
  CONFIRM_SUBMIT: 'Ready to Submit',
  SUBMITTED: 'Submitted',
}

const categoryIcon = computed(() => CATEGORY_ICONS[props.draft?.category] || '📋')
const stageLabel = computed(() => STAGE_LABELS[props.stage] || props.stage)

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
</script>

<style scoped>
.draft-panel {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.ticket-card {
  background: var(--success-soft);
  border: 1.5px solid var(--success-border);
  border-radius: var(--radius-lg);
  padding: 1.15rem;
  box-shadow: var(--shadow-md);
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.ticket-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.ticket-pill {
  background: var(--success);
  color: #ffffff;
  font-size: 0.78rem;
  font-weight: 700;
  padding: 0.25rem 0.65rem;
  border-radius: var(--radius-full);
}

.ticket-status {
  font-size: 0.8rem;
  font-weight: 700;
  color: var(--success-hover);
}

.ticket-ref-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  background: #ffffff;
  border: 1px solid var(--success-border);
  border-radius: var(--radius-md);
  padding: 0.75rem 0.9rem;
}

.ticket-ref-label {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--text-muted);
}

.ticket-ref-value {
  font-size: 1.2rem;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: 0.02em;
}

.btn-copy {
  background: var(--bg-muted);
  border: 1px solid var(--border-medium);
  color: var(--text-primary);
  font-size: 0.8rem;
  font-weight: 600;
  padding: 0.45rem 0.75rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
  min-height: 36px;
}

.btn-copy:hover {
  background: var(--bg-subtle);
}

.ticket-meta {
  font-size: 0.86rem;
  color: var(--text-secondary);
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.ticket-actions {
  display: flex;
  gap: 0.6rem;
}

.btn-primary,
.btn-secondary {
  flex: 1;
  min-height: 42px;
  border-radius: var(--radius-sm);
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid transparent;
  padding: 0.5rem 0.75rem;
  transition: all 0.15s ease;
}

.btn-primary {
  background: var(--success);
  color: #ffffff;
}

.btn-primary:hover {
  background: var(--success-hover);
}

.btn-secondary {
  background: #ffffff;
  color: var(--text-primary);
  border-color: var(--border-medium);
}

.btn-secondary:hover {
  background: var(--bg-muted);
}

.draft-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 1.2rem;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.draft-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.5rem;
}

.draft-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
}

.draft-sub {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.stage-chip {
  background: var(--primary-soft);
  color: var(--primary);
  border: 1px solid var(--primary-border);
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.25rem 0.6rem;
  border-radius: var(--radius-full);
  white-space: nowrap;
}

.field-list {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.field-row {
  display: flex;
  align-items: flex-start;
  gap: 0.7rem;
  padding: 0.65rem 0.75rem;
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  transition: all 0.2s ease;
}

.field-row.is-waiting {
  background: var(--primary-soft);
  border-color: var(--primary-border);
}

.field-icon {
  font-size: 1.15rem;
  line-height: 1.3;
}

.field-body {
  min-width: 0;
  flex: 1;
}

.field-label {
  font-size: 0.73rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--text-muted);
}

.field-value {
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--text-primary);
  word-break: break-word;
}

.field-value.empty {
  font-weight: 400;
  color: var(--text-muted);
  font-style: italic;
}

.supported-issues {
  border-top: 1px solid var(--border-light);
  padding-top: 0.85rem;
}

.supported-title {
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--text-muted);
  margin-bottom: 0.5rem;
}

.issue-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.issue-tag {
  background: var(--bg-muted);
  color: var(--text-secondary);
  font-size: 0.78rem;
  font-weight: 600;
  padding: 0.3rem 0.6rem;
  border-radius: var(--radius-full);
}
</style>
