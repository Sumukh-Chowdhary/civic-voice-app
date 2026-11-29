<template>
  <section class="auth-wrapper">
    <div class="auth-card">
      <div class="auth-top-bar" />

      <div class="auth-header">
        <span class="auth-pill">Citizen Access</span>
        <h1 class="auth-title">
          {{ isRegister ? 'Create your CivicVoice account' : 'Welcome back to CivicVoice' }}
        </h1>
        <p class="auth-sub">
          {{
            isRegister
              ? 'Register with your mobile number or email to report and track civic issues.'
              : 'Sign in with your registered mobile number or email address.'
          }}
        </p>
      </div>

      <!-- Smooth Mode Switcher -->
      <div class="mode-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          :aria-selected="!isRegister"
          class="mode-tab"
          :class="{ active: !isRegister }"
          @click="switchMode('login')"
        >
          Login
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="isRegister"
          class="mode-tab"
          :class="{ active: isRegister }"
          @click="switchMode('register')"
        >
          Register
        </button>
      </div>

      <div v-if="notice" class="auth-notice">{{ notice }}</div>
      <div v-if="errorMsg" class="auth-error" role="alert">⚠️ {{ errorMsg }}</div>

      <form class="auth-form" @submit.prevent="handleSubmit" novalidate>
        <div v-if="isRegister" class="field">
          <label for="auth-name">Full Name</label>
          <input
            id="auth-name"
            v-model.trim="name"
            type="text"
            autocomplete="name"
            placeholder="e.g. Ramesh Kumar"
            required
          />
        </div>

        <div class="field">
          <label for="auth-identifier">Mobile Number or Email</label>
          <input
            id="auth-identifier"
            v-model.trim="identifier"
            type="text"
            autocomplete="username"
            placeholder="e.g. 9876543210 or name@example.com"
            required
          />
          <span class="field-hint">10-digit Indian mobile number or valid email address</span>
        </div>

        <div class="field">
          <label for="auth-password">Password (Optional for now)</label>
          <div class="password-wrap">
            <input
              id="auth-password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              :autocomplete="isRegister ? 'new-password' : 'current-password'"
              placeholder="Enter any password"
            />
            <button
              type="button"
              class="btn-eye"
              :aria-label="showPassword ? 'Hide password' : 'Show password'"
              @click="showPassword = !showPassword"
            >
              {{ showPassword ? 'Hide' : 'Show' }}
            </button>
          </div>
        </div>

        <div v-if="isRegister" class="field">
          <label for="auth-confirm">Confirm Password</label>
          <input
            id="auth-confirm"
            v-model="confirmPassword"
            :type="showPassword ? 'text' : 'password'"
            autocomplete="new-password"
            placeholder="Re-enter password"
            required
          />
        </div>

        <button type="submit" class="btn-submit" :disabled="submitting">
          {{
            submitting
              ? 'Please wait...'
              : isRegister
                ? 'Create Account & Continue →'
                : 'Sign In to Dashboard →'
          }}
        </button>
      </form>

      <div class="auth-footer">
        <button type="button" class="btn-back" @click="$emit('navigate', 'landing')">
          ← Back to Home
        </button>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { loginUser, registerUser, setAuthToken } from '../api'

const props = defineProps({
  mode: { type: String, default: 'login' }, // 'login' | 'register'
  notice: { type: String, default: '' },
})

const emit = defineEmits(['navigate', 'authenticated'])

const isRegister = computed(() => props.mode === 'register')

const name = ref('')
const identifier = ref('')
const password = ref('')
const confirmPassword = ref('')
const showPassword = ref(false)
const submitting = ref(false)
const errorMsg = ref('')

watch(
  () => props.mode,
  () => {
    errorMsg.value = ''
  },
)

function switchMode(target) {
  errorMsg.value = ''
  emit('navigate', target)
}

function validateClient() {
  if (isRegister.value && name.value.trim().length < 2) {
    return 'Please enter your full name (at least 2 characters).'
  }
  const raw = identifier.value.trim()
  if (!raw) {
    return 'Please enter your mobile number or email address.'
  }
  if (raw.includes('@')) {
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(raw)) {
      return 'Please enter a valid email address.'
    }
  } else {
    let digits = raw.replace(/[\s\-()]+/g, '')
    if (digits.startsWith('+')) digits = digits.slice(1)
    if (digits.startsWith('91') && digits.length === 12) digits = digits.slice(2)
    if (digits.startsWith('0') && digits.length === 11) digits = digits.slice(1)
    if (!/^\d{10}$/.test(digits)) {
      return 'Please enter a valid 10-digit mobile number or email address.'
    }
  }
  if (isRegister.value && confirmPassword.value && password.value !== confirmPassword.value) {
    return 'Passwords do not match.'
  }
  return ''
}

