<template>
  <header class="navbar">
    <div class="navbar-inner">
      <button
        type="button"
        class="brand-btn"
        @click="$emit('navigate', user ? 'home' : 'landing')"
      >
        <span class="brand-name">CivicVoice</span>
      </button>

      <!-- Public Navigation -->
      <nav v-if="!user" class="nav-links" aria-label="Public navigation">
        <a href="#how-it-works" class="nav-link" @click="$emit('navigate', 'landing')">How it Works</a>
        <a href="#categories" class="nav-link" @click="$emit('navigate', 'landing')">Civic Issues</a>
        <a href="#languages" class="nav-link" @click="$emit('navigate', 'landing')">Languages</a>
      </nav>

      <!-- Authenticated Navigation (3 clean tabs) -->
      <nav v-else class="nav-pills" aria-label="Citizen workspace">
        <button
          type="button"
          class="nav-pill"
          :class="{ active: currentView === 'home' }"
          @click="$emit('navigate', 'home')"
        >
          {{ t(displayLang, 'navHome') }}
        </button>
        <button
          type="button"
          class="nav-pill"
          :class="{ active: currentView === 'my-complaints' }"
          @click="$emit('navigate', 'my-complaints')"
        >
          {{ t(displayLang, 'navMyComplaints') }}
        </button>
        <button
          type="button"
          class="nav-pill"
          :class="{ active: currentView === 'all-complaints' }"
          @click="$emit('navigate', 'all-complaints')"
        >
          {{ t(displayLang, 'navAllActive') }}
        </button>
      </nav>

      <!-- Right Actions: Public -->
      <div v-if="!user" class="nav-actions">
        <button
          type="button"
          class="btn-nav-ghost"
          :class="{ active: currentView === 'login' }"
          @click="$emit('navigate', 'login')"
        >
          Login
        </button>
        <button
          type="button"
          class="btn-nav-primary"
          @click="$emit('navigate', 'register')"
        >
          Register →
        </button>
      </div>

      <!-- Right Actions: Authenticated Voice Guide + Profile Dropdown -->
      <div v-else class="nav-right-group">
        <button
          type="button"
          class="btn-voice-guide"
          @click="$emit('open-commands')"
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
            <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
          </svg>
          <span>{{ displayLang === 'te' ? 'వాయిస్ గైడ్' : 'Voice Guide' }}</span>
        </button>

        <div ref="profileWrapRef" class="profile-menu-wrap">
        <button
          type="button"
          class="profile-trigger"
          :aria-expanded="menuOpen"
          @click="menuOpen = !menuOpen"
        >
          <span class="user-avatar">{{ userInitial }}</span>
          <span class="user-name">{{ firstName }}</span>
          <span class="caret" aria-hidden="true">▾</span>
        </button>

        <div v-if="menuOpen" class="profile-dropdown" role="menu">
          <div class="dropdown-header">
            <div class="dropdown-avatar">{{ userInitial }}</div>
            <div class="dropdown-info">
              <div class="dropdown-name">{{ user.name }}</div>
              <div class="dropdown-contact">{{ user.email || user.mobile }}</div>
            </div>
          </div>

          <div class="dropdown-meta">
            <div><span>Role:</span> {{ t(displayLang, 'roleCitizen') }}</div>
          </div>

          <button type="button" class="dropdown-item" role="menuitem" @click="onSettings">
            {{ t(displayLang, 'navSettings') }}
          </button>

          <button type="button" class="dropdown-logout" role="menuitem" @click="onLogout">
            {{ t(displayLang, 'navLogout') }}
          </button>
        </div>
      </div>
      </div>
    </div>
  </header>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { t } from '../i18n'

const props = defineProps({
  user: { type: Object, default: null },
  currentView: { type: String, default: 'landing' },
  displayLang: { type: String, default: 'en' },
})

const emit = defineEmits(['navigate', 'open-settings', 'open-commands', 'logout'])

const menuOpen = ref(false)
const profileWrapRef = ref(null)

const userInitial = computed(() => {
  const n = props.user?.name || 'C'
  return n.trim().charAt(0).toUpperCase()
})

const firstName = computed(() => {
  const n = props.user?.name || 'Profile'
  return n.trim().split(/\s+/)[0]
})

function onSettings() {
  menuOpen.value = false
  emit('open-settings')
}

function onLogout() {
  menuOpen.value = false
  emit('logout')
}

function handleClickOutside(e) {
  if (menuOpen.value && profileWrapRef.value && !profileWrapRef.value.contains(e.target)) {
    menuOpen.value = false
  }
}

