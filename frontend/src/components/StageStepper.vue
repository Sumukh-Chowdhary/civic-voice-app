<template>
  <nav class="stepper" aria-label="Complaint progress">
    <ol class="stepper-list">
      <li
        v-for="(step, idx) in steps"
        :key="step.id"
        class="stepper-item"
        :class="{
          'is-done': idx < activeIndex || stage === 'SUBMITTED',
          'is-active': idx === activeIndex && stage !== 'SUBMITTED',
        }"
      >
        <div class="step-badge">
          <span v-if="idx < activeIndex || stage === 'SUBMITTED'">✓</span>
          <span v-else>{{ idx + 1 }}</span>
        </div>
        <span class="step-label">{{ step.label }}</span>
        <div v-if="idx < steps.length - 1" class="step-connector" />
      </li>
    </ol>
  </nav>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  stage: {
    type: String,
    default: 'START',
  },
})

const steps = [
  { id: 'issue', label: 'Issue' },
  { id: 'location', label: 'Location' },
  { id: 'duration', label: 'Duration' },
  { id: 'details', label: 'Details' },
  { id: 'submit', label: 'Confirm' },
]

const STAGE_INDEX = {
  START: 0,
  CONFIRM_ISSUE: 0,
  ASK_LOCATION: 1,
  ASK_DURATION: 2,
  ASK_DETAILS: 3,
  CONFIRM_SUBMIT: 4,
  SUBMITTED: 4,
}

const activeIndex = computed(() => STAGE_INDEX[props.stage] ?? 0)
</script>

<style scoped>
.stepper {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  padding: 0.85rem 1.1rem;
  box-shadow: var(--shadow-sm);
}

.stepper-list {
  list-style: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.35rem;
}

.stepper-item {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex: 1;
  min-width: 0;
}

.stepper-item:last-child {
  flex: 0 0 auto;
}

.step-badge {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--bg-muted);
  border: 1.5px solid var(--border-medium);
  color: var(--text-muted);
  font-size: 0.8rem;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: all 0.2s ease;
}

.step-label {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-muted);
  white-space: nowrap;
}

.step-connector {
  flex: 1;
  height: 2px;
  background: var(--border-light);
  margin: 0 0.25rem;
  border-radius: 2px;
}

.stepper-item.is-active .step-badge {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: 0 0 0 3px var(--primary-soft);
}

.stepper-item.is-active .step-label {
  color: var(--primary);
  font-weight: 700;
}

.stepper-item.is-done .step-badge {
  background: var(--success);
  border-color: var(--success);
  color: #ffffff;
}

.stepper-item.is-done .step-label {
  color: var(--success);
}

.stepper-item.is-done .step-connector {
  background: var(--success-border);
}

@media (max-width: 600px) {
  .stepper {
    padding: 0.7rem 0.75rem;
  }
  .step-label {
    font-size: 0.75rem;
  }
  .step-badge {
    width: 24px;
    height: 24px;
    font-size: 0.72rem;
  }
}
</style>