async function handleSubmit() {
  errorMsg.value = ''
  const validationErr = validateClient()
  if (validationErr) {
    errorMsg.value = validationErr
    return
  }

  submitting.value = true
  try {
    const res = isRegister.value
      ? await registerUser({
          name: name.value.trim(),
          identifier: identifier.value.trim(),
          password: password.value,
          confirmPassword: confirmPassword.value,
        })
      : await loginUser({
          identifier: identifier.value.trim(),
          password: password.value,
        })

    setAuthToken(res.token)
    emit('authenticated', res.user, isRegister.value)
  } catch (err) {
    errorMsg.value = err.message || 'Authentication failed. Please try again.'
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.auth-wrapper {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2.5rem 1.25rem;
  background: linear-gradient(180deg, #f1f5f9 0%, var(--bg-page) 100%);
}

.auth-card {
  position: relative;
  width: 100%;
  max-width: 440px;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 20px;
  padding: 2rem 1.85rem 1.6rem;
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}

.auth-top-bar {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: var(--primary);
}

.auth-header {
  margin-bottom: 1.25rem;
}

.auth-pill {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--primary);
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  padding: 0.2rem 0.6rem;
  border-radius: var(--radius-full);
  margin-bottom: 0.6rem;
}

.auth-title {
  font-size: 1.45rem;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  margin-bottom: 0.3rem;
}

.auth-sub {
  font-size: 0.88rem;
  color: var(--text-secondary);
}

.mode-tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.35rem;
  background: var(--bg-muted);
  padding: 0.3rem;
  border-radius: 12px;
  margin-bottom: 1.15rem;
}

.mode-tab {
  min-height: 40px;
  border: none;
  border-radius: 9px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.9rem;
  font-weight: 700;
  cursor: pointer;
}

.mode-tab.active {
  background: var(--bg-surface);
  color: var(--primary);
  box-shadow: var(--shadow-sm);
}

.auth-notice {
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-hover);
  padding: 0.65rem 0.85rem;
  border-radius: 10px;
  font-size: 0.84rem;
  font-weight: 600;
  margin-bottom: 1rem;
}

.auth-error {
  background: var(--danger-soft);
  border: 1px solid var(--danger-border);
  color: var(--danger-hover);
  padding: 0.65rem 0.85rem;
  border-radius: 10px;
  font-size: 0.85rem;
  font-weight: 600;
  margin-bottom: 1rem;
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: 0.95rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.32rem;
}

.field label {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--text-primary);
}

.field input {
  width: 100%;
  min-height: 46px;
  padding: 0.6rem 0.9rem;
  border-radius: 10px;
  border: 1px solid var(--border-medium);
  background: var(--bg-page);
  color: var(--text-primary);
  font-size: 0.94rem;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

.field input:focus {
  background: var(--bg-surface);
  border-color: var(--primary);
}

.field-hint {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.password-wrap {
  position: relative;
  display: flex;
  align-items: center;
}

.password-wrap input {
  padding-right: 4rem;
}

.btn-eye {
  position: absolute;
  right: 0.55rem;
  background: var(--bg-muted);
  border: 1px solid var(--border-light);
  color: var(--text-secondary);
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.3rem 0.55rem;
  border-radius: 7px;
  cursor: pointer;
}

.btn-submit {
  margin-top: 0.35rem;
  min-height: 48px;
  border-radius: 11px;
  border: none;
  background: var(--primary);
  color: #ffffff;
  font-size: 0.95rem;
  font-weight: 700;
  cursor: pointer;
  box-shadow: var(--btn-bevel);
}

.btn-submit:hover:not(:disabled) {
  background: var(--primary-hover);
  transform: translateY(-1px);
}

.btn-submit:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.auth-footer {
  margin-top: 1.25rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border-light);
  display: flex;
  justify-content: center;
}

.btn-back {
  background: none;
  border: none;
  color: var(--text-muted);
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-back:hover {
  color: var(--primary);
}
</style>