onMounted(() => document.addEventListener('click', handleClickOutside))
onUnmounted(() => document.removeEventListener('click', handleClickOutside))
</script>

<style scoped>
.navbar {
  position: sticky;
  top: 0;
  z-index: 40;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(12px);
  border-top: 3px solid transparent;
  border-image: linear-gradient(90deg, #2563eb, #7c3aed, #f59e0b, #059669) 1;
  border-bottom: 1px solid var(--border-light);
  box-shadow: var(--shadow-sm);
}

.navbar-inner {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0.7rem 1.25rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.brand-btn {
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 0.25rem 0.4rem;
  border-radius: var(--radius-sm);
}

.brand-name {
  font-size: 1.18rem;
  font-weight: 800;
  color: var(--primary);
  letter-spacing: -0.02em;
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 1.5rem;
}

.nav-link {
  text-decoration: none;
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.nav-link:hover {
  color: var(--primary);
}

.nav-pills {
  display: flex;
  gap: 0.35rem;
  background: var(--bg-muted);
  padding: 0.28rem;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-light);
}

.nav-pill {
  min-height: 38px;
  padding: 0.4rem 0.95rem;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
}

.nav-pill:hover {
  color: var(--text-primary);
}

.nav-pill.active {
  background: var(--bg-surface);
  color: var(--primary);
  box-shadow: var(--shadow-sm);
}

.nav-actions {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}

.btn-nav-ghost {
  min-height: 40px;
  padding: 0.45rem 1rem;
  border-radius: 10px;
  border: 1px solid var(--border-medium);
  background: transparent;
  color: var(--text-primary);
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-nav-ghost:hover {
  background: var(--bg-muted);
}

.btn-nav-primary {
  min-height: 40px;
  padding: 0.45rem 1.1rem;
  border-radius: 10px;
  border: none;
  background: var(--primary);
  color: #ffffff;
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
  box-shadow: var(--btn-bevel);
}

.btn-nav-primary:hover {
  background: var(--primary-hover);
  transform: translateY(-1px);
}

/* Voice Guide Special Pill & Profile Dropdown */
.nav-right-group {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.btn-voice-guide {
  min-height: 38px;
  padding: 0.35rem 0.9rem;
  border-radius: var(--radius-full);
  border: 1.5px solid #fde68a;
  background: linear-gradient(135deg, #fefce8 0%, #eff6ff 100%);
  color: #1e40af;
  font-size: 0.82rem;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  cursor: pointer;
  box-shadow: var(--shadow-sm);
}

.btn-voice-guide:hover {
  border-color: var(--gold);
  transform: translateY(-1px);
}

.profile-menu-wrap {
  position: relative;
}

.profile-trigger {
  min-height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.3rem 0.8rem 0.3rem 0.35rem;
  border-radius: var(--radius-full);
  background: var(--bg-surface);
  border: 1px solid var(--border-medium);
  cursor: pointer;
  box-shadow: var(--shadow-sm);
}

.profile-trigger:hover {
  background: var(--bg-muted);
}

.user-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 0.82rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
}

.user-name {
  font-size: 0.86rem;
  font-weight: 600;
  color: var(--text-primary);
}

.caret {
  font-size: 0.72rem;
  color: var(--text-muted);
}

.profile-dropdown {
  position: absolute;
  right: 0;
  top: calc(100% + 0.5rem);
  width: 250px;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 14px;
  box-shadow: var(--shadow-lg);
  padding: 0.9rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  z-index: 60;
}

.dropdown-header {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.dropdown-avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 0.95rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.dropdown-info {
  min-width: 0;
  flex: 1;
}

.dropdown-name {
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dropdown-contact {
  font-size: 0.78rem;
  color: var(--text-muted);
  word-break: break-all;
}

.dropdown-meta {
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 9px;
  padding: 0.5rem 0.7rem;
  font-size: 0.8rem;
  color: var(--text-secondary);
}

.dropdown-meta span {
  font-weight: 700;
  color: var(--text-primary);
}

.dropdown-item {
  width: 100%;
  min-height: 38px;
  border-radius: 9px;
  border: 1px solid var(--border-light);
  background: var(--bg-page);
  color: var(--text-primary);
  font-size: 0.86rem;
  font-weight: 600;
  cursor: pointer;
}

.dropdown-item:hover {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary);
}

.dropdown-logout {
  width: 100%;
  min-height: 40px;
  border-radius: 9px;
  border: 1px solid var(--danger-border);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: 0.86rem;
  font-weight: 700;
  cursor: pointer;
}

.dropdown-logout:hover {
  background: #fee2e2;
}

@media (max-width: 820px) {
  .nav-links {
    display: none;
  }
}
</style>
